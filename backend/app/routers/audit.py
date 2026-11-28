"""Audit trail and execution history endpoints."""
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, desc
from app.database import AsyncSession
from app.database import get_db
from app.models.models import AuditLog, AgentExecution, User
from app.schemas.models import AuditLogResponse
from app.core.deps import get_current_user

router = APIRouter(tags=["Audit & Observability"])


@router.get("/audit", response_model=List[AuditLogResponse])
async def list_audit_trail(
    execution_id: Optional[str] = Query(None),
    permission_level: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(AuditLog)
        .where(AuditLog.user_id == current_user.id)
        .order_by(desc(AuditLog.timestamp))
    )
    if execution_id:
        stmt = stmt.where(AuditLog.execution_id == execution_id)
    if permission_level:
        stmt = stmt.where(AuditLog.permission_level == permission_level)

    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)

    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/executions")
async def list_executions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(AgentExecution)
        .where(AgentExecution.user_id == current_user.id)
        .order_by(desc(AgentExecution.started_at))
    )
    result = await db.execute(stmt)
    records = result.scalars().all()
    return records
