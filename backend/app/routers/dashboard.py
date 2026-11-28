"""Dashboard summary statistics endpoint delivering strictly actual database metrics."""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy import select, func, desc
from app.database import AsyncSession
from app.database import get_db
from app.models.models import User, Opportunity, MatchResult, Application, ApprovalRequest, AuditLog, AgentExecution
from app.core.deps import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats")
async def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    now = datetime.now(timezone.utc)

    total_opps = await db.scalar(
        select(func.count(Opportunity.id)).where(Opportunity.is_duplicate == False)
    ) or 0

    verified_opps = await db.scalar(
        select(func.count(Opportunity.id))
        .where(Opportunity.is_duplicate == False)
        .where(Opportunity.verification_status == "Verified")
    ) or 0

    eligible_matches = await db.scalar(
        select(func.count(MatchResult.id))
        .where(MatchResult.user_id == current_user.id)
        .where(MatchResult.eligibility_status == "Eligible")
    ) or 0

    apps_in_progress = await db.scalar(
        select(func.count(Application.id))
        .where(Application.user_id == current_user.id)
        .where(Application.status.in_(["Preparing", "Awaiting Approval", "Ready to Submit"]))
    ) or 0

    pending_approvals = await db.scalar(
        select(func.count(ApprovalRequest.id))
        .where(ApprovalRequest.user_id == current_user.id)
        .where(ApprovalRequest.status == "Pending")
    ) or 0

    deadline_stmt = (
        select(Opportunity)
        .where(Opportunity.is_duplicate == False)
        .where(Opportunity.deadline >= now)
        .order_by(Opportunity.deadline.asc())
        .limit(5)
    )
    deadlines_res = await db.execute(deadline_stmt)
    upcoming_deadlines = []
    for o in deadlines_res.scalars().all():
        days_left = 0
        if o.deadline:
            dl = o.deadline.replace(tzinfo=timezone.utc) if o.deadline.tzinfo is None else o.deadline
            days_left = max(0, (dl - now).days)
        upcoming_deadlines.append({
            "id": o.id,
            "title": o.title,
            "organization": o.organization,
            "category": o.category,
            "deadline": o.deadline.isoformat() if o.deadline else None,
            "days_left": days_left,
            "location": o.location
        })

    audit_stmt = (
        select(AuditLog)
        .where(AuditLog.user_id == current_user.id)
        .order_by(desc(AuditLog.timestamp))
        .limit(6)
    )
    activities_res = await db.execute(audit_stmt)
    recent_activities = [
        {
            "id": a.id,
            "timestamp": a.timestamp.isoformat(),
            "agent_node": a.agent_node,
            "tool_name": a.tool_name,
            "action": a.action,
            "result": a.result,
            "summary": a.output_summary or a.input_summary
        }
        for a in activities_res.scalars().all()
    ]

    exec_stmt = (
        select(AgentExecution)
        .where(AgentExecution.user_id == current_user.id)
        .order_by(desc(AgentExecution.started_at))
        .limit(1)
    )
    latest_exec = (await db.execute(exec_stmt)).scalar_one_or_none()

    return {
        "total_discovered": total_opps,
        "verified_opportunities": verified_opps,
        "eligible_matches": eligible_matches,
        "applications_in_progress": apps_in_progress,
        "pending_approvals": pending_approvals,
        "upcoming_deadlines": upcoming_deadlines,
        "recent_activities": recent_activities,
        "agent_status": latest_exec.status if latest_exec else "Idle",
        "current_task": latest_exec.current_task if latest_exec else "Ready to discover opportunities"
    }
