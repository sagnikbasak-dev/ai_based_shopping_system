from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_optional_current_user
from app.models.d1_users import User
from app.models.d2_ai import ChatMessage, ChatSession
from app.models.d3_catalog import Product
from app.schemas.ai import (
    ChatMessageCreateRequest,
    ChatMessageOut,
    ChatProductLink,
    ChatReplyResponse,
    ChatSessionCreateRequest,
    ChatSessionOut,
)
from app.services.ai.chatbot import generate_chatbot_reply

router = APIRouter(prefix="/api/v1/chat", tags=["AI Shopping Assistant (D2 / SRS 3.2.5)"])


def _hydrate_message(db: Session, msg: ChatMessage) -> ChatMessageOut:
    links: List[ChatProductLink] = []
    ids = msg.suggested_product_ids_json or []
    if ids:
        products = db.query(Product).filter(Product.id.in_(ids)).all()
        by_id = {p.id: p for p in products}
        for pid in ids:
            p = by_id.get(pid)
            if p:
                links.append(
                    ChatProductLink(
                        id=p.id,
                        title=p.title,
                        price=p.price,
                        url=f"/products/{p.id}",
                        image_url=p.image_url,
                    )
                )
    return ChatMessageOut(
        id=msg.id,
        session_id=msg.session_id,
        sender=msg.sender,
        content=msg.content,
        intent=msg.intent,
        suggested_product_ids_json=ids,
        suggested_products=links,
        created_at=msg.created_at,
    )


def _check_session_access(session: ChatSession, user: Optional[User]) -> None:
    if session.user_id is not None:
        if user is None or (user.role != "admin" and session.user_id != user.id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this chat session")


@router.post("/sessions", response_model=ChatSessionOut, status_code=status.HTTP_201_CREATED)
def create_chat_session(
    payload: ChatSessionCreateRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> ChatSessionOut:
    session = ChatSession(
        user_id=current_user.id if current_user else None,
        title=(payload.title or "Shopping Assistant").strip(),
        language=payload.language,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return ChatSessionOut(
        id=session.id,
        user_id=session.user_id,
        title=session.title,
        language=session.language,
        escalated_to_human=session.escalated_to_human,
        created_at=session.created_at,
        messages=[],
    )


@router.get("/sessions/{session_id}", response_model=ChatSessionOut)
def get_chat_session(
    session_id: int,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> ChatSessionOut:
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found")
    _check_session_access(session, current_user)

    return ChatSessionOut(
        id=session.id,
        user_id=session.user_id,
        title=session.title,
        language=session.language,
        escalated_to_human=session.escalated_to_human,
        created_at=session.created_at,
        messages=[_hydrate_message(db, m) for m in session.messages],
    )


@router.post("/sessions/{session_id}/messages", response_model=ChatReplyResponse)
def send_chat_message(
    session_id: int,
    payload: ChatMessageCreateRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> ChatReplyResponse:
    """Send a query to the AI Shopping Assistant and receive answer + product links."""
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found")
    _check_session_access(session, current_user)

    if payload.language:
        session.language = payload.language

    user_msg = ChatMessage(
        session_id=session.id,
        sender="user",
        content=payload.content.strip(),
        intent="user_query",
        suggested_product_ids_json=[],
    )
    db.add(user_msg)
    db.flush()

    reply = generate_chatbot_reply(
        db,
        message_text=payload.content,
        language=session.language,
        simulate_timeout=payload.simulate_timeout,
    )
    if reply.escalated_to_human:
        session.escalated_to_human = True

    assistant_msg = ChatMessage(
        session_id=session.id,
        sender="assistant",
        content=reply.content,
        intent=reply.intent,
        suggested_product_ids_json=[p.id for p in reply.suggested_products],
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(user_msg)
    db.refresh(assistant_msg)

    return ChatReplyResponse(
        session_id=session.id,
        escalated_to_human=session.escalated_to_human,
        fallback_used=reply.fallback_used,
        user_message=_hydrate_message(db, user_msg),
        assistant_message=_hydrate_message(db, assistant_msg),
    )
