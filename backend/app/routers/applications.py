"""Application workspace and tracker endpoints."""
from typing import List, Optional
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, desc
from app.database import AsyncSession
from app.database import get_db
from app.models.models import User, StudentProfile, Opportunity, Application, ApplicationDraft, ApprovalRequest, AuditLog
from app.schemas.models import ApplicationResponse, DraftResponse, DraftCreate, DraftUpdate, ApprovalResponse
from app.core.deps import get_current_user
from app.workspace.generator import DocumentDraftingEngine

router = APIRouter(prefix="/applications", tags=["Applications"])


@router.get("", response_model=List[ApplicationResponse])
async def list_applications(
    status_filter: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(Application)
        .where(Application.user_id == current_user.id)
        .order_by(desc(Application.updated_at))
    )
    if status_filter and status_filter.lower() != "all":
        stmt = stmt.where(Application.status.ilike(f"%{status_filter}%"))

    result = await db.execute(stmt)
    apps = result.scalars().all()

    response_list = []
    for app in apps:
        opp_stmt = select(Opportunity).where(Opportunity.id == app.opportunity_id)
        opp_res = await db.execute(opp_stmt)
        opp = opp_res.scalar_one_or_none()
        if opp:
            response_list.append(
                ApplicationResponse(
                    id=app.id,
                    user_id=app.user_id,
                    opportunity_id=opp.id,
                    opportunity_title=opp.title,
                    organization=opp.organization,
                    category=opp.category,
                    status=app.status,
                    notes=app.notes,
                    submission_deadline=app.submission_deadline,
                    application_url=app.application_url or opp.application_url,
                    submitted_at=app.submitted_at,
                    documents=app.documents or [],
                    status_history=app.status_history or [],
                    created_at=app.created_at,
                    updated_at=app.updated_at
                )
            )
    return response_list


@router.post("/prepare", response_model=ApplicationResponse)
async def prepare_application(
    opportunity_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    opp_stmt = select(Opportunity).where(Opportunity.id == opportunity_id)
    opp_res = await db.execute(opp_stmt)
    opp = opp_res.scalar_one_or_none()
    if not opp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found")

    prof_stmt = select(StudentProfile).where(StudentProfile.user_id == current_user.id)
    prof_res = await db.execute(prof_stmt)
    profile = prof_res.scalar_one_or_none()
    if not profile:
        profile = StudentProfile(user_id=current_user.id)
        db.add(profile)
        await db.flush()

    app_stmt = select(Application).where(
        Application.user_id == current_user.id,
        Application.opportunity_id == opp.id
    )
    existing_res = await db.execute(app_stmt)
    app = existing_res.scalar_one_or_none()

    now = datetime.now(timezone.utc)
    if not app:
        app = Application(
            user_id=current_user.id,
            opportunity_id=opp.id,
            status="Preparing",
            notes="Application initiated by autonomous agent workflow.",
            submission_deadline=opp.deadline,
            application_url=opp.application_url,
            status_history=[
                {"status": "Discovered", "timestamp": now.isoformat(), "note": "Opportunity discovered"},
                {"status": "Preparing", "timestamp": now.isoformat(), "note": "Generating personalized draft materials"}
            ]
        )
        db.add(app)
        await db.flush()
    else:
        app.status = "Preparing"
        history = list(app.status_history or [])
        history.append({"status": "Preparing", "timestamp": now.isoformat(), "note": "Regenerated draft materials"})
        app.status_history = history

    cover_letter = DocumentDraftingEngine.generate_cover_letter(current_user, profile, opp)
    motivation = DocumentDraftingEngine.generate_motivation_statement(current_user, profile, opp)
    research = DocumentDraftingEngine.generate_research_interests(current_user, profile, opp)
    qa_answers = DocumentDraftingEngine.generate_application_answers(current_user, profile, opp)
    critique = DocumentDraftingEngine.generate_resume_critique(current_user, profile, opp)

    drafts_data = [
        ("cover_letter", f"Cover Letter - {opp.organization}", cover_letter),
        ("motivation_statement", f"Statement of Motivation - {opp.title}", motivation),
        ("research_interests", f"Research Interest Summary", research),
        ("application_answers", f"Short Answer Drafts", qa_answers),
        ("resume_critique", f"Resume Tailoring & Improvement Guide", critique),
    ]

    for doc_type, title, content in drafts_data:
        d_stmt = select(ApplicationDraft).where(
            ApplicationDraft.application_id == app.id,
            ApplicationDraft.document_type == doc_type
        )
        d_res = await db.execute(d_stmt)
        draft = d_res.scalar_one_or_none()
        if not draft:
            draft = ApplicationDraft(
                application_id=app.id,
                user_id=current_user.id,
                document_type=doc_type,
                title=title,
                content=content,
                version=1,
                review_status="Draft"
            )
            db.add(draft)
        else:
            draft.content = content
            draft.version += 1
            draft.review_status = "Draft"

    audit = AuditLog(
        user_id=current_user.id,
        agent_node="APPLICATION_PREPARATION",
        tool_name="DocumentDraftingEngine",
        action="Prepare Application Drafts",
        input_summary=f"Preparing drafts for {opp.title}",
        output_summary=f"Generated 5 personalized documents for {opp.organization}",
        permission_level="PREPARE",
        result="Success"
    )
    db.add(audit)
    await db.commit()
    await db.refresh(app)

    return ApplicationResponse(
        id=app.id,
        user_id=app.user_id,
        opportunity_id=opp.id,
        opportunity_title=opp.title,
        organization=opp.organization,
        category=opp.category,
        status=app.status,
        notes=app.notes,
        submission_deadline=app.submission_deadline,
        application_url=app.application_url,
        submitted_at=app.submitted_at,
        documents=app.documents or [],
        status_history=app.status_history or [],
        created_at=app.created_at,
        updated_at=app.updated_at
    )


@router.get("/{application_id}/drafts", response_model=List[DraftResponse])
async def get_application_drafts(
    application_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(ApplicationDraft)
        .where(ApplicationDraft.application_id == application_id)
        .where(ApplicationDraft.user_id == current_user.id)
        .order_by(ApplicationDraft.created_at.asc())
    )
    result = await db.execute(stmt)
    return result.scalars().all()


@router.put("/drafts/{draft_id}", response_model=DraftResponse)
async def update_application_draft(
    draft_id: str,
    draft_update: DraftUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(ApplicationDraft).where(
        ApplicationDraft.id == draft_id,
        ApplicationDraft.user_id == current_user.id
    )
    result = await db.execute(stmt)
    draft = result.scalar_one_or_none()
    if not draft:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Draft not found")

    draft.content = draft_update.content
    if draft_update.title:
        draft.title = draft_update.title
    if draft_update.review_status:
        draft.review_status = draft_update.review_status
    draft.version += 1
    draft.user_edited = True

    await db.commit()
    await db.refresh(draft)
    return draft


@router.post("/{application_id}/request-approval", response_model=ApprovalResponse)
async def request_submission_approval(
    application_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Application).where(
        Application.id == application_id,
        Application.user_id == current_user.id
    )
    res = await db.execute(stmt)
    app = res.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")

    opp_stmt = select(Opportunity).where(Opportunity.id == app.opportunity_id)
    opp_res = await db.execute(opp_stmt)
    opp = opp_res.scalar_one_or_none()
    if not opp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found")

    from urllib.parse import urlparse
    domain = urlparse(opp.application_url).hostname or "portal.internal"

    now = datetime.now(timezone.utc)
    app.status = "Awaiting Approval"
    history = list(app.status_history or [])
    history.append({
        "status": "Awaiting Approval",
        "timestamp": now.isoformat(),
        "note": "Prepared drafts reviewed. Awaiting explicit user authorization before external browser action."
    })
    app.status_history = history

    import uuid
    approval_token = f"appr_{uuid.uuid4().hex[:16]}"
    approval = ApprovalRequest(
        user_id=current_user.id,
        application_id=app.id,
        action_name="Browser Form Pre-Fill & Review",
        target_domain=domain,
        form_fields={
            "full_name": current_user.full_name,
            "email": current_user.email,
            "education_level": "Undergraduate",
            "field_of_study": "Computer Science & AI",
            "statement_summary": "Auto-filled from approved motivation statement draft"
        },
        uploaded_documents=["Personalized_Cover_Letter.pdf", "Motivation_Statement.pdf"],
        potential_risks=[
            f"External website submission to {domain}",
            "Personal academic details will be entered into application portal inputs",
            "Submission is irrevocable once final submit button is confirmed"
        ],
        status="Pending",
        approval_token=approval_token,
        requested_at=now,
        expires_at=now + timedelta(hours=24)
    )
    db.add(approval)
    await db.commit()
    await db.refresh(approval)

    return ApprovalResponse(
        id=approval.id,
        user_id=approval.user_id,
        application_id=approval.application_id,
        opportunity_title=opp.title,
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
