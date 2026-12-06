"""
Chat router for public-facing conversational AI endpoints.
Orchestrates the full RAG pipeline: retrieval → generation → logging.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
import uuid
import logging
import os
import json

from db.database import get_db, get_db_context
from models.pydantic_schemas import ChatRequest, ChatResponse, QuickReply, SourceCitation
from models.schemas import Conversation, Message, User
from services.retrieval import retrieve_relevant_context
from services.llm import generate_response, generate_response_streaming, build_fallback_message
from services.guardrails import check_prompt_injection, redact_pii
from auth.dependencies import get_optional_user

# RA 10173 compliance note: conversation logs are stored. Before production
# deployment, add: (1) a privacy notice shown to users on first chat, (2) a
# data retention policy (e.g. delete after 90 days), (3) user consent mechanism.

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Chat"])

# The limiter lives on app.state (set in main.py). We access it via the
# Request object at runtime to avoid a circular import with main.py.
# slowapi's @limiter.limit decorator needs a limiter instance at decoration
# time, so we create a thin proxy that delegates to app.state.limiter.
from slowapi import Limiter
from slowapi.util import get_remote_address

# Module-level limiter used only for the @limiter.limit decorator binding.
# The actual shared limiter on app.state takes precedence at runtime because
# slowapi resolves it from app.state when the middleware processes the request.
limiter = Limiter(key_func=get_remote_address)


def _sse_event(payload: dict) -> bytes:
    """Serialize a payload dict as a single Server-Sent Events data frame."""
    return f"data: {json.dumps(payload)}\n\n".encode("utf-8")


def _build_citations(matches) -> tuple[list[SourceCitation], Optional[float]]:
    """Build SourceCitation objects and top confidence score from KBMatch list."""
    if not matches:
        return [], None
    citations = []
    for match in matches:
        content = getattr(match, "content", "") or ""
        snippet = (content[:160] + "...") if len(content) > 160 else content
        category = getattr(match, "category", None)
        score = float(getattr(match, "similarity_score", 0.0) or 0.0)
        citations.append(
            SourceCitation(
                id=match.id,
                title=match.title,
                category_name=category.name if category else None,
                department=category.department if category else None,
                similarity_score=round(score, 3),
                snippet=snippet,
            )
        )
    top_conf = round(float(getattr(matches[0], "similarity_score", 0.0) or 0.0), 3)
    return citations, top_conf


@router.post("/chat", response_model=ChatResponse)
@limiter.limit("20/minute")
async def chat(
    request: Request,
    chat_request: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """
    Main chat endpoint - processes user messages through RAG pipeline.

    Flow:
    1. Validate input and manage session
    2. Embed query and search knowledge base
    3. Generate response (LLM or fallback)
    4. Log conversation
    5. Return response with metadata
    """
    try:
        # 1. Session management
        session_id = chat_request.session_id or uuid.uuid4()
        # Ensure session_id is always a uuid.UUID object so asyncpg gets the right type
        if isinstance(session_id, str):
            session_id = uuid.UUID(session_id)
        logger.info(f"[chat] user={current_user.id if current_user else None} session_id={session_id} type={type(session_id).__name__}")

        # Get or create conversation
        result = await db.execute(
            select(Conversation).where(Conversation.session_id == session_id)
        )
        conversation = result.scalars().first()
        
        if not conversation:
            conversation = Conversation(
                session_id=session_id,
                user_id=current_user.id if current_user else None,
            )
            db.add(conversation)
            await db.flush()  # Get conversation.id
            logger.info(f"[chat] Created conversation id={conversation.id} user_id={conversation.user_id} session_id={session_id}")
        elif current_user and conversation.user_id is None:
            # Associate existing anonymous conversation with the now-logged-in user
            conversation.user_id = current_user.id
        
        # 2. Log user message (with PII redaction for R.A. 10173 compliance)
        user_message = Message(
            conversation_id=conversation.id,
            sender="user",
            content=redact_pii(chat_request.message),
            matched_kb_ids=None,
            was_fallback=False
        )
        db.add(user_message)

        # 2b. Prompt-injection guardrail check
        is_blocked, guardrail_reply = check_prompt_injection(chat_request.message)
        if is_blocked:
            logger.warning("Blocked prompt-injection attempt in /api/chat")
            db.add(
                Message(
                    conversation_id=conversation.id,
                    sender="bot",
                    content=guardrail_reply,
                    matched_kb_ids=[],
                    was_fallback=True,
                )
            )
            await db.commit()
            return ChatResponse(
                response=guardrail_reply,
                session_id=session_id,
                was_fallback=True,
                matched_kb_ids=[],
                matched_kb_titles=[],
                sources=[],
                confidence=0.0,
            )

        # 3. RAG Pipeline: Retrieval
        logger.info(f"Processing query: '{chat_request.message[:100]}...'")
        matches, is_high_confidence = await retrieve_relevant_context(
            db, chat_request.message, top_k=5
        )
        
        # 4. RAG Pipeline: Generation or Fallback
        if is_high_confidence and matches:
            # High confidence - generate LLM response
            try:
                response_text = generate_response(matches, chat_request.message)
                matched_kb_ids = [match.id for match in matches]
                matched_kb_titles = [match.title for match in matches]
                sources, confidence = _build_citations(matches)
                was_fallback = False
                logger.info("Generated LLM response")
            except Exception as e:
                logger.error(f"LLM generation failed: {str(e)}, using fallback")
                response_text = build_fallback_message(chat_request.message)
                matched_kb_ids = []
                matched_kb_titles = []
                sources, confidence = [], 0.0
                was_fallback = True
        else:
            # Low confidence - use fallback
            response_text = build_fallback_message(chat_request.message)
            matched_kb_ids = []
            matched_kb_titles = []
            sources, confidence = [], 0.0
            was_fallback = True
            logger.info("Low confidence, using fallback response")
        
        # 5. Log bot response
        bot_message = Message(
            conversation_id=conversation.id,
            sender="bot",
            content=response_text,
            matched_kb_ids=matched_kb_ids,
            was_fallback=was_fallback
        )
        db.add(bot_message)
        
        await db.commit()
        logger.info(f"[chat] Committed conversation id={conversation.id} user_id={conversation.user_id}")
        
        # 6. Return response
        return ChatResponse(
            response=response_text,
            session_id=session_id,
            was_fallback=was_fallback,
            matched_kb_ids=matched_kb_ids,
            matched_kb_titles=matched_kb_titles,
            sources=sources,
            confidence=confidence,
        )
        
    except Exception as e:
        logger.error(f"Chat endpoint error: {str(e)}")
        await db.rollback()
        _is_prod = os.environ.get("ENVIRONMENT") == "production"
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "CHAT_ERROR",
                    "message": "An error occurred processing your message",
                    **({"details": str(e)} if not _is_prod else {}),
                }
            }
        )


@router.post("/chat/stream")
@limiter.limit("20/minute")
async def chat_stream(
    request: Request,
    chat_request: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """
    Streaming chat endpoint - same RAG pipeline as /api/chat, but streams the
    bot response to the client token-by-token over Server-Sent Events (SSE).

    Event format:
      - data: {"token": "..."}       (repeated, one per streamed chunk)
      - data: {"done": true, "session_id": "...", "was_fallback": bool,
               "matched_kb_ids": [...], "matched_kb_titles": [...]}  (terminal)
      - data: {"error": "..."}        (on failure)

    Conversation + message logging still happens: the user message is committed
    before streaming starts, and the complete bot message is logged after the
    stream finishes.
    """
    # --- Pre-streaming setup (runs with the request-scoped DB session) ---
    try:
        # 1. Session management
        session_id = chat_request.session_id or uuid.uuid4()
        if isinstance(session_id, str):
            session_id = uuid.UUID(session_id)

        result = await db.execute(
            select(Conversation).where(Conversation.session_id == session_id)
        )
        conversation = result.scalars().first()

        if not conversation:
            conversation = Conversation(
                session_id=session_id,
                user_id=current_user.id if current_user else None,
            )
            db.add(conversation)
            await db.flush()
        elif current_user and conversation.user_id is None:
            conversation.user_id = current_user.id

        # 2. Log the user message BEFORE streaming starts (with PII redaction)
        user_message = Message(
            conversation_id=conversation.id,
            sender="user",
            content=redact_pii(chat_request.message),
            matched_kb_ids=None,
            was_fallback=False,
        )
        db.add(user_message)

        # 2b. Prompt-injection guardrail check
        is_blocked, guardrail_reply = check_prompt_injection(chat_request.message)
        if is_blocked:
            logger.warning("Blocked prompt-injection attempt in /api/chat/stream")
            matches = []
            response_text = guardrail_reply
            matched_kb_ids = []
            matched_kb_titles = []
            sources, confidence = [], 0.0
            was_fallback = True
            db.add(
                Message(
                    conversation_id=conversation.id,
                    sender="bot",
                    content=response_text,
                    matched_kb_ids=[],
                    was_fallback=True,
                )
            )
        else:
            # 3. RAG Pipeline: Retrieval
            matches, is_high_confidence = await retrieve_relevant_context(
                db, chat_request.message, top_k=5
            )

            # 4. Decide fallback vs. streaming generation
            if is_high_confidence and matches:
                matched_kb_ids = [match.id for match in matches]
                matched_kb_titles = [match.title for match in matches]
                sources, confidence = _build_citations(matches)
                was_fallback = False
                response_text = None  # will be produced by the stream
            else:
                response_text = build_fallback_message(chat_request.message)
                matched_kb_ids = []
                matched_kb_titles = []
                sources, confidence = [], 0.0
                was_fallback = True
                # Fallback is static - log the bot message now, before streaming
                db.add(
                    Message(
                        conversation_id=conversation.id,
                        sender="bot",
                        content=response_text,
                        matched_kb_ids=[],
                        was_fallback=True,
                    )
                )

        # Commit user message (and fallback bot message if applicable)
        await db.commit()
        conversation_id = conversation.id
    except Exception as e:
        logger.error(f"Chat stream setup error: {str(e)}")
        await db.rollback()
        _is_prod = os.environ.get("ENVIRONMENT") == "production"
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "CHAT_ERROR",
                    "message": "An error occurred processing your message",
                    **({"details": str(e)} if not _is_prod else {}),
                }
            }
        )

    # Capture primitives for the generator (avoids relying on the
    # request-scoped session staying open while the stream runs).
    query_text = chat_request.message
    fallback_text = response_text
    stream_matches = matches

    # --- SSE generator ---
    async def event_stream():
        try:
            if was_fallback:
                # Static fallback: send the whole message in one event
                yield _sse_event({"token": fallback_text})
                yield _sse_event({
                    "done": True,
                    "session_id": str(session_id),
                    "was_fallback": True,
                    "matched_kb_ids": [],
                    "matched_kb_titles": [],
                    "sources": [],
                    "confidence": 0.0,
                })
            else:
                full_text = ""
                for token in generate_response_streaming(stream_matches, query_text):
                    full_text += token
                    yield _sse_event({"token": token})

                # Log the complete bot message after streaming finishes
                try:
                    async with get_db_context() as log_db:
                        log_db.add(
                            Message(
                                conversation_id=conversation_id,
                                sender="bot",
                                content=full_text,
                                matched_kb_ids=matched_kb_ids,
                                was_fallback=False,
                            )
                        )
                except Exception as log_err:
                    logger.error(f"Failed to log streaming bot message: {log_err}")

                yield _sse_event({
                    "done": True,
                    "session_id": str(session_id),
                    "was_fallback": False,
                    "matched_kb_ids": matched_kb_ids,
                    "matched_kb_titles": matched_kb_titles,
                    "sources": [s.model_dump() for s in sources],
                    "confidence": confidence,
                })
        except Exception as e:
            logger.error(f"Streaming response error: {str(e)}")
            yield _sse_event({"error": "Streaming response failed"})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/quick-replies", response_model=list[QuickReply])
async def get_quick_replies():
    """
    Get quick reply buttons for common inquiry categories.

    Returns predefined categories that users can tap to initiate queries.
    """
    quick_replies = [
        QuickReply(
            id=1,
            name="Admission Requirements",
            query="What are the admission requirements for SACLI?"
        ),
        QuickReply(
            id=2,
            name="Enrollment Steps",
            query="What are the steps to enroll at SACLI?"
        ),
        QuickReply(
            id=3,
            name="Programs Offered",
            query="What programs and courses does SACLI offer?"
        ),
        QuickReply(
            id=4,
            name="Tuition & Payment",
            query="What are the tuition fees and payment options?"
        ),
        QuickReply(
            id=5,
            name="Scholarships",
            query="What scholarships are available at SACLI?"
        ),
        QuickReply(
            id=6,
            name="Contact Info",
            query="How can I contact SACLI offices?"
        ),
    ]
    
    return quick_replies
