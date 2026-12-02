from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_optional_current_user
from app.models.d1_users import User
from app.models.d2_ai import UserInteraction
from app.routers.products import _serialize_product
from app.schemas.ai import (
    ParsedQueryIntent,
    SearchResponse,
    SearchResultItem,
    VoiceSearchRequest,
)
from app.services.ai.search import extract_image_visual_labels, search_products

router = APIRouter(prefix="/api/v1/search", tags=["AI Smart Search (D2 / DFD 3.0)"])

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def _log_search_interaction(
    db: Session,
    user: Optional[User],
    event_type: str,
    query_text: str,
    metadata: Optional[dict] = None,
) -> None:
    if user and user.personalization_consent:
        db.add(
            UserInteraction(
                user_id=user.id,
                event_type=event_type,
                search_query=query_text[:300],
                weight=1.5,
                metadata_json=metadata or {},
            )
        )
        db.commit()


@router.get("", response_model=SearchResponse)
def keyword_and_nl_search(
    q: str = Query(..., min_length=1, description="Keyword or natural-language shopping query"),
    category: Optional[str] = Query(default=None),
    min_price: Optional[float] = Query(default=None, ge=0),
    max_price: Optional[float] = Query(default=None, ge=0),
    limit: int = Query(default=20, ge=1, le=50),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> SearchResponse:
    """Search catalogue using keywords and natural-language intent (budget, category, attributes)."""
    intent, ranked = search_products(
        db,
        raw_query=q,
        category_slug=category,
        min_price_override=min_price,
        max_price_override=max_price,
        limit=limit,
    )
    _log_search_interaction(db, current_user, "search", q, {"detected_category": intent["detected_category"]})

    return SearchResponse(
        mode="keyword_nl",
        intent=ParsedQueryIntent(**intent),
        total_results=len(ranked),
        results=[
            SearchResultItem(product=_serialize_product(p), relevance_score=score, match_reasons=reasons)
            for p, score, reasons in ranked
        ],
    )


@router.post("/voice", response_model=SearchResponse)
def voice_search(
    payload: VoiceSearchRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> SearchResponse:
    """Process EN/HI/BN voice transcript into normalized intent and ranked product results."""
    intent, ranked = search_products(db, raw_query=payload.transcript, limit=20)
    _log_search_interaction(
        db,
        current_user,
        "voice_search",
        payload.transcript,
        {"language": payload.language},
    )

    return SearchResponse(
        mode="voice",
        intent=ParsedQueryIntent(**intent),
        total_results=len(ranked),
        results=[
            SearchResultItem(product=_serialize_product(p), relevance_score=score, match_reasons=reasons)
            for p, score, reasons in ranked
        ],
    )


@router.post("/image", response_model=SearchResponse)
async def image_search(
    file: UploadFile = File(...),
    hint_tags: Optional[str] = Form(default=None),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> SearchResponse:
    """Visual product search handler validating image format and matching extracted visual tags."""
    filename = file.filename or ""
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    content_type = (file.content_type or "").lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS and not content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image format. Upload JPG, PNG, or WEBP.",
        )

    raw_bytes = await file.read()
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded image file is empty")

    labels = extract_image_visual_labels(filename, hint_tags)
    query_str = " ".join(labels)
    intent, ranked = search_products(db, raw_query=query_str, extra_tags=labels, limit=12)

    _log_search_interaction(
        db,
        current_user,
        "image_search",
        query_str,
        {"filename": filename, "labels": labels, "bytes": len(raw_bytes)},
    )

    return SearchResponse(
        mode="image",
        intent=ParsedQueryIntent(**intent),
        total_results=len(ranked),
        detected_labels=labels,
        results=[
            SearchResultItem(product=_serialize_product(p), relevance_score=score, match_reasons=reasons)
            for p, score, reasons in ranked
        ],
    )
