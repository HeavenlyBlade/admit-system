"""
Admin User Management router (CRUD for public user accounts).
"""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, update
from typing import Optional, List
from datetime import datetime
import logging

from db.database import get_db
from models.schemas import User, Conversation
from auth.jwt_handler import get_current_user, hash_password

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin/users", tags=["Admin Users"])

VALID_LEVELS = {"preschool", "elementary", "junior_high", "senior_high", "college", "visitor"}


class AdminUserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: Optional[str] = Field(None, max_length=100)
    password: str = Field(..., min_length=6, max_length=128)
    education_level: Optional[str] = None


class AdminUserUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    email: Optional[str] = Field(None, max_length=100)
    password: Optional[str] = Field(None, min_length=6, max_length=128)
    education_level: Optional[str] = None


class AdminManagedUserOut(BaseModel):
    id: int
    username: str
    email: Optional[str] = None
    education_level: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    conversation_count: int = 0


@router.get("", response_model=List[AdminManagedUserOut])
async def list_users(
    search: Optional[str] = None,
    education_level: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_admin: dict = Depends(get_current_user),
):
    """List registered user accounts with conversation counts."""
    query = select(User).order_by(User.created_at.desc())
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.where(or_(User.username.ilike(term), User.email.ilike(term)))
    if education_level:
        query = query.where(User.education_level == education_level)

    res = await db.execute(query.limit(200))
    users = res.scalars().all()
    if not users:
        return []

    user_ids = [u.id for u in users]
    conv_res = await db.execute(
        select(Conversation.user_id, func.count(Conversation.id))
        .where(Conversation.user_id.in_(user_ids))
        .group_by(Conversation.user_id)
    )
    counts = {row[0]: row[1] for row in conv_res.fetchall()}

    return [
        AdminManagedUserOut(
            id=u.id,
            username=u.username,
            email=u.email,
            education_level=u.education_level,
            created_at=u.created_at,
            updated_at=u.updated_at,
            conversation_count=counts.get(u.id, 0),
        )
        for u in users
    ]


@router.post("", response_model=AdminManagedUserOut, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: AdminUserCreate,
    db: AsyncSession = Depends(get_db),
    current_admin: dict = Depends(get_current_user),
):
    """Create a new user account from the admin panel."""
    username = payload.username.strip()
    email = payload.email.strip() if payload.email and payload.email.strip() else None

    if payload.education_level and payload.education_level not in VALID_LEVELS:
        raise HTTPException(status_code=400, detail="Invalid education_level")

    existing_u = await db.execute(select(User).where(User.username == username))
    if existing_u.scalars().first():
        raise HTTPException(status_code=400, detail="Username already exists")

    if email:
        existing_e = await db.execute(select(User).where(User.email == email))
        if existing_e.scalars().first():
            raise HTTPException(status_code=400, detail="Email already exists")

    new_user = User(
        username=username,
        email=email,
        password_hash=hash_password(payload.password),
        education_level=payload.education_level or None,
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    logger.info(f"Admin created user id={new_user.id} username='{new_user.username}'")

    return AdminManagedUserOut(
        id=new_user.id,
        username=new_user.username,
        email=new_user.email,
        education_level=new_user.education_level,
        created_at=new_user.created_at,
        updated_at=new_user.updated_at,
        conversation_count=0,
    )


@router.put("/{user_id}", response_model=AdminManagedUserOut)
async def update_user(
    user_id: int,
    payload: AdminUserUpdate,
    db: AsyncSession = Depends(get_db),
    current_admin: dict = Depends(get_current_user),
):
    """Update a user's username, email, education_level, or password."""
    res = await db.execute(select(User).where(User.id == user_id))
    user = res.scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if payload.username is not None:
        new_username = payload.username.strip()
        if new_username != user.username:
            dup = await db.execute(select(User).where(User.username == new_username))
            if dup.scalars().first():
                raise HTTPException(status_code=400, detail="Username already exists")
            user.username = new_username

    if payload.email is not None:
        new_email = payload.email.strip() or None
        if new_email and new_email != user.email:
            dup = await db.execute(select(User).where(User.email == new_email))
            if dup.scalars().first():
                raise HTTPException(status_code=400, detail="Email already exists")
        user.email = new_email

    if payload.education_level is not None:
        lvl = payload.education_level.strip() or None
        if lvl and lvl not in VALID_LEVELS:
            raise HTTPException(status_code=400, detail="Invalid education_level")
        user.education_level = lvl

    if payload.password:
        user.password_hash = hash_password(payload.password)

    user.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(user)

    conv_count_res = await db.execute(
        select(func.count(Conversation.id)).where(Conversation.user_id == user.id)
    )
    conv_count = conv_count_res.scalar() or 0

    return AdminManagedUserOut(
        id=user.id,
        username=user.username,
        email=user.email,
        education_level=user.education_level,
        created_at=user.created_at,
        updated_at=user.updated_at,
        conversation_count=conv_count,
    )


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_admin: dict = Depends(get_current_user),
):
    """Delete a user account while preserving anonymized conversation logs."""
    res = await db.execute(select(User).where(User.id == user_id))
    user = res.scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    await db.execute(
        update(Conversation).where(Conversation.user_id == user_id).values(user_id=None)
    )
    await db.delete(user)
    await db.commit()
    logger.info(f"Admin deleted user id={user_id}")
