import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Text, JSON, Integer, Float
from sqlalchemy.orm import relationship
from backend.app.database import Base
import uuid

def generate_uuid():
    return str(uuid.uuid4())

class AgentExecution(Base):
    __tablename__ = "agent_executions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # IDLE, RUNNING, PAUSED, STOPPED, FAILED, COMPLETED, WAITING_APPROVAL
    status = Column(String(50), default="IDLE", index=True)
    current_stage = Column(String(100), default="TRIGGER")
    current_task = Column(String(255), default="Initializing agent loop")
    
    started_at = Column(DateTime, default=datetime.datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    execution_duration_seconds = Column(Float, default=0.0)
    
    retry_count = Column(Integer, default=0)
    error_details = Column(Text, nullable=True)
    token_usage = Column(JSON, default=dict) # {"prompt_tokens": 1200, "completion_tokens": 450, "total_cost": 0.008}
    
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    user = relationship("User", back_populates="executions")
    events = relationship("AgentEvent", back_populates="execution", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="execution", cascade="all, delete-orphan")

class AgentEvent(Base):
    __tablename__ = "agent_events"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    execution_id = Column(String(36), ForeignKey("agent_executions.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type = Column(String(50), nullable=False) # STAGE_TRANSITION, TOOL_CALL, ERROR, APPROVAL_REQUEST, INFO, AUDIT
    stage = Column(String(100), nullable=False)
    message = Column(Text, nullable=False)
    payload = Column(JSON, default=dict)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True)

    execution = relationship("AgentExecution", back_populates="events")

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    execution_id = Column(String(36), ForeignKey("agent_executions.id", ondelete="SET NULL"), nullable=True, index=True)
    
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True)
    agent_node = Column(String(100), nullable=False)
    tool_name = Column(String(100), nullable=True)
    action = Column(String(255), nullable=False)
    input_summary = Column(Text, nullable=True)
    output_summary = Column(Text, nullable=True)
    
    # Permission level: READ, PREPARE, EXECUTE
    permission_level = Column(String(50), nullable=False)
    approval_reference = Column(String(36), nullable=True)
    execution_result = Column(String(50), nullable=False) # SUCCESS, FAILED, BLOCKED, INTERRUPTED
    error_details = Column(Text, nullable=True)

    user = relationship("User", back_populates="audit_logs")
    execution = relationship("AgentExecution", back_populates="audit_logs")
