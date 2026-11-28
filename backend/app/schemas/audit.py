from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class AuditLogOut(BaseModel):
    id: str
    user_id: Optional[str]
    execution_id: Optional[str]
    timestamp: datetime
    agent_node: str
    tool_name: Optional[str]
    action: str
    input_summary: Optional[str]
    output_summary: Optional[str]
    permission_level: str # READ, PREPARE, EXECUTE
    approval_reference: Optional[str]
    execution_result: str # SUCCESS, FAILED, BLOCKED, INTERRUPTED
    error_details: Optional[str]

    class Config:
        from_attributes = True
