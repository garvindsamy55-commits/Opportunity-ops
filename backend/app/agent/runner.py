"""Agent Execution Runner: manages async agent loops, pause/resume, and kill switch."""
import asyncio
from typing import Dict, Any, Optional
import uuid
from datetime import datetime, timezone
from sqlalchemy import select
from app.agent.graph import opportunityops_app
from app.database import async_session_factory
from app.models.models import AgentExecution, AuditLog
from app.agent.nodes import emit_agent_event


class AgentRunner:
    _active_tasks: Dict[str, asyncio.Task] = {}
    _paused_states: Dict[str, bool] = {}

    @classmethod
    async def start_execution(cls, user_id: str, categories: Optional[list] = None) -> str:
        execution_id = f"exec_{uuid.uuid4().hex[:12]}"
        now = datetime.now(timezone.utc)

        async with async_session_factory() as db:
            agent_exec = AgentExecution(
                id=execution_id,
                user_id=user_id,
                status="Running",
                current_stage="TRIGGER",
                current_task="Starting autonomous opportunity cycle",
                started_at=now
            )
            db.add(agent_exec)
            
            audit = AuditLog(
                user_id=user_id,
                execution_id=execution_id,
                agent_node="RUNNER",
                tool_name="AgentRunner",
                action="Start Execution",
                input_summary=f"Categories: {categories or 'All'}",
                output_summary=f"Started execution {execution_id}",
                permission_level="READ",
                result="Success"
            )
            db.add(audit)
            await db.commit()

        initial_state = {
            "execution_id": execution_id,
            "user_id": user_id,
            "current_stage": "TRIGGER",
            "current_task": "Starting discovery pipeline",
            "categories": categories or [],
            "target_opportunity_ids": [],
            "raw_discovered": [],
            "extracted_items": [],
            "validated_items": [],
            "deduplicated_items": [],
            "eligibility_results": [],
            "ranked_matches": [],
            "target_application_id": None,
            "prepared_drafts": [],
            "approval_required": False,
            "approval_id": None,
            "is_approved": False,
            "approval_token": None,
            "browser_execution_result": None,
            "verification_result": None,
            "tracking_updates": [],
            "events": [],
            "errors": [],
            "retry_count": 0,
            "is_killed": False,
            "is_paused": False
        }

        task = asyncio.create_task(cls._run_graph_task(execution_id, initial_state))
        cls._active_tasks[execution_id] = task
        return execution_id

    @classmethod
    async def _run_graph_task(cls, execution_id: str, state: dict):
        config = {"configurable": {"thread_id": execution_id}}
        try:
            async for output in opportunityops_app.astream(state, config=config):
                pass
        except Exception as e:
            await emit_agent_event(execution_id, "RUNNER", f"Agent paused or interrupted: {str(e)}", "ERROR")
            async with async_session_factory() as db:
                exec_stmt = select(AgentExecution).where(AgentExecution.id == execution_id)
                rec = (await db.execute(exec_stmt)).scalar_one_or_none()
                if rec and rec.status == "Running":
                    rec.status = "Awaiting Approval"
                    rec.error_details = str(e)
                    await db.commit()
        finally:
            cls._active_tasks.pop(execution_id, None)

    @classmethod
    async def resume_with_approval(cls, execution_id: str, approval_token: str, decision: str = "approve"):
        config = {"configurable": {"thread_id": execution_id}}
        human_input = {
            "decision": decision,
            "approval_token": approval_token
        }
        task = asyncio.create_task(cls._resume_graph_task(execution_id, human_input, config))
        cls._active_tasks[execution_id] = task
        return True

    @classmethod
    async def _resume_graph_task(cls, execution_id: str, human_input: dict, config: dict):
        try:
            from langgraph.types import Command
            async for output in opportunityops_app.astream(Command(resume=human_input), config=config):
                pass
        except Exception as e:
            await emit_agent_event(execution_id, "RUNNER", f"Resumed execution failed: {str(e)}", "ERROR")
        finally:
            cls._active_tasks.pop(execution_id, None)

    @classmethod
    async def pause_execution(cls, execution_id: str):
        cls._paused_states[execution_id] = True
        async with async_session_factory() as db:
            rec = (await db.execute(select(AgentExecution).where(AgentExecution.id == execution_id))).scalar_one_or_none()
            if rec:
                rec.is_paused = True
                rec.status = "Paused"
                await db.commit()
        await emit_agent_event(execution_id, "RUNNER", "Agent execution paused by user request", "PAUSED")

    @classmethod
    async def resume_execution(cls, execution_id: str):
        cls._paused_states[execution_id] = False
        async with async_session_factory() as db:
            rec = (await db.execute(select(AgentExecution).where(AgentExecution.id == execution_id))).scalar_one_or_none()
            if rec:
                rec.is_paused = False
                rec.status = "Running"
                await db.commit()
        await emit_agent_event(execution_id, "RUNNER", "Agent execution resumed", "RESUMED")

    @classmethod
    async def stop_execution(cls, execution_id: str):
        task = cls._active_tasks.get(execution_id)
        if task and not task.done():
            task.cancel()
        cls._active_tasks.pop(execution_id, None)
        
        async with async_session_factory() as db:
            rec = (await db.execute(select(AgentExecution).where(AgentExecution.id == execution_id))).scalar_one_or_none()
            if rec:
                rec.status = "Stopped"
                rec.completed_at = datetime.now(timezone.utc)
                await db.commit()
        await emit_agent_event(execution_id, "RUNNER", "Agent execution stopped by user", "STOPPED")

    @classmethod
    async def trigger_emergency_kill_switch(cls, user_id: str, db: Optional[Any] = None):
        from app.config import get_settings
        settings = get_settings()
        settings.KILL_SWITCH_ACTIVE = True

        for eid, task in list(cls._active_tasks.items()):
            if not task.done():
                task.cancel()
            await emit_agent_event(eid, "KILL_SWITCH", "EMERGENCY KILL SWITCH ACTIVATED. Halting all tool execution.", "EMERGENCY_HALT")

        cls._active_tasks.clear()

        async def _log_kill(session):
            running = await session.execute(select(AgentExecution).where(AgentExecution.status.in_(["Running", "Paused"])))
            for r in running.scalars().all():
                r.status = "Killed"
                r.kill_switch_triggered = True
                r.completed_at = datetime.now(timezone.utc)

            audit = AuditLog(
                user_id=user_id,
                agent_node="SAFETY",
                tool_name="EmergencyKillSwitch",
                action="Activate Emergency Kill Switch",
                input_summary="Emergency kill switch requested",
                output_summary="All active agent runs terminated immediately",
                permission_level="EXECUTE",
                result="Success"
            )
            session.add(audit)
            await session.commit()

        if db is not None:
            await _log_kill(db)
        else:
            async with async_session_factory() as session:
                await _log_kill(session)
