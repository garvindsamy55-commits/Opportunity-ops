import asyncio
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from app.database import AsyncSession
from sqlalchemy.future import select
from backend.app.database import AsyncSessionLocal
from backend.app.models.agent import AgentExecution, AgentEvent, AuditLog
from backend.app.models.approval import ApprovalRequest
from backend.app.models.user import StudentProfile, User
from backend.app.agent.graph import build_opportunityops_graph
from backend.app.agent.state import AgentState
from backend.app.security.kill_switch import is_kill_switch_active, assert_kill_switch_safe
import logging

logger = logging.getLogger("opportunityops.agent.orchestrator")

class AgentOrchestrator:
    """
    Coordinates LangGraph autonomous execution, database checkpoints,
    human approval interrupts, and live SSE event broadcasting.
    """
    _instance = None
    
    def __init__(self):
        self.active_executions: Dict[str, Dict[str, Any]] = {}
        self.event_subscribers: List[asyncio.Queue] = []
        self.graph = build_opportunityops_graph()

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = AgentOrchestrator()
        return cls._instance

    async def broadcast_event(self, event_data: Dict[str, Any]):
        """Pushes events to all connected SSE clients."""
        for q in self.event_subscribers:
            try:
                await q.put(event_data)
            except Exception:
                pass

    def subscribe_events(self) -> asyncio.Queue:
        q = asyncio.Queue()
        self.event_subscribers.append(q)
        return q

    def unsubscribe_events(self, q: asyncio.Queue):
        if q in self.event_subscribers:
            self.event_subscribers.remove(q)

    async def start_execution(self, user_id: str, task_type: str = "FULL_WORKFLOW") -> str:
        """Initializes and runs the autonomous agent loop."""
        assert_kill_switch_safe()
        
        execution_id = str(uuid.uuid4())
        
        async with AsyncSessionLocal() as session:
            # Fetch user profile
            res = await session.execute(select(StudentProfile).where(StudentProfile.user_id == user_id))
            profile = res.scalar_one_or_none()
            if not profile:
                raise ValueError("Student profile must be created before launching autonomous agent.")

            profile_dict = {
                "full_name": profile.full_name,
                "education_level": profile.education_level,
                "academic_discipline": profile.academic_discipline,
                "institution": profile.institution,
                "country": profile.country,
                "gpa": profile.gpa,
                "skills": profile.skills or [],
                "interests": profile.interests or [],
                "preferred_opportunity_types": profile.preferred_opportunity_types or [],
                "location_preferences": profile.location_preferences or []
            }

            # Create DB execution record
            execution = AgentExecution(
                id=execution_id,
                user_id=user_id,
                status="RUNNING",
                current_stage="TRIGGER",
                current_task="Agent workflow initiated.",
                started_at=datetime.utcnow()
            )
            session.add(execution)

            # Create initial audit log
            audit = AuditLog(
                user_id=user_id,
                execution_id=execution_id,
                agent_node="TRIGGER",
                tool_name="AgentOrchestrator",
                action="start_execution",
                input_summary=f"Task Type: {task_type}",
                output_summary="Execution record initialized.",
                permission_level="READ",
                execution_result="SUCCESS"
            )
            session.add(audit)
            await session.commit()

        initial_state: AgentState = {
            "execution_id": execution_id,
            "user_id": user_id,
            "profile_data": profile_dict,
            "current_stage": "TRIGGER",
            "current_task": "Initializing agent loop.",
            "raw_discovered": [],
            "extracted_opportunities": [],
            "validated_opportunities": [],
            "deduplicated_opportunities": [],
            "evaluated_matches": [],
            "top_opportunity": None,
            "prepared_documents": [],
            "application_id": None,
            "approval_request_id": None,
            "approval_status": "NONE",
            "approval_notes": None,
            "browser_form_fields": [],
            "browser_screenshot": None,
            "verification_passed": False,
            "events": [],
            "error": None,
            "retry_count": 0,
            "is_paused": False,
            "is_stopped": False
        }

        self.active_executions[execution_id] = {
            "state": initial_state,
            "task": asyncio.create_task(self._run_loop(execution_id, initial_state))
        }

        await self.broadcast_event({
            "execution_id": execution_id,
            "event_type": "STAGE_TRANSITION",
            "stage": "TRIGGER",
            "message": "OpportunityOps Agent workflow initiated.",
            "timestamp": datetime.utcnow().isoformat()
        })

        return execution_id

    async def _run_loop(self, execution_id: str, state: AgentState):
        """Asynchronously executes graph nodes while persisting state."""
        try:
            # Run graph until completion or human approval interrupt
            final_state = await self.graph.ainvoke(state)
            self.active_executions[execution_id]["state"] = final_state

            async with AsyncSessionLocal() as session:
                res = await session.execute(select(AgentExecution).where(AgentExecution.id == execution_id))
                exec_record = res.scalar_one_or_none()
                if not exec_record:
                    return

                # Record all node events into DB
                for ev in final_state.get("events", []):
                    db_event = AgentEvent(
                        execution_id=execution_id,
                        event_type="STAGE_TRANSITION",
                        stage=ev["stage"],
                        message=ev["message"],
                        payload=ev.get("payload", {}),
                        timestamp=datetime.fromisoformat(ev["timestamp"]) if isinstance(ev["timestamp"], str) else datetime.utcnow()
                    )
                    session.add(db_event)
                    await self.broadcast_event({
                        "execution_id": execution_id,
                        "event_type": "STAGE_TRANSITION",
                        "stage": ev["stage"],
                        "message": ev["message"],
                        "payload": ev.get("payload", {}),
                        "timestamp": ev["timestamp"]
                    })

                # Check if halted at approval interrupt
                if final_state.get("approval_status") == "PENDING" and final_state.get("top_opportunity"):
                    exec_record.status = "WAITING_APPROVAL"
                    exec_record.current_stage = "HUMAN_APPROVAL"
                    exec_record.current_task = "Awaiting human authorization before external interaction."

                    top_opp = final_state["top_opportunity"]
                    # Create Approval Request record
                    approval_req = ApprovalRequest(
                        user_id=state["user_id"],
                        application_id="app-" + execution_id[:8],
                        execution_id=execution_id,
                        requested_action=f"Inspect and stage form fields on {top_opp['organization']} portal",
                        opportunity_title=top_opp["title"],
                        website_domain=top_opp.get("application_url", "").split("//")[-1].split("/")[0],
                        target_url=top_opp["application_url"],
                        form_fields=[
                            {"field": "Full Name", "value": state["profile_data"].get("full_name")},
                            {"field": "Academic Discipline", "value": state["profile_data"].get("academic_discipline")},
                            {"field": "Institution", "value": state["profile_data"].get("institution")}
                        ],
                        uploaded_documents=[{"title": f"Cover_Letter_{top_opp['title'][:20]}.pdf"}],
                        potential_risks=["External domain interaction", "Personal data transmission to third-party server"],
                        status="PENDING",
                        expires_at=datetime.utcnow() + timedelta(hours=24)
                    )
                    session.add(approval_req)
                    final_state["approval_request_id"] = approval_req.id
                    
                    # Audit log for approval interrupt
                    audit = AuditLog(
                        user_id=state["user_id"],
                        execution_id=execution_id,
                        agent_node="HUMAN_APPROVAL",
                        tool_name="HumanInterrupt",
                        action="approval_requested",
                        input_summary=f"Target: {top_opp['application_url']}",
                        output_summary="Workflow paused. Approval ticket created.",
                        permission_level="PREPARE",
                        execution_result="INTERRUPTED"
                    )
                    session.add(audit)

                else:
                    exec_record.status = "COMPLETED"
                    exec_record.completed_at = datetime.utcnow()
                    exec_record.current_stage = "COMPLETED"
                    exec_record.current_task = "Autonomous cycle complete."

                await session.commit()

        except Exception as e:
            logger.error(f"Agent loop failed for {execution_id}: {e}", exc_info=True)
            async with AsyncSessionLocal() as session:
                res = await session.execute(select(AgentExecution).where(AgentExecution.id == execution_id))
                exec_record = res.scalar_one_or_none()
                if exec_record:
                    exec_record.status = "FAILED"
                    exec_record.error_details = str(e)
                    exec_record.completed_at = datetime.utcnow()
                    await session.commit()

            await self.broadcast_event({
                "execution_id": execution_id,
                "event_type": "ERROR",
                "stage": "ERROR",
                "message": f"Execution error: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            })

    async def resume_after_approval(self, execution_id: str, is_approved: bool, notes: Optional[str] = None):
        """Resumes paused workflow after operator approval or rejection."""
        if execution_id not in self.active_executions:
            return False

        state = self.active_executions[execution_id]["state"]
        state["approval_status"] = "APPROVED" if is_approved else "REJECTED"
        state["approval_notes"] = notes

        if is_approved:
            # Continue second half of workflow
            asyncio.create_task(self._run_loop(execution_id, state))
        else:
            async with AsyncSessionLocal() as session:
                res = await session.execute(select(AgentExecution).where(AgentExecution.id == execution_id))
                exec_record = res.scalar_one_or_none()
                if exec_record:
                    exec_record.status = "STOPPED"
                    exec_record.current_task = f"Rejected by user: {notes or 'No reason provided'}"
                    exec_record.completed_at = datetime.utcnow()
                    await session.commit()

        return True

    def stop_execution(self, execution_id: str):
        if execution_id in self.active_executions:
            task = self.active_executions[execution_id].get("task")
            if task and not task.done():
                task.cancel()
            return True
        return False

orchestrator = AgentOrchestrator.get_instance()
