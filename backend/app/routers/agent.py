"""Agent Control and Monitoring endpoints with live SSE event streaming."""
import asyncio
import json
from typing import Optional
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select, desc
from app.database import AsyncSession
from app.database import get_db
from app.models.models import User, AgentExecution
from app.schemas.models import AgentStatusResponse, AgentStartRequest
from app.core.deps import get_current_user
from app.agent.runner import AgentRunner
from app.agent.nodes import EventBus

router = APIRouter(prefix="/agent", tags=["Agent Monitoring & Control"])


@router.post("/start")
async def start_agent(
    req: AgentStartRequest,
    current_user: User = Depends(get_current_user)
):
    execution_id = await AgentRunner.start_execution(
        user_id=current_user.id,
        categories=req.source_categories
    )
    return {"message": "Agent execution initiated", "execution_id": execution_id}


@router.post("/pause")
async def pause_agent(
    execution_id: str = Query(...),
    current_user: User = Depends(get_current_user)
):
    await AgentRunner.pause_execution(execution_id)
    return {"message": f"Execution {execution_id} paused"}


@router.post("/resume")
async def resume_agent(
    execution_id: str = Query(...),
    current_user: User = Depends(get_current_user)
):
    await AgentRunner.resume_execution(execution_id)
    return {"message": f"Execution {execution_id} resumed"}


@router.post("/stop")
async def stop_agent(
    execution_id: str = Query(...),
    current_user: User = Depends(get_current_user)
):
    await AgentRunner.stop_execution(execution_id)
    return {"message": f"Execution {execution_id} stopped"}


@router.post("/kill-switch")
async def trigger_emergency_kill_switch(
    current_user: User = Depends(get_current_user)
):
    await AgentRunner.trigger_emergency_kill_switch(user_id=current_user.id)
    return {"message": "EMERGENCY KILL SWITCH ACTIVATED. All agent operations terminated."}


@router.get("/status", response_model=AgentStatusResponse)
async def get_agent_status(
    execution_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(AgentExecution).where(AgentExecution.user_id == current_user.id)
    if execution_id:
        stmt = stmt.where(AgentExecution.id == execution_id)
    else:
        stmt = stmt.order_by(desc(AgentExecution.started_at))

    result = await db.execute(stmt)
    exec_rec = result.scalar_one_or_none()

    if not exec_rec:
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        return AgentStatusResponse(
            status="Idle",
            current_stage="TRIGGER",
            current_task="Ready to start discovery cycle",
            total_discoveries=0,
            total_matches=0,
            retry_count=0,
            token_usage=0,
            is_paused=False,
            kill_switch_triggered=False,
            started_at=now,
            completed_at=None,
            error_details=None
        )

    return AgentStatusResponse(
        status=exec_rec.status,
        current_stage=exec_rec.current_stage,
        current_task=exec_rec.current_task,
        total_discoveries=exec_rec.total_discoveries,
        total_matches=exec_rec.total_matches,
        retry_count=exec_rec.retry_count,
        token_usage=exec_rec.token_usage,
        is_paused=exec_rec.is_paused,
        kill_switch_triggered=exec_rec.kill_switch_triggered,
        started_at=exec_rec.started_at,
        completed_at=exec_rec.completed_at,
        error_details=exec_rec.error_details
    )


@router.get("/events")
async def stream_agent_events():
    async def event_generator():
        queue = EventBus.subscribe()
        try:
            yield f"data: {json.dumps({'event_type': 'CONNECTED', 'message': 'Live monitoring stream active'})}\n\n"
            while True:
                event = await queue.get()
                yield f"data: {json.dumps(event)}\n\n"
        except asyncio.CancelledError:
            pass
        finally:
            EventBus.unsubscribe(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
