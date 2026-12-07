"""
User authentication router for ADMIT system.
Handles username/password registration, login, and profile management.
"""
import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from db.database import get_db
from models.schemas import User
from models.pydantic_schemas import UserCreate, UserLogin, Token, UserResponse, ProfileUpdate
from auth.jwt_handler import create_access_token, hash_password, verify_password
from auth.dependencies import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(tags=["User Auth"])


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(
    request: Request,
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Register a new user with username and password.
    Returns JWT token and user information.
    Rate limited to 3 attempts per minute to prevent abuse.
    """
    limiter = request.app.state.limiter
    await limiter.check_limit("3/minute", key_func=lambda req: req.client.host)(request)
    try:
        # Check if username already exists
        result = await db.execute(select(User).where(User.username == user_data.username))
        if result.scalars().first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already registered"
            )
        
        # Check if email already exists (if provided)
        if user_data.email:
            result = await db.execute(select(User).where(User.email == user_data.email))
            if result.scalars().first():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email already registered"
                )
        
        # Create new user
        hashed_password = hash_password(user_data.password)
        new_user = User(
            username=user_data.username,
            email=user_data.email,
            password_hash=hashed_password,
            education_level=None,
        )
        
        db.add(new_user)
        await db.flush()
        await db.refresh(new_user)
        
        # Create JWT token (7-day expiration)
        access_token = create_access_token(
            data={"sub": str(new_user.id)},
            days=7
        )
        
        logger.info(f"New user registered: {new_user.username} (id={new_user.id})")
        
        return Token(
            access_token=access_token,
            token_type="bearer",
            user=UserResponse(
                id=new_user.id,
                username=new_user.username,
                email=new_user.email,
                education_level=new_user.education_level,
                created_at=new_user.created_at,
            )
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Registration failed: {str(e)}"
        )


@router.post("/login", response_model=Token)
async def login(
    request: Request,
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db),
):
    """
    Authenticate user with username and password.
    Returns JWT token and user information.
    Rate limited to 5 attempts per minute to prevent brute force attacks.
    """
    limiter = request.app.state.limiter
    await limiter.check_limit("5/minute", key_func=lambda req: req.client.host)(request)
    try:
        # Find user by username
        result = await db.execute(select(User).where(User.username == credentials.username))
        user = result.scalars().first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password"
            )
        
        # Verify password
        if not verify_password(credentials.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password"
            )
        
        # Update last login timestamp
        user.updated_at = datetime.now(timezone.utc)
        
        # Create JWT token (7-day expiration)
        access_token = create_access_token(
            data={"sub": str(user.id)},
            days=7
        )
        
        logger.info(f"User logged in: {user.username} (id={user.id})")
        
        return Token(
            access_token=access_token,
            token_type="bearer",
            user=UserResponse(
                id=user.id,
                username=user.username,
                email=user.email,
                education_level=user.education_level,
                created_at=user.created_at,
            )
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {str(e)}"
        )


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: User = Depends(get_current_user),
):
    """
    Get current authenticated user information.
    Requires valid JWT token in Authorization header.
    """
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        education_level=current_user.education_level,
        created_at=current_user.created_at,
    )


@router.put("/profile", response_model=UserResponse)
async def update_profile(
    profile_data: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update current user's profile (education level).
    Requires valid JWT token in Authorization header.
    """
    try:
        # Update education level
        if profile_data.education_level is not None:
            current_user.education_level = profile_data.education_level
            current_user.updated_at = datetime.now(timezone.utc)
        
        logger.info(f"User profile updated: {current_user.username} (id={current_user.id})")
        
        return UserResponse(
            id=current_user.id,
            username=current_user.username,
            email=current_user.email,
            education_level=current_user.education_level,
            created_at=current_user.created_at,
        )
        
    except Exception as e:
        logger.error(f"Profile update error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Profile update failed: {str(e)}"
        )
