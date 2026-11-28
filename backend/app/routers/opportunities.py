"""Opportunity discovery, filtering, and import endpoints."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, or_
from app.database import AsyncSession
from app.database import get_db
from app.models.models import Opportunity, User, AuditLog
from app.schemas.opportunity import OpportunityResponse, ManualImportRequest
from app.core.deps import get_current_user
from app.connectors.registry import ConnectorRegistry
from app.connectors.manual_import import ManualImportConnector

router = APIRouter(prefix="/opportunities", tags=["Opportunities"])
connector_registry = ConnectorRegistry()
manual_importer = ManualImportConnector()


@router.get("", response_model=List[OpportunityResponse])
async def list_opportunities(
    category: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    query: Optional[str] = Query(None),
    sort_by: str = Query("relevance", pattern="^(relevance|deadline|created_at)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Opportunity).where(Opportunity.is_duplicate == False)

    if category and category.lower() != "all":
        stmt = stmt.where(Opportunity.category.ilike(f"%{category}%"))

    if location and location.lower() != "all":
        stmt = stmt.where(Opportunity.location.ilike(f"%{location}%"))

    if query:
        search_filter = or_(
            Opportunity.title.ilike(f"%{query}%"),
            Opportunity.organization.ilike(f"%{query}%"),
            Opportunity.description.ilike(f"%{query}%")
        )
        stmt = stmt.where(search_filter)

    if sort_by == "deadline":
        stmt = stmt.order_by(Opportunity.deadline.asc().nullslast())
    else:
        stmt = stmt.order_by(Opportunity.created_at.desc())

    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)

    result = await db.execute(stmt)
    records = result.scalars().all()
    return records


@router.get("/{opportunity_id}", response_model=OpportunityResponse)
async def get_opportunity(opportunity_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(Opportunity).where(Opportunity.id == opportunity_id)
    result = await db.execute(stmt)
    opp = result.scalar_one_or_none()
    if not opp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found")
    return opp


@router.post("/discover", response_model=List[OpportunityResponse])
async def run_discovery_endpoint(
    categories: Optional[List[str]] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    new_opps = await connector_registry.run_discovery(db=db, user_id=current_user.id, categories=categories)
    return new_opps


@router.post("/import", response_model=OpportunityResponse)
async def import_opportunity_from_url(
    import_req: ManualImportRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    try:
        norm = await manual_importer.import_from_url(url=import_req.url, category_hint=import_req.category_hint)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Import failed: {str(e)}"
        )

    stmt = select(Opportunity).where(Opportunity.canonical_hash == norm.canonical_hash)
    res = await db.execute(stmt)
    existing = res.scalar_one_or_none()
    if existing:
        return existing

    opp = Opportunity(
        title=norm.title,
        organization=norm.organization,
        category=norm.category,
        description=norm.description,
        eligibility_criteria=norm.eligibility_criteria,
        required_skills=norm.required_skills,
        deadline=norm.deadline,
        publication_date=norm.publication_date,
        application_url=norm.application_url,
        source_url=norm.source_url,
        location=norm.location,
        funding_details=norm.funding_details,
        verification_status=norm.verification_status,
        extraction_confidence=norm.extraction_confidence,
        evidence_references=norm.evidence_references,
        canonical_hash=norm.canonical_hash,
        is_duplicate=False
    )
    db.add(opp)

    audit = AuditLog(
        user_id=current_user.id,
        agent_node="IMPORT",
        tool_name="ManualImporter",
        action="Import Opportunity",
        input_summary=f"Imported from {import_req.url}",
        output_summary=f"Extracted opportunity: {norm.title} ({norm.verification_status})",
        permission_level="PREPARE",
        result="Success"
    )
    db.add(audit)
    await db.commit()
    await db.refresh(opp)
    return opp
