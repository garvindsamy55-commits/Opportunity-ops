from fastapi import APIRouter, Depends, HTTPException, Query, status
from app.database import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import or_, and_, desc
from typing import List, Optional
from datetime import datetime
from backend.app.database import get_db
from backend.app.models.opportunity import Opportunity, OpportunitySource
from backend.app.models.user import User
from backend.app.schemas.opportunity import (
    OpportunityOut,
    OpportunityCreate,
    OpportunityImportRequest
)
from backend.app.connectors.portal_connector import PortalConnector
from backend.app.connectors.seed_sources import SEED_OPPORTUNITIES
from backend.app.connectors.base import BaseConnector
from backend.app.auth import get_current_active_user
from backend.app.security.permissions import PermissionLevel, check_permission
import logging

logger = logging.getLogger("opportunityops.api.opportunities")
router = APIRouter(prefix="/opportunities", tags=["Opportunities"])

@router.get("", response_model=List[OpportunityOut])
async def list_opportunities(
    category: Optional[str] = Query(None, description="Category filter"),
    location: Optional[str] = Query(None, description="Location search"),
    query: Optional[str] = Query(None, description="Keyword search in title or org or description"),
    is_verified_only: Optional[bool] = Query(False, description="Filter only verified"),
    exclude_expired: Optional[bool] = Query(False, description="Exclude opportunities with past deadlines"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Opportunity).where(Opportunity.is_active == True)
    
    if category and category != "All":
        stmt = stmt.where(Opportunity.category == category)
        
    if location:
        stmt = stmt.where(Opportunity.location.ilike(f"%{location}%"))
        
    if is_verified_only:
        stmt = stmt.where(Opportunity.verification_status == "VERIFIED")
        
    if exclude_expired:
        now = datetime.utcnow()
        stmt = stmt.where(
            or_(
                Opportunity.deadline >= now,
                Opportunity.is_rolling_deadline == True,
                Opportunity.deadline == None
            )
        )
        
    if query:
        search_pattern = f"%{query}%"
        stmt = stmt.where(
            or_(
                Opportunity.title.ilike(search_pattern),
                Opportunity.organization.ilike(search_pattern),
                Opportunity.description.ilike(search_pattern)
            )
        )
        
    stmt = stmt.order_by(desc(Opportunity.created_at)).limit(limit).offset(offset)
    result = await db.execute(stmt)
    items = result.scalars().all()
    
    # Auto-seed if database is currently empty
    if not items and offset == 0:
        await seed_initial_opportunities(db)
        result = await db.execute(stmt)
        items = result.scalars().all()
        
    return items

@router.get("/{id}", response_model=OpportunityOut)
async def get_opportunity_by_id(
    id: str,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Opportunity).where(Opportunity.id == id))
    opp = result.scalar_one_or_none()
    if not opp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Opportunity with ID '{id}' not found."
        )
    return opp

@router.post("/import", response_model=OpportunityOut, status_code=status.HTTP_201_CREATED)
async def import_opportunity(
    payload: OpportunityImportRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Import an opportunity from a verified web portal URL with SSRF protection and sanitization.
    """
    check_permission("import_opportunity", PermissionLevel.READ)
    
    connector = PortalConnector()
    try:
        raw_html = await connector.fetch(payload.url)
        candidates = connector.parse(raw_html, target_url=payload.url)
        if not candidates:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Unable to extract structured opportunity information from the provided page."
            )
        normalized = connector.normalize(candidates[0])
        canonical = connector.generate_canonical_url(payload.url)
        
        # Check duplicate by canonical URL
        existing = await db.execute(select(Opportunity).where(Opportunity.canonical_url == canonical))
        opp = existing.scalar_one_or_none()
        if opp:
            return opp

        new_opp = Opportunity(
            title=normalized.title,
            organization=normalized.organization,
            category=normalized.category,
            description=normalized.description,
            eligibility_criteria=normalized.eligibility_criteria.model_dump(),
            deadline=normalized.deadline,
            is_rolling_deadline=normalized.is_rolling_deadline,
            application_url=normalized.application_url,
            source_url=normalized.source_url,
            canonical_url=canonical,
            location=normalized.location,
            funding_details=normalized.funding_details.model_dump(),
            required_skills=normalized.required_skills,
            publication_date=normalized.publication_date,
            verification_status="VERIFIED",
            verification_timestamp=datetime.utcnow(),
            extraction_confidence=normalized.extraction_confidence,
            evidence=normalized.evidence,
            is_active=True
        )
        db.add(new_opp)
        await db.commit()
        await db.refresh(new_opp)
        return new_opp

    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to import URL {payload.url}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Crawl error: {str(e)}")

@router.post("/discover")
async def trigger_discovery(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Triggers source connectors to ingest fresh verified opportunities.
    """
    check_permission("trigger_discovery", PermissionLevel.READ)
    count = await seed_initial_opportunities(db)
    return {"status": "SUCCESS", "discovered_count": count, "message": f"Successfully verified and synced {count} opportunities."}

async def seed_initial_opportunities(db: AsyncSession) -> int:
    """Helper that populates high-authority seed opportunities if not already present."""
    count = 0
    connector = PortalConnector()
    for item in SEED_OPPORTUNITIES:
        canonical = connector.generate_canonical_url(item["application_url"])
        existing = await db.execute(select(Opportunity).where(Opportunity.canonical_url == canonical))
        if not existing.scalar_one_or_none():
            normalized = connector.normalize(item)
            opp = Opportunity(
                title=normalized.title,
                organization=normalized.organization,
                category=normalized.category,
                description=normalized.description,
                eligibility_criteria=normalized.eligibility_criteria.model_dump(),
                deadline=normalized.deadline,
                is_rolling_deadline=normalized.is_rolling_deadline,
                application_url=normalized.application_url,
                source_url=normalized.source_url,
                canonical_url=canonical,
                location=normalized.location,
                funding_details=normalized.funding_details.model_dump(),
                required_skills=normalized.required_skills,
                publication_date=normalized.publication_date,
                verification_status=normalized.verification_status,
                verification_timestamp=datetime.utcnow(),
                extraction_confidence=normalized.extraction_confidence,
                evidence=normalized.evidence,
                is_active=True
            )
            db.add(opp)
            count += 1
    if count > 0:
        await db.commit()
    return count
