from typing import TypedDict, List, Dict, Any, Optional
from datetime import datetime

class AgentState(TypedDict):
    execution_id: str
    user_id: str
    profile_data: Dict[str, Any]
    current_stage: str
    current_task: str
    
    # Discovery & Ingestion
    raw_discovered: List[Dict[str, Any]]
    extracted_opportunities: List[Dict[str, Any]]
    validated_opportunities: List[Dict[str, Any]]
    deduplicated_opportunities: List[Dict[str, Any]]
    
    # Matching & Ranking
    evaluated_matches: List[Dict[str, Any]]
    top_opportunity: Optional[Dict[str, Any]]
    
    # Application & Drafting
    prepared_documents: List[Dict[str, Any]]
    application_id: Optional[str]
    
    # Human in the Loop & Approval
    approval_request_id: Optional[str]
    approval_status: str # PENDING, APPROVED, REJECTED
    approval_notes: Optional[str]
    
    # Browser Automation & Verification
    browser_form_fields: List[Dict[str, Any]]
    browser_screenshot: Optional[str]
    verification_passed: bool
    
    # Telemetry & Audit
    events: List[Dict[str, Any]]
    error: Optional[str]
    retry_count: int
    is_paused: bool
    is_stopped: bool


OpportunityOpsState = AgentState

