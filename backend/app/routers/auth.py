"""Authentication endpoints: registration, login, logout, me."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from app.database import AsyncSession
from app.database import get_db
from app.models.models import User, StudentProfile, AuditLog
from app.schemas.auth import UserRegister, UserLogin, Token, UserResponse
from app.core.security import verify_password, get_password_hash, create_access_token
from app.core.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(user_in: UserRegister, db: AsyncSession = Depends(get_db)):
    existing_user = await db.execute(select(User).where(User.email == user_in.email.lower()))
    if existing_user.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists."
        )

    user = User(
        email=user_in.email.lower(),
        hashed_password=get_password_hash(user_in.password),
        full_name=user_in.full_name,
        is_active=True
    )
    db.add(user)
    await db.flush()

    profile = StudentProfile(
        user_id=user.id,
        education_level="Undergraduate",
        academic_discipline="Computer Science & AI",
        institution="MIT / Stanford / University",
        country="United States",
        skills=["Python", "Machine Learning", "Data Analysis", "Deep Learning", "Algorithms"],
        interests=["Autonomous Agents", "Artificial Intelligence", "Computational Biology", "Open Source"],
        academic_achievements=["Dean's Honor List", "Undergraduate Research Fellow", "Hackathon Finalist"],
        preferred_opportunity_types=[
            "Scholarships",
            "Research Internships",
            "Research Fellowships",
            "Academic Competitions",
            "Hackathons",
            "Student Innovation Challenges",
            "Conferences",
            "Grants"
        ],
        location_preferences=["Remote", "United States", "Europe", "Canada"],
        application_preferences={"auto_draft": True, "deadline_reminder_days": 7}
    )
    db.add(profile)

    audit = AuditLog(
        user_id=user.id,
        agent_node="AUTH",
        tool_name="UserRegistration",
        action="Register User",
        input_summary=f"Registered user {user.email}",
        output_summary=f"User ID {user.id} created with initial profile",
        permission_level="READ",
        result="Success"
    )
    db.add(audit)
    await db.commit()

    access_token = create_access_token(subject=user.id)
    return Token(
        access_token=access_token,
        token_type="bearer",
        user_id=user.id,
        email=user.email,
        full_name=user.full_name
    )


@router.post("/login", response_model=Token)
async def login(credentials: UserLogin, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == credentials.email.lower()))
    user = result.scalar_one_or_none()

    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Account is disabled.")

    audit = AuditLog(
        user_id=user.id,
        agent_node="AUTH",
        tool_name="UserLogin",
        action="Authenticate User",
        input_summary=f"Login attempt for {user.email}",
        output_summary=f"Session generated for {user.id}",
        permission_level="READ",
        result="Success"
    )
    db.add(audit)
    await db.commit()

    access_token = create_access_token(subject=user.id)
    return Token(
        access_token=access_token,
        token_type="bearer",
        user_id=user.id,
        email=user.email,
        full_name=user.full_name
    )


@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    audit = AuditLog(
        user_id=current_user.id,
        agent_node="AUTH",
        tool_name="UserLogout",
        action="Logout User",
        input_summary=f"Logout user {current_user.email}",
        output_summary="Session invalidated client-side",
        permission_level="READ",
        result="Success"
    )
    db.add(audit)
    await db.commit()
    return {"message": "Successfully logged out."}


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    prof_res = await db.execute(select(StudentProfile).where(StudentProfile.user_id == current_user.id))
    has_profile = prof_res.scalar_one_or_none() is not None

    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        is_active=current_user.is_active,
        created_at=current_user.created_at,
        has_profile=has_profile
    )
