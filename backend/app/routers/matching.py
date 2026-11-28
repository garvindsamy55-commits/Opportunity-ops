"""Matching endpoints: trigger matching calculations and list explainable results."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, desc
from app.database import AsyncSession
from app.database import get_db
from app.models.models import User, MatchResult, Opportunity
from app.schemas.models import MatchResultResponse
from app.core.deps import get_current_user
from app.matching.engine import ExplainableMatchingEngine

router = APIRouter(prefix="/matching", tags=["Matching Engine"])


@router.post("/run", response_model=List[MatchResultResponse])
async def trigger_matching(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    await ExplainableMatchingEngine.run_matching_for_user(current_user.id, db)
    
    stmt = (
        select(MatchResult)
        .where(MatchResult.user_id == current_user.id)
        .order_by(desc(MatchResult.overall_score))
    )
    result = await db.execute(stmt)
    records = result.scalars().all()

    response_items = []
    for r in records:
        opp_stmt = select(Opportunity).where(Opportunity.id == r.opportunity_id)
        opp_res = await db.execute(opp_stmt)
        opp = opp_res.scalar_one_or_none()
        if opp:
            response_items.append(
                MatchResultResponse(
                    id=r.id,
                    opportunity_id=opp.id,
                    opportunity_title=opp.title,
                    organization=opp.organization,
                    category=opp.category,
                    deadline=opp.deadline,
                    application_url=opp.application_url,
                    overall_score=r.overall_score,
                    eligibility_status=r.eligibility_status,
                    eligibility_checks=r.eligibility_checks,
                    matched_skills=r.matched_skills,
                    missing_requirements=r.missing_requirements,
                    recommendation_reasons=r.recommendation_reasons,
                    confidence_score=r.confidence_score,
                    data_freshness_score=r.data_freshness_score,
                    calculated_at=r.calculated_at
                )
            )
    return response_items


@router.get("/results", response_model=List[MatchResultResponse])
async def get_matching_results(
    eligibility: Optional[str] = Query(None),
    min_score: float = Query(0.0, ge=0.0, le=100.0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(MatchResult)
        .where(MatchResult.user_id == current_user.id)
        .where(MatchResult.overall_score >= min_score)
        .order_by(desc(MatchResult.overall_score))
    )
    if eligibility and eligibility.lower() != "all":
        stmt = stmt.where(MatchResult.eligibility_status.ilike(f"%{eligibility}%"))

    result = await db.execute(stmt)
    records = result.scalars().all()

    response_items = []
    for r in records:
        opp_stmt = select(Opportunity).where(Opportunity.id == r.opportunity_id)
        opp_res = await db.execute(opp_stmt)
        opp = opp_res.scalar_one_or_none()
        if opp:
            response_items.append(
                MatchResultResponse(
                    id=r.id,
                    opportunity_id=opp.id,
                    opportunity_title=opp.title,
                    organization=opp.organization,
                    category=opp.category,
                    deadline=opp.deadline,
                    application_url=opp.application_url,
                    overall_score=r.overall_score,
                    eligibility_status=r.eligibility_status,
                    eligibility_checks=r.eligibility_checks,
                    matched_skills=r.matched_skills,
                    missing_requirements=r.missing_requirements,
                    recommendation_reasons=r.recommendation_reasons,
                    confidence_score=r.confidence_score,
                    data_freshness_score=r.data_freshness_score,
                    calculated_at=r.calculated_at
                )
            )
    return response_items
