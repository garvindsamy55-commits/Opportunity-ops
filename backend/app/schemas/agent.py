from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

class AgentStartRequest(BaseModel):
    opportunity_id: Optional[str] = None
    task_type: str = Field(default="FULL_WORKFLOW", description="FULL_WORKFLOW, DISCOVER, EVALUATE, PREPARE")
    max_opportunities: int = 10

class AgentControlRequest(BaseModel):
    execution_id: str
    reason: Optional[str] = None

class AgentEventOut(BaseModel):
    id: str
    execution_id: str
    event_type: str
    stage: str
    message: str
    payload: Dict[str, Any]
    timestamp: datetime

    class Config:
        from_attributes = True

class AgentExecutionOut(BaseModel):
    id: str
    user_id: str
    status: str # IDLE, RUNNING, PAUSED, STOPPED, FAILED, COMPLETED, WAITING_APPROVAL
    current_stage: str
    current_task: str
    started_at: datetime
    completed_at: Optional[datetime]
    execution_duration_seconds: float
    retry_count: int
    error_details: Optional[str]
    token_usage: Dict[str, Any]
    created_at: datetime
    events: List[AgentEventOut] = Field(default_factory=list)

    class Config:
        from_attributes = True

class AgentStatusOut(BaseModel):
    is_running: bool
    is_paused: bool
    is_kill_switch_active: bool
    active_execution: Optional[AgentExecutionOut] = None
    system_load: str = "NORMAL"
