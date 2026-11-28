from fastapi import APIRouter, Depends, Query
from app.database import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy import desc
from typing import List, Optional
from backend.app.database import get_db
from backend.app.models.user import User
from backend.app.models.agent import AuditLog, AgentExecution
from backend.app.schemas.audit import AuditLogOut
from backend.app.schemas.agent import AgentExecutionOut
from backend.app.auth import get_current_active_user

router = APIRouter(prefix="/monitoring", tags=["Audit & Observability"])

@router.get("/audit", response_model=List[AuditLogOut])
async def get_audit_trail(
    limit: int = Query(50, ge=1, le=200),
    permission_level: Optional[str] = Query(None, description="READ, PREPARE, EXECUTE"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(AuditLog).where(AuditLog.user_id == current_user.id)
    if permission_level:
        stmt = stmt.where(AuditLog.permission_level == permission_level)
    stmt = stmt.order_by(desc(AuditLog.timestamp)).limit(limit)
    res = await db.execute(stmt)
    return res.scalars().all()

@router.get("/executions", response_model=List[AgentExecutionOut])
async def get_executions_history(
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(AgentExecution)
        .options(selectinload(AgentExecution.events))
        .where(AgentExecution.user_id == current_user.id)
        .order_by(desc(AgentExecution.started_at))
        .limit(limit)
    )
    res = await db.execute(stmt)
    return res.scalars().all()
