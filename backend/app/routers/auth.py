import random
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.core.utils import ensure_utc
from app.models.d1_users import OTPVerification, User, UserProfile
from app.schemas.auth import (
    AuthTokenResponse,
    LoginRequest,
    RegisterRequest,
    RegisterResponse,
    RequestOTPRequest,
    RequestOTPResponse,
    UserSummaryOut,
    VerifyOTPRequest,
)
from app.services.notifications import localized_greeting, log_audit, log_notification

router = APIRouter(prefix="/api/v1/auth", tags=["Auth & OTP (DFD 1.0)"])


def _find_user_by_identifier(db: Session, identifier: str) -> Optional[User]:
    cleaned = identifier.strip()
    return db.query(User).filter(or_(User.email == cleaned.lower(), User.phone == cleaned)).first()


def _create_otp(db: Session, identifier: str, purpose: str, user: Optional[User]) -> OTPVerification:
    otp_code = f"{random.randint(100000, 999999)}"
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)
    otp = OTPVerification(
        user_id=user.id if user else None,
        identifier=identifier.strip().lower() if "@" in identifier else identifier.strip(),
        otp_code=otp_code,
        purpose=purpose,
        is_used=False,
        expires_at=expires_at,
    )
    db.add(otp)
    if user:
        channel = "sms" if user.phone and identifier.strip() == user.phone else "email"
        log_notification(
            db,
            user_id=user.id,
            channel=channel,
            event_type="otp",
            title=f"Your ShopAI {purpose.title()} OTP",
            message=f"Use OTP {otp_code} to complete your {purpose}. Valid for 10 minutes.",
            metadata={"purpose": purpose},
        )
    return otp


def _build_token_response(user: User) -> AuthTokenResponse:
    token = create_access_token(
        subject=str(user.id),
        extra_claims={"role": user.role, "email": user.email},
    )
    return AuthTokenResponse(
        access_token=token,
        greeting=localized_greeting(user.full_name, user.preferred_language),
        user=UserSummaryOut.model_validate(user),
    )


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)) -> RegisterResponse:
    """Register a Customer or Seller account in D1 and generate a simulated verification OTP."""
    email_norm = payload.email.strip().lower()
    if db.query(User).filter(User.email == email_norm).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")

    phone_norm = payload.phone.strip() if payload.phone else None
    if phone_norm and db.query(User).filter(User.phone == phone_norm).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this phone number already exists")

    user = User(
        full_name=payload.full_name.strip(),
        email=email_norm,
        phone=phone_norm,
        password_hash=hash_password(payload.password),
        role=payload.role,
        preferred_language=payload.preferred_language,
        personalization_consent=payload.personalization_consent,
        is_verified=False,
        is_active=True,
    )
    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        store_name=payload.store_name.strip() if payload.store_name and payload.role == "seller" else None,
        preferred_categories=[],
    )
    db.add(profile)

    otp = _create_otp(db, email_norm, "register", user)
    log_audit(
        db,
        user_id=user.id,
        actor_role=user.role,
        action="USER_REGISTERED",
        resource_type="user",
        resource_id=str(user.id),
        details={"email": email_norm, "role": user.role},
    )
    db.commit()

    return RegisterResponse(
        message="Account created. Please verify using the simulated OTP.",
        user_id=user.id,
        email=user.email,
        role=user.role,
        otp_sent_to=email_norm,
        simulated_otp=otp.otp_code,
    )


@router.post("/request-otp", response_model=RequestOTPResponse)
def request_otp(payload: RequestOTPRequest, db: Session = Depends(get_db)) -> RequestOTPResponse:
    """Generate a simulated OTP for login, registration verification, or reset."""
    user = _find_user_by_identifier(db, payload.identifier)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated")

    otp = _create_otp(db, payload.identifier, payload.purpose, user)
    db.commit()
    return RequestOTPResponse(
        message="Simulated OTP generated and logged.",
        identifier=otp.identifier,
        purpose=otp.purpose,
        expires_at=otp.expires_at,
        simulated_otp=otp.otp_code,
    )


@router.post("/verify-otp", response_model=AuthTokenResponse)
def verify_otp(payload: VerifyOTPRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    """Verify a simulated OTP, mark account verified, and issue a JWT session."""
    ident = payload.identifier.strip().lower() if "@" in payload.identifier else payload.identifier.strip()
    otp = (
        db.query(OTPVerification)
        .filter(
            OTPVerification.identifier == ident,
            OTPVerification.purpose == payload.purpose,
            OTPVerification.is_used.is_(False),
        )
        .order_by(OTPVerification.id.desc())
        .first()
    )
    if not otp or otp.otp_code != payload.otp_code.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Wrong or invalid OTP")

    if ensure_utc(otp.expires_at) < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OTP has expired")

    user = _find_user_by_identifier(db, payload.identifier)
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User account not found or inactive")

    otp.is_used = True
    user.is_verified = True
    log_audit(
        db,
        user_id=user.id,
        actor_role=user.role,
        action="OTP_VERIFIED",
        resource_type="user",
        resource_id=str(user.id),
        details={"purpose": payload.purpose},
    )
    db.commit()
    db.refresh(user)
    return _build_token_response(user)


@router.post("/login", response_model=AuthTokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    """Authenticate using Email/Phone + Password or Email/Phone + OTP."""
    user = _find_user_by_identifier(db, payload.identifier)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is suspended or inactive")

    if payload.password:
        if not verify_password(payload.password, user.password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    elif payload.otp_code:
        ident = payload.identifier.strip().lower() if "@" in payload.identifier else payload.identifier.strip()
        otp = (
            db.query(OTPVerification)
            .filter(
                OTPVerification.identifier == ident,
                OTPVerification.purpose == "login",
                OTPVerification.is_used.is_(False),
            )
            .order_by(OTPVerification.id.desc())
            .first()
        )
        if not otp or otp.otp_code != payload.otp_code.strip():
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Wrong or invalid OTP")
        if ensure_utc(otp.expires_at) < datetime.now(timezone.utc):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OTP has expired")
        otp.is_used = True
        user.is_verified = True
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either password or otp_code to sign in",
        )

    log_audit(
        db,
        user_id=user.id,
        actor_role=user.role,
        action="USER_LOGIN",
        resource_type="user",
        resource_id=str(user.id),
    )
    db.commit()
    db.refresh(user)
    return _build_token_response(user)
