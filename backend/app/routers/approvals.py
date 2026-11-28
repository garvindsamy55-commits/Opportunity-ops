"""Approval Center endpoints: manage explicit human-in-the-loop decisions."""
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, desc
from app.database import AsyncSession
from app.database import get_db
from app.models.models import User, ApprovalRequest, Application, Opportunity, AuditLog
from app.schemas.models import ApprovalResponse, ApprovalActionRequest
from app.core.deps import get_current_user

router = APIRouter(prefix="/approvals", tags=["Approval Center"])


@router.get("", response_model=List[ApprovalResponse])
async def list_approvals(
    status_filter: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(ApprovalRequest)
        .where(ApprovalRequest.user_id == current_user.id)
        .order_by(desc(ApprovalRequest.requested_at))
    )
    if status_filter and status_filter.lower() != "all":
        stmt = stmt.where(ApprovalRequest.status.ilike(f"%{status_filter}%"))

    result = await db.execute(stmt)
    approvals = result.scalars().all()

    items = []
    for a in approvals:
        opp_title = "Academic Opportunity"
        app_stmt = select(Application).where(Application.id == a.application_id)
        app_res = await db.execute(app_stmt)
        app = app_res.scalar_one_or_none()
        if app:
            opp_stmt = select(Opportunity).where(Opportunity.id == app.opportunity_id)
            opp_res = await db.execute(opp_stmt)
            opp = opp_res.scalar_one_or_none()
            if opp:
                opp_title = opp.title

        items.append(
            ApprovalResponse(
                id=a.id,
                user_id=a.user_id,
                application_id=a.application_id,
                opportunity_title=opp_title,
                action_name=a.action_name,
                target_domain=a.target_domain,
                form_fields=a.form_fields,
                uploaded_documents=a.uploaded_documents,
                potential_risks=a.potential_risks,
                status=a.status,
                requested_at=a.requested_at,
                responded_at=a.responded_at,
                expires_at=a.expires_at,
                approval_token=a.approval_token,
                rejection_reason=a.rejection_reason
            )
        )
    return items


@router.post("/{approval_id}/respond", response_model=ApprovalResponse)
async def respond_to_approval(
    approval_id: str,
    action: ApprovalActionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(ApprovalRequest).where(
        ApprovalRequest.id == approval_id,
        ApprovalRequest.user_id == current_user.id
    )
    result = await db.execute(stmt)
    approval = result.scalar_one_or_none()
    if not approval:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval request not found")

    if approval.status != "Pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Request is already {approval.status}")

    now = datetime.now(timezone.utc)
    exp = approval.expires_at
    if exp and exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp and exp < now:
        approval.status = "Expired"
        await db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Approval request has expired")

    app_stmt = select(Application).where(Application.id == approval.application_id)
    app_res = await db.execute(app_stmt)
    app = app_res.scalar_one_or_none()

    if action.decision.lower() == "approve":
        approval.status = "Approved"
        approval.responded_at = now
        if app:
            app.status = "Ready to Submit"
            hist = list(app.status_history or [])
            hist.append({
                "status": "Ready to Submit",
                "timestamp": now.isoformat(),
                "note": f"Action '{approval.action_name}' approved by user."
            })
            app.status_history = hist
    else:
        approval.status = "Rejected"
        approval.rejection_reason = action.reason or "Rejected by user"
        approval.responded_at = now
        if app:
            app.status = "Preparing"
            hist = list(app.status_history or [])
            hist.append({
                "status": "Preparing",
                "timestamp": now.isoformat(),
                "note": f"Approval rejected by user: {approval.rejection_reason}"
            })
            app.status_history = hist

    audit = AuditLog(
        user_id=current_user.id,
        agent_node="APPROVAL",
        tool_name="ApprovalCenter",
        action=f"User {action.decision.upper()}",
        input_summary=f"Decision on {approval.action_name} for domain {approval.target_domain}",
        output_summary=f"Approval status transitioned to {approval.status}",
        permission_level="EXECUTE" if approval.status == "Approved" else "READ",
        approval_ref=approval.approval_token,
        result="Success" if approval.status == "Approved" else "Denied"
    )
    db.add(audit)
    await db.commit()
    await db.refresh(approval)

    opp_title = "Academic Opportunity"
    if app:
        opp_stmt = select(Opportunity).where(Opportunity.id == app.opportunity_id)
        opp_res = await db.execute(opp_stmt)
        opp = opp_res.scalar_one_or_none()
        if opp:
            opp_title = opp.title

    return ApprovalResponse(
        id=approval.id,
        user_id=approval.user_id,
        application_id=approval.application_id,
        opportunity_title=opp_title,
        action_name=approval.action_name,
        target_domain=approval.target_domain,
        form_fields=approval.form_fields,
        uploaded_documents=approval.uploaded_documents,
        potential_risks=approval.potential_risks,
        status=approval.status,
        requested_at=approval.requested_at,
        responded_at=approval.responded_at,
        expires_at=approval.expires_at,
        approval_token=approval.approval_token,
        rejection_reason=approval.rejection_reason
    )
