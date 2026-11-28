from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from app.database import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy import desc
from typing import List, Optional
import json
import asyncio
from datetime import datetime
from pydantic import BaseModel
from backend.app.database import get_db
from backend.app.models.user import User
from backend.app.models.agent import AgentExecution, AgentEvent, AuditLog
from backend.app.schemas.agent import (
    AgentStartRequest,
    AgentExecutionOut,
    AgentStatusOut,
    AgentEventOut
)
from backend.app.agent.orchestrator import orchestrator
from backend.app.auth import get_current_active_user
from backend.app.security.kill_switch import (
    is_kill_switch_active,
    engage_kill_switch,
    disengage_kill_switch
)
import logging

logger = logging.getLogger("opportunityops.api.agent")
router = APIRouter(prefix="/agent", tags=["Agent Monitoring & Control"])

class KillSwitchToggleRequest(BaseModel):
    engage: bool
    reason: Optional[str] = "Operator manual toggle"

@router.post("/start", response_model=AgentExecutionOut, status_code=status.HTTP_202_ACCEPTED)
async def start_agent_workflow(
    payload: AgentStartRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    if is_kill_switch_active():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Emergency Kill Switch is actively engaged. Disable kill switch to start agent."
        )

    try:
        execution_id = await orchestrator.start_execution(
            user_id=current_user.id,
            task_type=payload.task_type
        )
        
        # Load created execution record
        res = await db.execute(
            select(AgentExecution)
            .options(selectinload(AgentExecution.events))
            .where(AgentExecution.id == execution_id)
        )
        exec_record = res.scalar_one()
        return exec_record

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to start agent: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to initialize agent: {str(e)}")

@router.post("/stop/{execution_id}")
async def stop_agent_execution(
    execution_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    stopped = orchestrator.stop_execution(execution_id)
    res = await db.execute(select(AgentExecution).where(AgentExecution.id == execution_id, AgentExecution.user_id == current_user.id))
    exec_rec = res.scalar_one_or_none()
    if exec_rec:
        exec_rec.status = "STOPPED"
        exec_rec.completed_at = datetime.utcnow()
        await db.commit()
    return {"status": "SUCCESS", "stopped": stopped, "execution_id": execution_id}

@router.post("/kill-switch")
async def toggle_kill_switch(
    payload: KillSwitchToggleRequest,
    current_user: User = Depends(get_current_active_user)
):
    if payload.engage:
        success = engage_kill_switch(payload.reason)
        msg = "Emergency Kill Switch ENGAGED. All running and future executions halted."
    else:
        success = disengage_kill_switch()
        msg = "Emergency Kill Switch disengaged. System restored."
    return {"success": success, "is_kill_switch_active": is_kill_switch_active(), "message": msg}

@router.get("/status", response_model=AgentStatusOut)
async def get_agent_status(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    # Fetch most recent execution
    res = await db.execute(
        select(AgentExecution)
        .options(selectinload(AgentExecution.events))
        .where(AgentExecution.user_id == current_user.id)
        .order_by(desc(AgentExecution.started_at))
        .limit(1)
    )
    recent = res.scalar_one_or_none()
    
    is_running = recent is not None and recent.status in ["RUNNING", "WAITING_APPROVAL"]
    is_paused = recent is not None and recent.status == "PAUSED"
    kill_switch = is_kill_switch_active()
    
    return AgentStatusOut(
        is_running=is_running,
        is_paused=is_paused,
        is_kill_switch_active=kill_switch,
        active_execution=recent,
        system_load="NORMAL"
    )

@router.get("/events")
async def stream_agent_events():
    """
    Server-Sent Events (SSE) endpoint providing live agent observability stream.
    """
    queue = orchestrator.subscribe_events()

    async def event_generator():
        try:
            # Yield initial connection heartbeat
            init_msg = json.dumps({"type": "HEARTBEAT", "message": "Connected to OpportunityOps Live Telemetry Stream"})
            yield f"data: {init_msg}\n\n"
            
            while True:
                # Wait for next event with keepalive timeout
                try:
                    event_data = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield f"data: {json.dumps(event_data)}\n\n"
                except asyncio.TimeoutError:
                    yield f": keepalive {datetime.utcnow().isoformat()}\n\n"
        finally:
            orchestrator.unsubscribe_events(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
