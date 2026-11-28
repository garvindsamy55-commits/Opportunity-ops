"""Pydantic schemas for matching engine, explainability, applications, and approvals."""
from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field


class EligibilityCheckDetail(BaseModel):
    passed: bool
    criterion: str
    student_value: Any
    requirement_value: Any
    explanation: str
    is_mandatory: bool = True


class MatchResultResponse(BaseModel):
    id: str
    opportunity_id: str
    opportunity_title: str
    organization: str
    category: str
    deadline: Optional[datetime]
    application_url: str
    overall_score: float
    eligibility_status: str
    eligibility_checks: Dict[str, Any]
    matched_skills: List[str]
    missing_requirements: List[str]
    recommendation_reasons: List[str]
    confidence_score: float
    data_freshness_score: float
    calculated_at: datetime

    model_config = {"from_attributes": True}


class ApplicationResponse(BaseModel):
    id: str
    user_id: str
    opportunity_id: str
    opportunity_title: str
    organization: str
    category: str
    status: str
    notes: Optional[str]
    submission_deadline: Optional[datetime]
    application_url: str
    submitted_at: Optional[datetime]
    documents: List[Dict[str, Any]]
    status_history: List[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DraftCreate(BaseModel):
    application_id: str
    document_type: str
    title: str
    content: str


class DraftUpdate(BaseModel):
    content: str
    title: Optional[str] = None
    review_status: Optional[str] = None


class DraftResponse(BaseModel):
    id: str
    application_id: str
    user_id: str
    document_type: str
    title: str
    content: str
    version: int
    review_status: str
    user_edited: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ApprovalResponse(BaseModel):
    id: str
    user_id: str
    application_id: str
    opportunity_title: str
    action_name: str
    target_domain: str
    form_fields: Dict[str, Any]
    uploaded_documents: List[str]
    potential_risks: List[str]
    status: str
    requested_at: datetime
    responded_at: Optional[datetime]
    expires_at: datetime
    approval_token: Optional[str]
    rejection_reason: Optional[str]

    model_config = {"from_attributes": True}


class ApprovalActionRequest(BaseModel):
    decision: str
    reason: Optional[str] = None


class AgentStartRequest(BaseModel):
    source_categories: Optional[List[str]] = None
    auto_prepare_applications: bool = True
    target_opportunity_ids: Optional[List[str]] = None


class AgentStatusResponse(BaseModel):
    status: str
    current_stage: str
    current_task: str
    total_discoveries: int
    total_matches: int
    retry_count: int
    token_usage: int
    is_paused: bool
    kill_switch_triggered: bool
    started_at: datetime
    completed_at: Optional[datetime]
    error_details: Optional[str]


class AgentEventMessage(BaseModel):
    timestamp: str
    event_type: str
    node_name: str
    message: str
    data: Optional[Dict[str, Any]] = None


class AuditLogResponse(BaseModel):
    id: str
    user_id: Optional[str]
    execution_id: Optional[str]
    timestamp: datetime
    agent_node: str
    tool_name: str
    action: str
    input_summary: str
    output_summary: str
    permission_level: str
    approval_ref: Optional[str]
    result: str
    error_details: Optional[str]

    model_config = {"from_attributes": True}
