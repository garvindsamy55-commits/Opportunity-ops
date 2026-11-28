from fastapi import APIRouter, Depends, HTTPException, Query, status
from app.database import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import desc
from typing import List, Optional
from datetime import datetime
from backend.app.database import get_db
from backend.app.models.user import User
from backend.app.models.approval import ApprovalRequest
from backend.app.models.agent import AuditLog
from backend.app.schemas.approval import ApprovalRequestOut, ApprovalActionRequest
from backend.app.agent.orchestrator import orchestrator
from backend.app.auth import get_current_active_user
from backend.app.security.permissions import PermissionLevel, check_permission
from backend.app.security.kill_switch import assert_kill_switch_safe
import logging

logger = logging.getLogger("opportunityops.api.approvals")
router = APIRouter(prefix="/approvals", tags=["Human Approval Center"])

@router.get("", response_model=List[ApprovalRequestOut])
async def list_approval_requests(
    status_filter: Optional[str] = Query(None, description="PENDING, APPROVED, REJECTED"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(ApprovalRequest).where(ApprovalRequest.user_id == current_user.id)
    if status_filter:
        stmt = stmt.where(ApprovalRequest.status == status_filter)
    stmt = stmt.order_by(desc(ApprovalRequest.created_at))
    res = await db.execute(stmt)
    return res.scalars().all()

@router.post("/{id}/approve", response_model=ApprovalRequestOut)
async def approve_request(
    id: str,
    payload: ApprovalActionRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    assert_kill_switch_safe()
    
    res = await db.execute(
        select(ApprovalRequest).where(
            ApprovalRequest.id == id,
            ApprovalRequest.user_id == current_user.id
        )
    )
    req = res.scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Approval request not found.")
        
    if req.status != "PENDING":
        raise HTTPException(status_code=400, detail=f"Request is already {req.status} and cannot be modified.")

    # Time-bound verification
    if req.expires_at < datetime.utcnow():
        req.status = "EXPIRED"
        await db.commit()
        raise HTTPException(status_code=400, detail="Approval request has expired.")

    req.status = "APPROVED"
    req.resolved_at = datetime.utcnow()
    req.resolution_notes = payload.notes or "Operator approved execution."
    
    # Audit trail for human approval
    audit = AuditLog(
        user_id=current_user.id,
        execution_id=req.execution_id,
        agent_node="HUMAN_APPROVAL",
        tool_name="ApprovalCenter",
        action="approve_request",
        input_summary=f"Approved ID: {req.id} for {req.requested_action}",
        output_summary="Human authorization granted for single execution.",
        permission_level="EXECUTE",
        approval_reference=req.id,
        execution_result="SUCCESS"
    )
    db.add(audit)
    await db.commit()
    await db.refresh(req)

    # Resume the agent workflow
    await orchestrator.resume_after_approval(req.execution_id, is_approved=True, notes=req.resolution_notes)

    return req

@router.post("/{id}/reject", response_model=ApprovalRequestOut)
async def reject_request(
    id: str,
    payload: ApprovalActionRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(ApprovalRequest).where(
            ApprovalRequest.id == id,
            ApprovalRequest.user_id == current_user.id
        )
    )
    req = res.scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Approval request not found.")

    if req.status != "PENDING":
        raise HTTPException(status_code=400, detail=f"Request is already {req.status}.")

    req.status = "REJECTED"
    req.resolved_at = datetime.utcnow()
    req.resolution_notes = payload.notes or "Rejected by user."

    audit = AuditLog(
        user_id=current_user.id,
        execution_id=req.execution_id,
        agent_node="HUMAN_APPROVAL",
        tool_name="ApprovalCenter",
        action="reject_request",
        input_summary=f"Rejected ID: {req.id}",
        output_summary=f"User rejected action: {req.resolution_notes}",
        permission_level="PREPARE",
        approval_reference=req.id,
        execution_result="BLOCKED"
    )
    db.add(audit)
    await db.commit()
    await db.refresh(req)

    # Notify agent orchestrator of rejection
    await orchestrator.resume_after_approval(req.execution_id, is_approved=False, notes=req.resolution_notes)

    return req
