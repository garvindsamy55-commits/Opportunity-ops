"""Student profile management endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from app.database import AsyncSession
from app.database import get_db
from app.models.models import User, StudentProfile, AuditLog
from app.schemas.profile import ProfileResponse, ProfileUpdate
from app.core.deps import get_current_user

router = APIRouter(prefix="/profile", tags=["Student Profile"])


@router.get("", response_model=ProfileResponse)
async def get_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(StudentProfile).where(StudentProfile.user_id == current_user.id))
    profile = result.scalar_one_or_none()

    if not profile:
        profile = StudentProfile(
            user_id=current_user.id,
            education_level="Undergraduate",
            academic_discipline="Computer Science",
            institution="",
            country="",
            skills=[],
            interests=[],
            academic_achievements=[],
            preferred_opportunity_types=[],
            location_preferences=["Remote"],
            application_preferences={}
        )
        db.add(profile)
        await db.commit()
        await db.refresh(profile)

    return profile


@router.put("", response_model=ProfileResponse)
async def update_profile(
    profile_update: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(StudentProfile).where(StudentProfile.user_id == current_user.id))
    profile = result.scalar_one_or_none()

    if not profile:
        profile = StudentProfile(user_id=current_user.id)
        db.add(profile)

    update_data = profile_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(profile, field, value)

    audit = AuditLog(
        user_id=current_user.id,
        agent_node="PROFILE",
        tool_name="UpdateProfile",
        action="Update Student Profile",
        input_summary=f"Updated fields: {list(update_data.keys())}",
        output_summary=f"Profile updated for user {current_user.id}",
        permission_level="PREPARE",
        result="Success"
    )
    db.add(audit)

    await db.commit()
    await db.refresh(profile)
    return profile
