from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=20)
    password: str = Field(..., min_length=6, max_length=128)
    role: Literal["customer", "seller"] = "customer"
    preferred_language: Literal["en", "hi", "bn"] = "en"
    personalization_consent: bool = True
    store_name: Optional[str] = Field(default=None, max_length=150)


class RegisterResponse(BaseModel):
    message: str
    user_id: int
    email: str
    role: str
    otp_sent_to: str
    simulated_otp: str


class RequestOTPRequest(BaseModel):
    identifier: str = Field(..., min_length=3, max_length=255)
    purpose: Literal["register", "login", "reset"] = "login"


class RequestOTPResponse(BaseModel):
    message: str
    identifier: str
    purpose: str
    expires_at: datetime
    simulated_otp: str


class VerifyOTPRequest(BaseModel):
    identifier: str = Field(..., min_length=3, max_length=255)
    otp_code: str = Field(..., min_length=4, max_length=10)
    purpose: Literal["register", "login", "reset"] = "register"


class LoginRequest(BaseModel):
    identifier: str = Field(..., description="Email address or phone number")
    password: Optional[str] = None
    otp_code: Optional[str] = None


class UserSummaryOut(BaseModel):
    id: int
    full_name: str
    email: str
    phone: Optional[str] = None
    role: str
    preferred_language: str
    personalization_consent: bool
    is_verified: bool
    is_active: bool

    model_config = {"from_attributes": True}


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    greeting: str
    user: UserSummaryOut
