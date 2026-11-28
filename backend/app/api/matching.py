from fastapi import APIRouter, Depends, HTTPException, Query, status
from app.database import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy import desc
from typing import List, Optional
from datetime import datetime
from backend.app.database import get_db
from backend.app.models.user import User, StudentProfile
from backend.app.models.opportunity import Opportunity
from backend.app.models.matching import MatchEvaluation
from backend.app.schemas.matching import MatchEvaluationOut, MatchRunRequest
from backend.app.agent.nodes.eligibility import evaluate_opportunity_eligibility, calculate_semantic_match_and_ranking
from backend.app.auth import get_current_active_user
import logging

logger = logging.getLogger("opportunityops.api.matching")
router = APIRouter(prefix="/matching", tags=["Matching Engine"])

@router.post("/run", response_model=List[MatchEvaluationOut])
async def run_matching_engine(
    payload: MatchRunRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Executes explainable matching evaluation for the current user's profile against opportunities.
    """
    profile_result = await db.execute(select(StudentProfile).where(StudentProfile.user_id == current_user.id))
    profile = profile_result.scalar_one_or_none()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Student profile must be created before running matching engine."
        )

    # Fetch opportunities
    stmt = select(Opportunity).where(Opportunity.is_active == True)
    if payload.opportunity_ids:
        stmt = stmt.where(Opportunity.id.in_(payload.opportunity_ids))
        
    opps_result = await db.execute(stmt)
    opportunities = opps_result.scalars().all()
    
    if not opportunities:
        from backend.app.api.opportunities import seed_initial_opportunities
        await seed_initial_opportunities(db)
        opps_result = await db.execute(stmt)
        opportunities = opps_result.scalars().all()

    evaluations: List[MatchEvaluation] = []
    
    for opp in opportunities:
        # Check if existing evaluation exists unless force_recalculate
        if not payload.force_recalculate:
            existing = await db.execute(
                select(MatchEvaluation).where(
                    MatchEvaluation.user_id == current_user.id,
                    MatchEvaluation.opportunity_id == opp.id
                )
            )
            existing_eval = existing.scalar_one_or_none()
            if existing_eval:
                evaluations.append(existing_eval)
                continue

        # 1. Deterministic mandatory evaluation
        elig_status, checks, missing_reqs, crit_failures = evaluate_opportunity_eligibility(profile, opp)
        
        # 2. Semantic matching and ranking
        overall_score, semantic_score, matched_skills, missing_skills, reasons = calculate_semantic_match_and_ranking(
            profile, opp, elig_status, checks
        )

        checks_data = [check.model_dump() for check in checks]
        all_missing = list(set(missing_reqs + missing_skills))

        # Upsert
        eval_record = await db.execute(
            select(MatchEvaluation).where(
                MatchEvaluation.user_id == current_user.id,
                MatchEvaluation.opportunity_id == opp.id
            )
        )
        existing = eval_record.scalar_one_or_none()
        
        if existing:
            existing.eligibility_status = elig_status
            existing.overall_match_score = overall_score
            existing.semantic_relevance_score = semantic_score
            existing.eligibility_checks = checks_data
            existing.matched_skills = matched_skills
            existing.missing_requirements = all_missing
            existing.reasons_for_recommendation = reasons
            existing.data_freshness = datetime.utcnow()
            existing.evaluated_at = datetime.utcnow()
            evaluations.append(existing)
        else:
            new_eval = MatchEvaluation(
                user_id=current_user.id,
                opportunity_id=opp.id,
                eligibility_status=elig_status,
                overall_match_score=overall_score,
                semantic_relevance_score=semantic_score,
                eligibility_checks=checks_data,
                matched_skills=matched_skills,
                missing_requirements=all_missing,
                reasons_for_recommendation=reasons,
                confidence_score=opp.extraction_confidence,
                data_freshness=datetime.utcnow(),
                evaluated_at=datetime.utcnow()
            )
            db.add(new_eval)
            evaluations.append(new_eval)

    await db.commit()
    
    # Reload with opportunity relations
    result_stmt = (
        select(MatchEvaluation)
        .options(selectinload(MatchEvaluation.opportunity))
        .where(MatchEvaluation.user_id == current_user.id)
        .order_by(desc(MatchEvaluation.overall_match_score))
    )
    final_results = await db.execute(result_stmt)
    return final_results.scalars().all()

@router.get("/results", response_model=List[MatchEvaluationOut])
async def get_matching_results(
    eligibility_status: Optional[str] = Query(None, description="Filter by status: ELIGIBLE, INELIGIBLE, UNCERTAIN, NEEDS_MANUAL_VERIFICATION"),
    min_score: Optional[float] = Query(None, description="Minimum overall score"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(MatchEvaluation)
        .options(selectinload(MatchEvaluation.opportunity))
        .where(MatchEvaluation.user_id == current_user.id)
    )
    if eligibility_status:
        stmt = stmt.where(MatchEvaluation.eligibility_status == eligibility_status)
    if min_score is not None:
        stmt = stmt.where(MatchEvaluation.overall_match_score >= min_score)
        
    stmt = stmt.order_by(desc(MatchEvaluation.overall_match_score))
    res = await db.execute(stmt)
    items = res.scalars().all()

    # If no results yet, auto-run matching
    if not items:
        # Check if profile exists
        profile_res = await db.execute(select(StudentProfile).where(StudentProfile.user_id == current_user.id))
        if profile_res.scalar_one_or_none():
            items = await run_matching_engine(MatchRunRequest(force_recalculate=True), current_user, db)
            
    return items
