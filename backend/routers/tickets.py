"""
Smart Office Handoff Ticket router.
Turns out-of-scope fallback redirects into actionable inquiry tickets for SACLI offices.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List
from datetime import datetime
from uuid import UUID
import logging

from db.database import get_db
from models.schemas import InquiryTicket
from auth.jwt_handler import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Tickets"])


class TicketCreateRequest(BaseModel):
    session_id: Optional[UUID] = None
    target_office: str = Field(..., min_length=2, max_length=100)
    user_query: str = Field(..., min_length=3, max_length=1000)
    applicant_name: Optional[str] = Field(None, max_length=150)
    contact_email: Optional[str] = Field(None, max_length=255)


class TicketUpdateRequest(BaseModel):
    status: str = Field(..., pattern="^(open|in_progress|resolved)$")
    admin_notes: Optional[str] = Field(None, max_length=1000)


class TicketResponse(BaseModel):
    id: int
    session_id: Optional[UUID] = None
    target_office: str
    user_query: str
    applicant_name: Optional[str] = None
    contact_email: Optional[str] = None
    status: str
    admin_notes: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


@router.post("/api/tickets", response_model=TicketResponse, status_code=201)
async def create_inquiry_ticket(
    payload: TicketCreateRequest,
    db: AsyncSession = Depends(get_db),
):
    """Submit an office handoff inquiry ticket from the public chat UI."""
    ticket = InquiryTicket(
        session_id=payload.session_id,
        target_office=payload.target_office.strip(),
        user_query=payload.user_query.strip(),
        applicant_name=payload.applicant_name.strip() if payload.applicant_name else None,
        contact_email=payload.contact_email.strip() if payload.contact_email else None,
        status="open",
    )
    db.add(ticket)
    await db.commit()
    await db.refresh(ticket)
    logger.info(f"Created inquiry ticket id={ticket.id} office='{ticket.target_office}'")
    return ticket


@router.get("/api/admin/tickets", response_model=List[TicketResponse])
async def list_inquiry_tickets(
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_admin: dict = Depends(get_current_user),
):
    """List office handoff tickets for admin review."""
    query = select(InquiryTicket).order_by(InquiryTicket.created_at.desc())
    if status:
        query = query.where(InquiryTicket.status == status)
    result = await db.execute(query.limit(100))
    return result.scalars().all()


@router.put("/api/admin/tickets/{ticket_id}", response_model=TicketResponse)
async def update_inquiry_ticket(
    ticket_id: int,
    payload: TicketUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_admin: dict = Depends(get_current_user),
):
    """Update status or admin notes of an inquiry ticket."""
    result = await db.execute(select(InquiryTicket).where(InquiryTicket.id == ticket_id))
    ticket = result.scalars().first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    ticket.status = payload.status
    if payload.admin_notes is not None:
        ticket.admin_notes = payload.admin_notes
    await db.commit()
    await db.refresh(ticket)
    return ticket
