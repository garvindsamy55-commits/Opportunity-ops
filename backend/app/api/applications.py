from fastapi import APIRouter, Depends, HTTPException, Query, status
from app.database import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy import desc
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel
from backend.app.database import get_db
from backend.app.models.user import User, StudentProfile
from backend.app.models.opportunity import Opportunity
from backend.app.models.application import Application, ApplicationDocument, FormDraft
from backend.app.schemas.application import (
    ApplicationOut,
    ApplicationPrepareRequest,
    ApplicationDocumentOut,
    ApplicationDocumentCreate
)
from backend.app.agent.nodes.prepare_app import generate_safe_application_document
from backend.app.auth import get_current_active_user
from backend.app.security.permissions import PermissionLevel, check_permission
import logging

logger = logging.getLogger("opportunityops.api.applications")
router = APIRouter(prefix="/applications", tags=["Application Workspace & Tracker"])

class UpdateStatusRequest(BaseModel):
    status: str
    notes: Optional[str] = None

class UpdateDocumentRequest(BaseModel):
    content: str
    title: Optional[str] = None

@router.get("", response_model=List[ApplicationOut])
async def list_applications(
    status_filter: Optional[str] = Query(None, description="Filter by status"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(Application)
        .options(
            selectinload(Application.opportunity),
            selectinload(Application.documents),
            selectinload(Application.form_drafts)
        )
        .where(Application.user_id == current_user.id)
    )
    if status_filter:
        stmt = stmt.where(Application.status == status_filter)
        
    stmt = stmt.order_by(desc(Application.updated_at))
    res = await db.execute(stmt)
    return res.scalars().all()

@router.post("/prepare", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
async def prepare_application(
    payload: ApplicationPrepareRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Prepares tailored application materials (cover letter, motivation statement, etc.)
    under PREPARE permission. Zero fabrication of achievements.
    """
    check_permission("prepare_application", PermissionLevel.PREPARE)

    # Fetch profile
    prof_res = await db.execute(select(StudentProfile).where(StudentProfile.user_id == current_user.id))
    profile = prof_res.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=400, detail="Student profile required to prepare application.")

    # Fetch opportunity
    opp_res = await db.execute(select(Opportunity).where(Opportunity.id == payload.opportunity_id))
    opportunity = opp_res.scalar_one_or_none()
    if not opportunity:
        raise HTTPException(status_code=404, detail="Opportunity not found.")

    # Check existing application or create new
    app_res = await db.execute(
        select(Application)
        .options(selectinload(Application.documents), selectinload(Application.form_drafts))
        .where(
            Application.user_id == current_user.id,
            Application.opportunity_id == opportunity.id
        )
    )
    application = app_res.scalar_one_or_none()
    
    if not application:
        application = Application(
            user_id=current_user.id,
            opportunity_id=opportunity.id,
            status="PREPARING",
            deadline=opportunity.deadline,
            status_history=[{
                "status": "PREPARING",
                "timestamp": datetime.utcnow().isoformat(),
                "note": "Application materials generation initiated."
            }],
            notes="Prepared by OpportunityOps Agent."
        )
        db.add(application)
        await db.flush()
    else:
        application.status = "PREPARING"
        application.status_history.append({
            "status": "PREPARING",
            "timestamp": datetime.utcnow().isoformat(),
            "note": "Regenerating application materials."
        })

    # Generate requested documents
    for doc_type in payload.requested_document_types:
        title, content, flags = generate_safe_application_document(
            doc_type=doc_type,
            profile=profile,
            opportunity=opportunity,
            custom_instructions=payload.custom_instructions or ""
        )
        
        # Check if doc exists to increment version
        existing_doc = next((d for d in application.documents if d.doc_type == doc_type), None)
        if existing_doc:
            existing_doc.version += 1
            existing_doc.content = content
            existing_doc.title = title
            existing_doc.missing_info_flags = flags
            existing_doc.updated_at = datetime.utcnow()
        else:
            new_doc = ApplicationDocument(
                application_id=application.id,
                doc_type=doc_type,
                title=title,
                content=content,
                version=1,
                missing_info_flags=flags
            )
            db.add(new_doc)

    await db.commit()

    # Reload full application
    full_stmt = (
        select(Application)
        .options(
            selectinload(Application.opportunity),
            selectinload(Application.documents),
            selectinload(Application.form_drafts)
        )
        .where(Application.id == application.id)
    )
    reloaded = await db.execute(full_stmt)
    return reloaded.scalar_one()

@router.get("/{id}", response_model=ApplicationOut)
async def get_application_details(
    id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(Application)
        .options(
            selectinload(Application.opportunity),
            selectinload(Application.documents),
            selectinload(Application.form_drafts)
        )
        .where(Application.id == id, Application.user_id == current_user.id)
    )
    res = await db.execute(stmt)
    app = res.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found.")
    return app

@router.put("/{id}/documents/{doc_id}", response_model=ApplicationDocumentOut)
async def update_application_document(
    id: str,
    doc_id: str,
    payload: UpdateDocumentRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    # Verify application ownership
    app_res = await db.execute(select(Application).where(Application.id == id, Application.user_id == current_user.id))
    if not app_res.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Application not found or unauthorized.")

    doc_res = await db.execute(select(ApplicationDocument).where(ApplicationDocument.id == doc_id, ApplicationDocument.application_id == id))
    doc = doc_res.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    doc.content = payload.content
    if payload.title:
        doc.title = payload.title
    doc.version += 1
    doc.updated_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(doc)
    return doc

@router.patch("/{id}/status", response_model=ApplicationOut)
async def update_application_status(
    id: str,
    payload: UpdateStatusRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(Application)
        .options(
            selectinload(Application.opportunity),
            selectinload(Application.documents),
            selectinload(Application.form_drafts)
        )
        .where(Application.id == id, Application.user_id == current_user.id)
    )
    res = await db.execute(stmt)
    application = res.scalar_one_or_none()
    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    application.status = payload.status
    if payload.notes:
        application.notes = payload.notes
        
    history = list(application.status_history or [])
    history.append({
        "status": payload.status,
        "timestamp": datetime.utcnow().isoformat(),
        "note": payload.notes or f"Status shifted to {payload.status}"
    })
    application.status_history = history
    application.updated_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(application)
    return application
