from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.d1_users import NotificationLog, User, UserAddress, UserProfile
from app.models.d2_ai import ChatSession, RecommendationLog, UserInteraction
from app.schemas.users import (
    AddressCreate,
    AddressOut,
    NotificationOut,
    UserMeOut,
    UserMeUpdate,
    UserProfileOut,
)
from app.services.notifications import localized_greeting, log_audit

router = APIRouter(prefix="/api/v1", tags=["Profile, Consent & Notifications (D1)"])


def _to_user_me_out(user: User) -> UserMeOut:
    return UserMeOut(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        phone=user.phone,
        role=user.role,
        preferred_language=user.preferred_language,
        personalization_consent=user.personalization_consent,
        is_verified=user.is_verified,
        is_active=user.is_active,
        greeting=localized_greeting(user.full_name, user.preferred_language),
        profile=UserProfileOut.model_validate(user.profile) if user.profile else None,
    )


@router.get("/users/me", response_model=UserMeOut)
def get_my_profile(current_user: User = Depends(get_current_user)) -> UserMeOut:
    """Fetch current authenticated user's profile, greeting, language & consent state."""
    return _to_user_me_out(current_user)


@router.patch("/users/me", response_model=UserMeOut)
def update_my_profile(
    payload: UserMeUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserMeOut:
    """Update profile preferences, EN/HI/BN language, or AI personalization consent."""
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        phone_norm = payload.phone.strip()
        existing = db.query(User).filter(User.phone == phone_norm, User.id != current_user.id).first()
        if existing:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Phone number already in use")
        current_user.phone = phone_norm
    if payload.preferred_language is not None:
        current_user.preferred_language = payload.preferred_language
    if payload.personalization_consent is not None:
        current_user.personalization_consent = payload.personalization_consent

    profile = current_user.profile
    if not profile:
        profile = UserProfile(user_id=current_user.id, preferred_categories=[])
        db.add(profile)
        db.flush()

    if payload.preferred_categories is not None:
        profile.preferred_categories = payload.preferred_categories
    if payload.budget_min is not None:
        profile.budget_min = payload.budget_min
    if payload.budget_max is not None:
        profile.budget_max = payload.budget_max
    if payload.preferred_payment_method is not None:
        profile.preferred_payment_method = payload.preferred_payment_method
    if payload.store_name is not None and current_user.role == "seller":
        profile.store_name = payload.store_name.strip()
    if payload.gst_number is not None and current_user.role == "seller":
        profile.gst_number = payload.gst_number.strip()

    log_audit(
        db,
        user_id=current_user.id,
        actor_role=current_user.role,
        action="PROFILE_UPDATED",
        resource_type="user",
        resource_id=str(current_user.id),
        details={"personalization_consent": current_user.personalization_consent},
    )
    db.commit()
    db.refresh(current_user)
    return _to_user_me_out(current_user)


@router.delete("/users/me/personal-data")
def delete_my_personal_ai_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Opt out of AI personalization and delete stored AI interaction/recommendation history (SRS 3.3.8)."""
    interactions_deleted = (
        db.query(UserInteraction).filter(UserInteraction.user_id == current_user.id).delete()
    )
    recs_deleted = (
        db.query(RecommendationLog).filter(RecommendationLog.user_id == current_user.id).delete()
    )
    sessions = db.query(ChatSession).filter(ChatSession.user_id == current_user.id).all()
    for session in sessions:
        db.delete(session)

    current_user.personalization_consent = False
    if current_user.profile:
        current_user.profile.preferred_categories = []

    log_audit(
        db,
        user_id=current_user.id,
        actor_role=current_user.role,
        action="PERSONAL_DATA_CLEARED",
        resource_type="user",
        resource_id=str(current_user.id),
        details={
            "interactions_deleted": interactions_deleted,
            "recommendations_deleted": recs_deleted,
            "chat_sessions_deleted": len(sessions),
        },
    )
    db.commit()
    return {
        "message": "Personal AI interaction data deleted and personalization consent turned off.",
        "interactions_deleted": interactions_deleted,
        "recommendations_deleted": recs_deleted,
        "chat_sessions_deleted": len(sessions),
    }


@router.get("/users/me/addresses", response_model=List[AddressOut])
def list_my_addresses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[AddressOut]:
    return (
        db.query(UserAddress)
        .filter(UserAddress.user_id == current_user.id)
        .order_by(UserAddress.is_default.desc(), UserAddress.id.desc())
        .all()
    )


@router.post("/users/me/addresses", response_model=AddressOut, status_code=status.HTTP_201_CREATED)
def add_address(
    payload: AddressCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AddressOut:
    if payload.is_default:
        db.query(UserAddress).filter(UserAddress.user_id == current_user.id).update({"is_default": False})
    address = UserAddress(user_id=current_user.id, **payload.model_dump())
    db.add(address)
    db.commit()
    db.refresh(address)
    return address


@router.delete("/users/me/addresses/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_address(
    address_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    address = (
        db.query(UserAddress)
        .filter(UserAddress.id == address_id, UserAddress.user_id == current_user.id)
        .first()
    )
    if not address:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found")
    db.delete(address)
    db.commit()


@router.get("/notifications", response_model=List[NotificationOut])
def list_my_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[NotificationOut]:
    """Retrieve simulated Email, SMS, and Push notification logs for the current user."""
    return (
        db.query(NotificationLog)
        .filter(NotificationLog.user_id == current_user.id)
        .order_by(NotificationLog.created_at.desc(), NotificationLog.id.desc())
        .limit(50)
        .all()
    )
