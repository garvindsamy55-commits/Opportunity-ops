from fastapi import APIRouter, Depends, HTTPException, status
from app.database import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from datetime import timedelta
from backend.app.database import get_db
from backend.app.models.user import User, StudentProfile
from backend.app.schemas.auth import UserRegister, UserLogin, Token, UserOut
from backend.app.auth import (
    get_password_hash,
    verify_password,
    create_access_token,
    get_current_active_user
)
from backend.app.config import settings

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(user_in: UserRegister, db: AsyncSession = Depends(get_db)):
    # Check if user already exists
    existing = await db.execute(select(User).where(User.email == user_in.email))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        )
    
    # Create user
    new_user = User(
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
        is_active=True
    )
    db.add(new_user)
    await db.flush()
    
    # Create associated student profile
    new_profile = StudentProfile(
        user_id=new_user.id,
        full_name=user_in.full_name,
        education_level=user_in.education_level,
        academic_discipline=user_in.academic_discipline,
        institution=user_in.institution,
        country=user_in.country,
        skills=["Python", "Research Analysis", "Problem Solving"],
        interests=["Artificial Intelligence", "Computational Science"],
        achievements=[],
        preferred_opportunity_types=["Scholarship", "Research Internship", "Fellowship"],
        location_preferences=["Remote", "Global"]
    )
    db.add(new_profile)
    await db.commit()
    await db.refresh(new_user)
    
    token = create_access_token(
        data={"sub": new_user.id, "email": new_user.email},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return Token(access_token=token, user_id=new_user.id, email=new_user.email)

@router.post("/login", response_model=Token)
async def login(user_in: UserLogin, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == user_in.email))
    user = result.scalar_one_or_none()
    if not user or not verify_password(user_in.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user")

    token = create_access_token(
        data={"sub": user.id, "email": user.email},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return Token(access_token=token, user_id=user.id, email=user.email)

@router.post("/logout")
async def logout(current_user: User = Depends(get_current_active_user)):
    return {"message": "Logged out successfully"}

@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_active_user)):
    return current_user
