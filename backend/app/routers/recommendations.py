from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, get_optional_current_user
from app.models.d1_users import User
from app.models.d2_ai import UserInteraction
from app.models.d3_catalog import Product
from app.routers.products import _serialize_product
from app.schemas.ai import (
    InteractionCreateRequest,
    RecommendationItemOut,
    RecommendationResponse,
)
from app.services.ai.recommender import find_budget_alternatives, generate_recommendations

router = APIRouter(prefix="/api/v1", tags=["AI Recommendations & Signals (D2 / DFD 3.0)"])


@router.get("/recommendations", response_model=RecommendationResponse)
def get_recommendations(
    limit: int = Query(default=6, ge=1, le=20),
    context: str = Query(default="home"),
    simulate_ai_error: bool = Query(default=False, description="Test automatic fallback to popular items"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> RecommendationResponse:
    """Personalized hybrid recommendations with clear reasons, cold-start, and error fallback."""
    personalized, fallback_used, fallback_reason, items = generate_recommendations(
        db,
        user=current_user,
        limit=limit,
        context=context,
        simulate_ai_error=simulate_ai_error,
    )
    return RecommendationResponse(
        personalized=personalized,
        fallback_used=fallback_used,
        fallback_reason=fallback_reason,
        items=[
            RecommendationItemOut(
                product=_serialize_product(prod),
                score=score,
                strategy=strategy,
                reason=reason,
            )
            for prod, score, strategy, reason in items
        ],
    )


@router.get("/recommendations/alternatives/{product_id}", response_model=RecommendationResponse)
def get_budget_alternatives(
    product_id: int,
    max_budget: Optional[float] = Query(default=None, gt=0),
    limit: int = Query(default=4, ge=1, le=10),
    db: Session = Depends(get_db),
) -> RecommendationResponse:
    """Suggest lower-cost or budget-matched alternative products in the same category."""
    target = db.query(Product).filter(Product.id == product_id, Product.is_active.is_(True)).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    alts = find_budget_alternatives(db, target=target, max_budget=max_budget, limit=limit)
    return RecommendationResponse(
        personalized=False,
        fallback_used=False,
        items=[
            RecommendationItemOut(
                product=_serialize_product(prod),
                score=score,
                strategy=strategy,
                reason=reason,
            )
            for prod, score, strategy, reason in alts
        ],
    )


@router.post("/interactions", status_code=status.HTTP_201_CREATED)
def record_interaction(
    payload: InteractionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Record user click/view/compare event in D2 if personalization consent is enabled."""
    if not current_user.personalization_consent:
        return {"recorded": False, "reason": "personalization_consent_disabled"}

    if payload.product_id is not None:
        exists = db.query(Product.id).filter(Product.id == payload.product_id).first()
        if not exists:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    weights = {
        "view": 1.0,
        "click": 1.5,
        "compare": 2.0,
        "chat_recommend_click": 2.5,
    }
    db.add(
        UserInteraction(
            user_id=current_user.id,
            product_id=payload.product_id,
            event_type=payload.event_type,
            weight=weights.get(payload.event_type, 1.0),
            metadata_json=payload.metadata_json,
        )
    )
    db.commit()
    return {"recorded": True, "event_type": payload.event_type}
