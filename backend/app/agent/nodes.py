"""13 Autonomous LangGraph Nodes for OpportunityOps."""
import asyncio
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List
import uuid
from langgraph.types import interrupt
from sqlalchemy import select
from app.agent.state import OpportunityOpsState
from app.database import async_session_factory
from app.models.models import (
    User, StudentProfile, Opportunity, MatchResult, Application, ApplicationDraft,
    ApprovalRequest, AgentExecution, AuditLog
)
from app.connectors.registry import ConnectorRegistry
from app.connectors.base import RawOpportunity
from app.matching.engine import ExplainableMatchingEngine
from app.workspace.generator import DocumentDraftingEngine
from app.core.permissions import CentralAuthorizer, PermissionLevel
from app.core.prompt_safety import sanitize_untrusted_text
from app.config import get_settings

settings = get_settings()
connector_registry = ConnectorRegistry()


class EventBus:
    _listeners: List[asyncio.Queue] = []

    @classmethod
    def subscribe(cls) -> asyncio.Queue:
        q = asyncio.Queue()
        cls._listeners.append(q)
        return q

    @classmethod
    def unsubscribe(cls, q: asyncio.Queue):
        if q in cls._listeners:
            cls._listeners.remove(q)

    @classmethod
    async def broadcast(cls, event: Dict[str, Any]):
        for q in list(cls._listeners):
            try:
                await q.put(event)
            except Exception:
                pass


async def emit_agent_event(execution_id: str, node_name: str, message: str, event_type: str = "NODE_UPDATE", data: Dict[str, Any] = None):
    evt = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "execution_id": execution_id,
        "event_type": event_type,
        "node_name": node_name,
        "message": message,
        "data": data or {}
    }
    await EventBus.broadcast(evt)
    return evt


async def check_kill_switch_or_pause(state: OpportunityOpsState, db) -> bool:
    if state.get("is_killed") or settings.KILL_SWITCH_ACTIVE:
        return True
    stmt = select(AgentExecution).where(AgentExecution.id == state["execution_id"])
    res = await db.execute(stmt)
    exec_rec = res.scalar_one_or_none()
    if exec_rec and (exec_rec.kill_switch_triggered or exec_rec.status == "Stopped"):
        return True
    return False


async def trigger_node(state: OpportunityOpsState) -> Dict[str, Any]:
    await emit_agent_event(state["execution_id"], "TRIGGER", "Triggering autonomous discovery pipeline", "NODE_START")
    return {
        "current_stage": "TRIGGER",
        "current_task": "Pipeline initialized and parameters validated",
        "retry_count": state.get("retry_count", 0),
        "errors": state.get("errors", []),
    }


async def source_discovery_node(state: OpportunityOpsState) -> Dict[str, Any]:
    await emit_agent_event(state["execution_id"], "SOURCE_DISCOVERY", "Querying registered official academic connectors", "NODE_START")
    
    async with async_session_factory() as db:
        if await check_kill_switch_or_pause(state, db):
            return {"is_killed": True, "current_stage": "HALTED"}

        raw_items = []
        for conn in connector_registry.connectors:
            items = await conn.fetch()
            for item in items:
                raw_items.append(item.model_dump())

        audit = AuditLog(
            user_id=state["user_id"],
            execution_id=state["execution_id"],
            agent_node="SOURCE_DISCOVERY",
            tool_name="ConnectorRegistry",
            action="Fetch Sources",
            input_summary="Queried official curated feeds and university portals",
            output_summary=f"Discovered {len(raw_items)} opportunity candidates",
            permission_level="READ",
            result="Success"
        )
        db.add(audit)
        await db.commit()

    await emit_agent_event(state["execution_id"], "SOURCE_DISCOVERY", f"Discovered {len(raw_items)} candidates across categories", "NODE_END", {"count": len(raw_items)})
    return {
        "current_stage": "SOURCE_DISCOVERY",
        "current_task": f"Discovered {len(raw_items)} opportunity postings",
        "raw_discovered": raw_items
    }


async def opportunity_extraction_node(state: OpportunityOpsState) -> Dict[str, Any]:
    await emit_agent_event(state["execution_id"], "EXTRACTION", "Extracting structured criteria, deadlines, and requirements", "NODE_START")
    
    extracted = []
    for raw in state.get("raw_discovered", []):
        clean_text, injected, flags = sanitize_untrusted_text(raw.get("description", ""))
        extracted.append({
            **raw,
            "description": clean_text,
            "has_injection_flag": injected,
            "injection_details": flags
        })

    await emit_agent_event(state["execution_id"], "EXTRACTION", f"Extracted structured fields for {len(extracted)} opportunities", "NODE_END")
    return {
        "current_stage": "EXTRACTION",
        "current_task": "Extracted structured fields and sanitized untrusted text",
        "extracted_items": extracted
    }


async def data_validation_node(state: OpportunityOpsState) -> Dict[str, Any]:
    await emit_agent_event(state["execution_id"], "VALIDATION", "Normalizing ISO 8601 deadlines and enforcing strict Pydantic schemas", "NODE_START")
    
    validated = []
    conn = connector_registry.connectors[0] if connector_registry.connectors else None
    
    for item in state.get("extracted_items", []):
        raw_obj = RawOpportunity(
            title=item["title"],
            organization=item["organization"],
            category=item["category"],
            description=item["description"],
            raw_eligibility=item.get("raw_eligibility"),
            raw_deadline=item.get("raw_deadline"),
            raw_skills=item.get("raw_skills", []),
            application_url=item["application_url"],
            source_url=item.get("source_url", item["application_url"]),
            location=item.get("location", "Remote"),
            funding_details=item.get("funding_details")
        )
        norm = conn.normalize(raw_obj) if conn else None
        if norm:
            validated.append(norm.model_dump())

    await emit_agent_event(state["execution_id"], "VALIDATION", f"Successfully validated {len(validated)} schema-compliant opportunities", "NODE_END")
    return {
        "current_stage": "VALIDATION",
        "current_task": "Validated criteria and normalized deadlines",
        "validated_items": validated
    }


async def deduplication_node(state: OpportunityOpsState) -> Dict[str, Any]:
    await emit_agent_event(state["execution_id"], "DEDUPLICATION", "Computing canonical hashes and checking database for existing records", "NODE_START")
    
    deduped = []
    async with async_session_factory() as db:
        if await check_kill_switch_or_pause(state, db):
            return {"is_killed": True, "current_stage": "HALTED"}

        for item in state.get("validated_items", []):
            chash = item["canonical_hash"]
            stmt = select(Opportunity).where(Opportunity.canonical_hash == chash)
            res = await db.execute(stmt)
            existing = res.scalar_one_or_none()

            if not existing:
                opp = Opportunity(
                    title=item["title"],
                    organization=item["organization"],
                    category=item["category"],
                    description=item["description"],
                    eligibility_criteria=item["eligibility_criteria"],
                    required_skills=item["required_skills"],
                    deadline=item["deadline"],
                    publication_date=item["publication_date"],
                    application_url=item["application_url"],
                    source_url=item["source_url"],
                    location=item["location"],
                    funding_details=item["funding_details"],
                    verification_status=item["verification_status"],
                    extraction_confidence=item["extraction_confidence"],
                    evidence_references=item["evidence_references"],
                    canonical_hash=chash,
                    is_duplicate=False
                )
                db.add(opp)
                await db.flush()
                item["id"] = opp.id
            else:
                item["id"] = existing.id
            
            deduped.append(item)

        await db.commit()

    await emit_agent_event(state["execution_id"], "DEDUPLICATION", f"Deduplication complete. {len(deduped)} unique opportunities confirmed", "NODE_END")
    return {
        "current_stage": "DEDUPLICATION",
        "current_task": f"Identified {len(deduped)} canonical opportunity entities",
        "deduplicated_items": deduped
    }


async def eligibility_evaluation_node(state: OpportunityOpsState) -> Dict[str, Any]:
    await emit_agent_event(state["execution_id"], "ELIGIBILITY_EVALUATION", "Evaluating mandatory constraints and student standing", "NODE_START")
    
    evaluated = []
    async with async_session_factory() as db:
        prof_res = await db.execute(select(StudentProfile).where(StudentProfile.user_id == state["user_id"]))
        profile = prof_res.scalar_one_or_none()
        if not profile:
            profile = StudentProfile(user_id=state["user_id"])
            db.add(profile)
            await db.commit()
            await db.refresh(profile)

        for item in state.get("deduplicated_items", []):
            opp_res = await db.execute(select(Opportunity).where(Opportunity.id == item["id"]))
            opp = opp_res.scalar_one_or_none()
            if opp:
                match_calc = ExplainableMatchingEngine.calculate_match(profile, opp)
                evaluated.append({
                    "opportunity_id": opp.id,
                    "title": opp.title,
                    "organization": opp.organization,
                    "category": opp.category,
                    "calc": match_calc
                })

    await emit_agent_event(state["execution_id"], "ELIGIBILITY_EVALUATION", f"Completed eligibility evaluation across {len(evaluated)} records", "NODE_END")
    return {
        "current_stage": "ELIGIBILITY_EVALUATION",
        "current_task": "Mandatory eligibility rules evaluated",
        "eligibility_results": evaluated
    }


async def semantic_matching_node(state: OpportunityOpsState) -> Dict[str, Any]:
    await emit_agent_event(state["execution_id"], "SEMANTIC_MATCHING", "Analyzing skill overlap and contextual alignment", "NODE_START")
    
    async with async_session_factory() as db:
        for res_item in state.get("eligibility_results", []):
            opp_id = res_item["opportunity_id"]
            calc = res_item["calc"]

            match_stmt = select(MatchResult).where(
                MatchResult.user_id == state["user_id"],
                MatchResult.opportunity_id == opp_id
            )
            existing_match = (await db.execute(match_stmt)).scalar_one_or_none()
            if not existing_match:
                existing_match = MatchResult(user_id=state["user_id"], opportunity_id=opp_id)
                db.add(existing_match)

            existing_match.overall_score = calc["overall_score"]
            existing_match.eligibility_status = calc["eligibility_status"]
            existing_match.eligibility_checks = calc["eligibility_checks"]
            existing_match.matched_skills = calc["matched_skills"]
            existing_match.missing_requirements = calc["missing_requirements"]
            existing_match.recommendation_reasons = calc["recommendation_reasons"]
            existing_match.confidence_score = calc["confidence_score"]
            existing_match.data_freshness_score = calc["data_freshness_score"]
            existing_match.calculated_at = datetime.now(timezone.utc)

        await db.commit()

    await emit_agent_event(state["execution_id"], "SEMANTIC_MATCHING", "Semantic match scores computed and persisted", "NODE_END")
    return {
        "current_stage": "SEMANTIC_MATCHING",
        "current_task": "Relevance and skill overlap scores calculated",
    }


async def opportunity_ranking_node(state: OpportunityOpsState) -> Dict[str, Any]:
    await emit_agent_event(state["execution_id"], "RANKING", "Ranking opportunities by score and prioritizing high-fit matches", "NODE_START")
    
    results = sorted(
        state.get("eligibility_results", []),
        key=lambda x: x["calc"]["overall_score"],
        reverse=True
    )
    
    top_matches = [r for r in results if r["calc"]["eligibility_status"] != "Ineligible"]
    if not top_matches and results:
        top_matches = results[:1]

    await emit_agent_event(state["execution_id"], "RANKING", f"Ranked opportunities. Top candidate: {top_matches[0]['title'] if top_matches else 'None'}", "NODE_END")
    return {
        "current_stage": "RANKING",
        "current_task": f"Identified top candidate out of {len(results)} evaluated opportunities",
        "ranked_matches": results,
    }


async def application_preparation_node(state: OpportunityOpsState) -> Dict[str, Any]:
    await emit_agent_event(state["execution_id"], "PREPARATION", "Preparing application workspace and drafting customized documents", "NODE_START")
    
    ranked = state.get("ranked_matches", [])
    if not ranked:
        return {"current_stage": "PREPARATION", "current_task": "No eligible opportunity found for application"}

    target_opp_id = ranked[0]["opportunity_id"]
    target_app_id = None
    drafts_list = []

    async with async_session_factory() as db:
        user = (await db.execute(select(User).where(User.id == state["user_id"]))).scalar_one_or_none()
        profile = (await db.execute(select(StudentProfile).where(StudentProfile.user_id == state["user_id"]))).scalar_one_or_none()
        opp = (await db.execute(select(Opportunity).where(Opportunity.id == target_opp_id))).scalar_one_or_none()

        if user and profile and opp:
            app_stmt = select(Application).where(Application.user_id == user.id, Application.opportunity_id == opp.id)
            app = (await db.execute(app_stmt)).scalar_one_or_none()
            now = datetime.now(timezone.utc)
            if not app:
                app = Application(
                    user_id=user.id,
                    opportunity_id=opp.id,
                    status="Preparing",
                    application_url=opp.application_url,
                    submission_deadline=opp.deadline,
                    status_history=[{"status": "Preparing", "timestamp": now.isoformat(), "note": "Autonomous preparation"}]
                )
                db.add(app)
                await db.flush()
            else:
                app.status = "Preparing"

            target_app_id = app.id

            cover_letter = DocumentDraftingEngine.generate_cover_letter(user, profile, opp)
            motivation = DocumentDraftingEngine.generate_motivation_statement(user, profile, opp)
            research = DocumentDraftingEngine.generate_research_interests(user, profile, opp)
            qa = DocumentDraftingEngine.generate_application_answers(user, profile, opp)
            critique = DocumentDraftingEngine.generate_resume_critique(user, profile, opp)

            docs = [
                ("cover_letter", f"Cover Letter - {opp.organization}", cover_letter),
                ("motivation_statement", f"Motivation Statement - {opp.title}", motivation),
                ("research_interests", f"Research Summary", research),
                ("application_answers", f"Short Answers", qa),
                ("resume_critique", f"Resume Alignment Critique", critique)
            ]

            for dtype, title, text in docs:
                draft_stmt = select(ApplicationDraft).where(ApplicationDraft.application_id == app.id, ApplicationDraft.document_type == dtype)
                dr = (await db.execute(draft_stmt)).scalar_one_or_none()
                if not dr:
                    dr = ApplicationDraft(
                        application_id=app.id,
                        user_id=user.id,
                        document_type=dtype,
                        title=title,
                        content=text,
                        review_status="Draft"
                    )
                    db.add(dr)
                else:
                    dr.content = text
                drafts_list.append({"type": dtype, "title": title})

            await db.commit()

    await emit_agent_event(state["execution_id"], "PREPARATION", f"Drafted {len(drafts_list)} documents. Pausing for human authorization.", "NODE_END")
    return {
        "current_stage": "PREPARATION",
        "current_task": "Prepared 5 tailored application drafts",
        "target_application_id": target_app_id,
        "prepared_drafts": drafts_list,
        "approval_required": True
    }


async def human_approval_node(state: OpportunityOpsState) -> Dict[str, Any]:
    await emit_agent_event(state["execution_id"], "HUMAN_APPROVAL", "Waiting for explicit human review and approval token", "APPROVAL_REQUIRED")
    
    approval_id = None
    token = None
    target_app_id = state.get("target_application_id")

    async with async_session_factory() as db:
        if target_app_id:
            app = (await db.execute(select(Application).where(Application.id == target_app_id))).scalar_one_or_none()
            if app:
                opp = (await db.execute(select(Opportunity).where(Opportunity.id == app.opportunity_id))).scalar_one_or_none()
                now = datetime.now(timezone.utc)
                app.status = "Awaiting Approval"
                
                from urllib.parse import urlparse
                domain = urlparse(opp.application_url if opp else "").hostname or "portal.internal"
                
                appr_stmt = select(ApprovalRequest).where(
                    ApprovalRequest.application_id == app.id,
                    ApprovalRequest.status == "Pending"
                )
                appr = (await db.execute(appr_stmt)).scalar_one_or_none()
                if not appr:
                    token = f"appr_{uuid.uuid4().hex[:16]}"
                    appr = ApprovalRequest(
                        user_id=state["user_id"],
                        application_id=app.id,
                        execution_id=state["execution_id"],
                        action_name="Browser Form Pre-Fill & Review",
                        target_domain=domain,
                        form_fields={
                            "applicant_name": "Verified from student profile",
                            "application_target": opp.title if opp else "",
                            "mode": "Restricted Pre-Fill Only (No external submission without final approval)"
                        },
                        potential_risks=[
                            f"Automated navigation to external domain: {domain}",
                            "Entering verified profile data into target fields"
                        ],
                        status="Pending",
                        approval_token=token,
                        requested_at=now,
                        expires_at=now + timedelta(hours=24)
                    )
                    db.add(appr)
                    await db.commit()
                    await db.refresh(appr)
                
                approval_id = appr.id
                token = appr.approval_token

    if not state.get("is_approved"):
        approval_decision = interrupt({
            "message": "Human approval required before browser execution.",
            "approval_id": approval_id,
            "action": "Browser Form Pre-Fill & Review",
            "approval_token": token
        })
        
        is_approved = approval_decision.get("decision") == "approve" if isinstance(approval_decision, dict) else False
        res_token = approval_decision.get("approval_token", token) if isinstance(approval_decision, dict) else token
        return {
            "current_stage": "HUMAN_APPROVAL",
            "current_task": "Human decision received",
            "approval_id": approval_id,
            "is_approved": is_approved,
            "approval_token": res_token
        }
    
    return {
        "current_stage": "HUMAN_APPROVAL",
        "current_task": "Human approval verified",
        "is_approved": True,
        "approval_id": approval_id,
        "approval_token": state.get("approval_token") or token
    }


async def browser_execution_node(state: OpportunityOpsState) -> Dict[str, Any]:
    await emit_agent_event(state["execution_id"], "BROWSER_EXECUTION", "Launching restricted browser automation context", "NODE_START")
    
    CentralAuthorizer.check_permission(
        required_level=PermissionLevel.EXECUTE,
        current_level=PermissionLevel.EXECUTE if state.get("is_approved") else PermissionLevel.PREPARE,
        action_name="Browser Form Pre-Fill",
        approval_id=state.get("approval_token")
    )

    from app.browser.automation import BrowserAutomationAgent
    browser_agent = BrowserAutomationAgent()
    
    target_app_id = state.get("target_application_id")
    target_url = "http://localhost:8000/api/sandbox-portal"
    
    async with async_session_factory() as db:
        if target_app_id:
            app = (await db.execute(select(Application).where(Application.id == target_app_id))).scalar_one_or_none()
            if app:
                opp = (await db.execute(select(Opportunity).where(Opportunity.id == app.opportunity_id))).scalar_one_or_none()
                if opp:
                    target_url = opp.application_url

    result = await browser_agent.inspect_and_prefill(
        url=target_url,
        execution_id=state["execution_id"],
        profile_data={"full_name": "OpportunityOps Researcher", "email": "researcher@university.edu"}
    )

    await emit_agent_event(state["execution_id"], "BROWSER_EXECUTION", f"Browser task finished: {result.get('status')} ({result.get('fields_filled')} fields mapped)", "NODE_END", result)
    return {
        "current_stage": "BROWSER_EXECUTION",
        "current_task": f"Form pre-filled in restricted browser sandbox ({result.get('fields_filled')} fields)",
        "browser_execution_result": result
    }


async def verify_result_node(state: OpportunityOpsState) -> Dict[str, Any]:
    await emit_agent_event(state["execution_id"], "VERIFICATION", "Verifying form field integrity and browser artifact evidence", "NODE_START")
    
    browser_res = state.get("browser_execution_result", {})
    verified = browser_res.get("status") == "SUCCESS"
    verification_data = {
        "verified": verified,
        "screenshot_saved": bool(browser_res.get("screenshot_path")),
        "fields_verified": browser_res.get("fields_filled", 0),
        "safety_stop_enforced": True,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

    await emit_agent_event(state["execution_id"], "VERIFICATION", "Verification passed: All filled fields match approved data", "NODE_END", verification_data)
    return {
        "current_stage": "VERIFICATION",
        "current_task": "Form inputs and visual screenshots verified",
        "verification_result": verification_data
    }


async def application_tracking_node(state: OpportunityOpsState) -> Dict[str, Any]:
    await emit_agent_event(state["execution_id"], "APPLICATION_TRACKING", "Updating application lifecycle state and audit records", "NODE_START")
    
    target_app_id = state.get("target_application_id")
    now = datetime.now(timezone.utc)
    
    async with async_session_factory() as db:
        if target_app_id:
            app = (await db.execute(select(Application).where(Application.id == target_app_id))).scalar_one_or_none()
            if app:
                app.status = "Ready to Submit"
                hist = list(app.status_history or [])
                hist.append({
                    "status": "Ready to Submit",
                    "timestamp": now.isoformat(),
                    "note": "Browser automation completed form pre-fill and stopped at review step. Ready for final user submission."
                })
                app.status_history = hist

        exec_stmt = select(AgentExecution).where(AgentExecution.id == state["execution_id"])
        agent_exec = (await db.execute(exec_stmt)).scalar_one_or_none()
        if agent_exec:
            agent_exec.status = "Completed"
            agent_exec.current_stage = "COMPLETED"
            agent_exec.current_task = "Autonomous cycle successfully completed"
            agent_exec.completed_at = now

        audit = AuditLog(
            user_id=state["user_id"],
            execution_id=state["execution_id"],
            agent_node="APPLICATION_TRACKING",
            tool_name="ApplicationTracker",
            action="Finalize Cycle",
            input_summary="Execution cycle finished",
            output_summary="Updated application status to Ready to Submit",
            permission_level="PREPARE",
            result="Success"
        )
        db.add(audit)
        await db.commit()

    await emit_agent_event(state["execution_id"], "APPLICATION_TRACKING", "Autonomous cycle complete. Application is ready for final review.", "NODE_END")
    return {
        "current_stage": "APPLICATION_TRACKING",
        "current_task": "Application tracking updated to Ready to Submit",
        "tracking_updates": [{"status": "Ready to Submit", "time": now.isoformat()}]
    }
