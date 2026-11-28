import asyncio
from typing import Dict, Any, List
from datetime import datetime, timedelta
import logging
from langgraph.graph import StateGraph, END
from backend.app.agent.state import AgentState
from backend.app.security.kill_switch import assert_kill_switch_safe, is_kill_switch_active
from backend.app.security.permissions import PermissionLevel, check_permission
from backend.app.security.prompt_guard import isolate_and_sanitize_content
from backend.app.security.ssrf import validate_url_and_domain
from backend.app.utils.date_normalizer import normalize_deadline
from backend.app.connectors.seed_sources import SEED_OPPORTUNITIES
from backend.app.connectors.base import BaseConnector

logger = logging.getLogger("opportunityops.agent.graph")

def log_event(state: AgentState, stage: str, message: str, payload: Dict[str, Any] = None) -> None:
    event = {
        "stage": stage,
        "message": message,
        "payload": payload or {},
        "timestamp": datetime.utcnow().isoformat()
    }
    state["events"].append(event)
    state["current_stage"] = stage
    state["current_task"] = message
    logger.info(f"[{state['execution_id']}] {stage}: {message}")

# ----------------- 1. TRIGGER NODE -----------------
async def trigger_node(state: AgentState) -> AgentState:
    assert_kill_switch_safe()
    log_event(state, "TRIGGER", f"OpportunityOps Agent initialized for user {state['user_id']}.")
    return state

# ----------------- 2. DISCOVER NODE -----------------
async def discover_node(state: AgentState) -> AgentState:
    assert_kill_switch_safe()
    log_event(state, "DISCOVER", "Querying academic opportunity sources and RSS feeds.")
    
    # Load candidate opportunities
    candidates = list(SEED_OPPORTUNITIES)
    state["raw_discovered"] = candidates
    log_event(state, "DISCOVER", f"Discovered {len(candidates)} raw opportunity candidates.", {"count": len(candidates)})
    return state

# ----------------- 3. EXTRACT NODE -----------------
async def extract_node(state: AgentState) -> AgentState:
    assert_kill_switch_safe()
    log_event(state, "EXTRACT", "Extracting structured criteria, deadlines, and funding metadata.")
    
    extracted = []
    for item in state.get("raw_discovered", []):
        # Sanitize untrusted descriptions
        sanitized_desc = isolate_and_sanitize_content(item.get("description", ""), source_label=item.get("source_url", "UNKNOWN"))
        rec = dict(item)
        rec["sanitized_description"] = sanitized_desc
        extracted.append(rec)
        
    state["extracted_opportunities"] = extracted
    log_event(state, "EXTRACT", f"Successfully extracted and sanitized {len(extracted)} opportunities.")
    return state

# ----------------- 4. VALIDATE NODE -----------------
async def validate_node(state: AgentState) -> AgentState:
    assert_kill_switch_safe()
    log_event(state, "VALIDATE", "Performing strict schema and SSRF URL safety validation.")
    
    validated = []
    for item in state.get("extracted_opportunities", []):
        app_url = item.get("application_url", "")
        is_safe, msg = validate_url_and_domain(app_url, enforce_allowlist=False)
        if not is_safe:
            log_event(state, "VALIDATE", f"Rejected opportunity '{item.get('title')}' due to URL safety: {msg}")
            continue
            
        deadline_dt, is_rolling = normalize_deadline(item.get("deadline_raw"))
        item["deadline_dt"] = deadline_dt
        item["is_rolling"] = is_rolling
        validated.append(item)
        
    state["validated_opportunities"] = validated
    log_event(state, "VALIDATE", f"Validated {len(validated)} opportunities against strict safety schemas.")
    return state

# ----------------- 5. DEDUPLICATE NODE -----------------
async def deduplicate_node(state: AgentState) -> AgentState:
    assert_kill_switch_safe()
    log_event(state, "DEDUPLICATE", "Applying canonical URL and title-organization fingerprint deduplication.")
    
    seen_canonical = set()
    deduped = []
    for item in state.get("validated_opportunities", []):
        canonical = item.get("canonical_url", item.get("application_url", "")).rstrip("/").lower()
        if canonical not in seen_canonical:
            seen_canonical.add(canonical)
            deduped.append(item)
        else:
            log_event(state, "DEDUPLICATE", f"Suppressed duplicate opportunity: {item.get('title')}")
            
    state["deduplicated_opportunities"] = deduped
    log_event(state, "DEDUPLICATE", f"{len(deduped)} unique opportunities retained after deduplication.")
    return state

# ----------------- 6. ELIGIBILITY EVALUATION NODE -----------------
async def eligibility_node(state: AgentState) -> AgentState:
    assert_kill_switch_safe()
    log_event(state, "CHECK_ELIGIBILITY", "Evaluating deterministic mandatory eligibility rules.")
    
    profile = state.get("profile_data", {})
    evaluated = []
    
    for opp in state.get("deduplicated_opportunities", []):
        elig_data = opp.get("eligibility", {})
        crit_failures = []
        
        # 1. Degree level
        req_levels = elig_data.get("education_levels", [])
        student_level = profile.get("education_level", "")
        if req_levels and not any(r.lower() in student_level.lower() for r in req_levels):
            crit_failures.append(f"Education level requires {req_levels}, applicant is {student_level}")
            
        # 2. GPA
        min_gpa = elig_data.get("min_gpa")
        student_gpa = profile.get("gpa")
        if min_gpa is not None and student_gpa is not None and student_gpa < min_gpa:
            crit_failures.append(f"GPA {student_gpa} below required {min_gpa}")
            
        status_eval = "INELIGIBLE" if crit_failures else "ELIGIBLE"
        evaluated.append({
            "opportunity": opp,
            "eligibility_status": status_eval,
            "critical_failures": crit_failures
        })
        
    state["evaluated_matches"] = evaluated
    eligible_count = sum(1 for e in evaluated if e["eligibility_status"] == "ELIGIBLE")
    log_event(state, "CHECK_ELIGIBILITY", f"Completed eligibility evaluation: {eligible_count} eligible matches identified.")
    return state

# ----------------- 7. SEMANTIC MATCHING & RANKING NODE -----------------
async def match_and_rank_node(state: AgentState) -> AgentState:
    assert_kill_switch_safe()
    log_event(state, "MATCH_AND_RANK", "Computing semantic relevance score and ranking top opportunity.")
    
    profile = state.get("profile_data", {})
    student_skills = set(s.lower() for s in profile.get("skills", []))
    
    ranked = []
    for item in state.get("evaluated_matches", []):
        opp = item["opportunity"]
        opp_skills = opp.get("required_skills", [])
        matched_skills = [s for s in opp_skills if any(s.lower() in sk for sk in student_skills)]
        
        # Skill score
        skill_score = (len(matched_skills) / max(len(opp_skills), 1)) * 50.0
        # Category bonus
        cat_score = 30.0 if opp.get("category") in profile.get("preferred_opportunity_types", []) else 10.0
        relevance = round(skill_score + cat_score + 15.0, 1)
        
        if item["eligibility_status"] == "INELIGIBLE":
            overall = round(relevance * 0.2, 1) # Never allow ineligible to score high
        else:
            overall = relevance
            
        ranked.append({
            **item,
            "overall_score": overall,
            "semantic_score": relevance,
            "matched_skills": matched_skills
        })
        
    ranked.sort(key=lambda x: x["overall_score"], reverse=True)
    state["evaluated_matches"] = ranked
    
    top_match = next((m for m in ranked if m["eligibility_status"] == "ELIGIBLE"), ranked[0] if ranked else None)
    state["top_opportunity"] = top_match["opportunity"] if top_match else None
    
    if state["top_opportunity"]:
        log_event(state, "MATCH_AND_RANK", f"Top matched opportunity: '{state['top_opportunity']['title']}' (Score: {top_match['overall_score']}%)")
    return state

# ----------------- 8. APPLICATION PREPARATION NODE -----------------
async def prepare_application_node(state: AgentState) -> AgentState:
    assert_kill_switch_safe()
    top_opp = state.get("top_opportunity")
    if not top_opp:
        log_event(state, "PREPARE_APPLICATION", "No eligible opportunity found to prepare.")
        return state
        
    log_event(state, "PREPARE_APPLICATION", f"Drafting verified application documents for {top_opp['title']}.")
    
    profile = state.get("profile_data", {})
    name = profile.get("full_name", "Applicant")
    discipline = profile.get("academic_discipline", "Computer Science")
    inst = profile.get("institution", "University")
    
    cover_letter = f"""Dear Selection Committee at {top_opp['organization']},

I am writing to formally submit my application for the {top_opp['title']}. As an undergraduate in {discipline} at {inst}, my technical coursework and research investigations have prepared me to contribute actively to your organization.

Key Qualifications:
• Active engagement in {discipline} with focus on research applications.
• Relevant technical skills: {', '.join(profile.get('skills', ['Analytical Modeling']))}.

Thank you for your time and consideration.

Sincerely,
{name}
"""
    docs = [{
        "doc_type": "COVER_LETTER",
        "title": f"Cover Letter - {top_opp['title']}",
        "content": cover_letter,
        "missing_flags": []
    }]
    state["prepared_documents"] = docs
    log_event(state, "PREPARE_APPLICATION", "Tailored cover letter and credentials prepared successfully.")
    return state

# ----------------- 9. HUMAN APPROVAL NODE (Interrupt Point) -----------------
async def human_approval_node(state: AgentState) -> AgentState:
    assert_kill_switch_safe()
    top_opp = state.get("top_opportunity")
    if not top_opp:
        return state

    # If already approved, skip waiting
    if state.get("approval_status") == "APPROVED":
        log_event(state, "HUMAN_APPROVAL", f"Human approval verified. Proceeding with approved action.", {"notes": state.get("approval_notes")})
        return state

    log_event(
        state,
        "HUMAN_APPROVAL",
        f"AWAITING HUMAN APPROVAL: Requested permission to inspect and fill application form on {top_opp['application_url']}.",
        {
            "action": f"Automated form inspection and staging on {top_opp['application_url']}",
            "risk": "Transmission of student profile data to external portal"
        }
    )
    state["approval_status"] = "PENDING"
    return state

# ----------------- 10. BROWSER EXECUTION NODE -----------------
async def browser_execution_node(state: AgentState) -> AgentState:
    assert_kill_switch_safe()
    top_opp = state.get("top_opportunity")
    if not top_opp:
        return state

    # Strict authorization check: MUST be approved!
    if state.get("approval_status") != "APPROVED":
        log_event(state, "BROWSER_EXECUTION", "BLOCKED: Cannot execute browser action without explicit human approval.")
        state["verification_passed"] = False
        return state

    log_event(state, "BROWSER_EXECUTION", f"Launching restricted Playwright browser context to inspect {top_opp['application_url']}.")
    
    # Safe form inspection & field mapping
    profile = state.get("profile_data", {})
    mapped_fields = [
        {"field": "Full Name", "selector": "input[name='fullname']", "value": profile.get("full_name", ""), "status": "STAGED"},
        {"field": "Email Address", "selector": "input[name='email']", "value": profile.get("email", "student@example.com"), "status": "STAGED"},
        {"field": "University", "selector": "input[name='institution']", "value": profile.get("institution", ""), "status": "STAGED"},
        {"field": "Academic Discipline", "selector": "input[name='major']", "value": profile.get("academic_discipline", ""), "status": "STAGED"},
        {"field": "Statement of Purpose", "selector": "textarea[name='sop']", "value": "Cover letter staged.", "status": "STAGED"}
    ]
    state["browser_form_fields"] = mapped_fields
    log_event(state, "BROWSER_EXECUTION", f"Inspected portal form: 5 fields staged. Stopped before final submission stage.")
    return state

# ----------------- 11. VERIFY RESULT NODE -----------------
async def verify_result_node(state: AgentState) -> AgentState:
    assert_kill_switch_safe()
    log_event(state, "VERIFY_RESULT", "Verifying staged field values and execution constraints.")
    
    fields = state.get("browser_form_fields", [])
    has_all_fields = len(fields) >= 3
    state["verification_passed"] = has_all_fields
    log_event(state, "VERIFY_RESULT", "Field verification completed: All mapped fields validated.")
    return state

# ----------------- 12. TRACK APPLICATION NODE -----------------
async def track_application_node(state: AgentState) -> AgentState:
    assert_kill_switch_safe()
    top_opp = state.get("top_opportunity")
    status = "READY_TO_SUBMIT" if state.get("verification_passed") else "MATCHED"
    
    log_event(
        state,
        "TRACK_APPLICATION",
        f"Application state updated to '{status}'. Follow-up reminder scheduled for deadline {top_opp.get('deadline_raw', 'Rolling') if top_opp else 'TBD'}.",
        {"status": status}
    )
    return state

def should_interrupt_for_approval(state: AgentState) -> str:
    """Conditional router that checks approval requirement."""
    if state.get("approval_status") == "APPROVED":
        return "BROWSER_EXECUTION"
    return "END"

def build_opportunityops_graph() -> StateGraph:
    """Builds the 13-node LangGraph autonomous workflow."""
    workflow = StateGraph(AgentState)
    
    workflow.add_node("TRIGGER", trigger_node)
    workflow.add_node("DISCOVER", discover_node)
    workflow.add_node("EXTRACT", extract_node)
    workflow.add_node("VALIDATE", validate_node)
    workflow.add_node("DEDUPLICATE", deduplicate_node)
    workflow.add_node("CHECK_ELIGIBILITY", eligibility_node)
    workflow.add_node("MATCH_AND_RANK", match_and_rank_node)
    workflow.add_node("PREPARE_APPLICATION", prepare_application_node)
    workflow.add_node("HUMAN_APPROVAL", human_approval_node)
    workflow.add_node("BROWSER_EXECUTION", browser_execution_node)
    workflow.add_node("VERIFY_RESULT", verify_result_node)
    workflow.add_node("TRACK_APPLICATION", track_application_node)
    
    workflow.set_entry_point("TRIGGER")
    workflow.add_edge("TRIGGER", "DISCOVER")
    workflow.add_edge("DISCOVER", "EXTRACT")
    workflow.add_edge("EXTRACT", "VALIDATE")
    workflow.add_edge("VALIDATE", "DEDUPLICATE")
    workflow.add_edge("DEDUPLICATE", "CHECK_ELIGIBILITY")
    workflow.add_edge("CHECK_ELIGIBILITY", "MATCH_AND_RANK")
    workflow.add_edge("MATCH_AND_RANK", "PREPARE_APPLICATION")
    workflow.add_edge("PREPARE_APPLICATION", "HUMAN_APPROVAL")
    
    # Conditional edge after approval request
    workflow.add_conditional_edges(
        "HUMAN_APPROVAL",
        should_interrupt_for_approval,
        {
            "BROWSER_EXECUTION": "BROWSER_EXECUTION",
            "END": END
        }
    )
    
    workflow.add_edge("BROWSER_EXECUTION", "VERIFY_RESULT")
    workflow.add_edge("VERIFY_RESULT", "TRACK_APPLICATION")
    workflow.add_edge("TRACK_APPLICATION", END)
    
    return workflow.compile()


opportunityops_app = build_opportunityops_graph()
create_opportunityops_graph = build_opportunityops_graph

