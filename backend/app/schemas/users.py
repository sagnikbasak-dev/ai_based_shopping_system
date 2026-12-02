from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class UserProfileOut(BaseModel):
    avatar_url: Optional[str] = None
    store_name: Optional[str] = None
    gst_number: Optional[str] = None
    preferred_categories: List[str] = []
    budget_min: Optional[float] = None
    budget_max: Optional[float] = None
    preferred_payment_method: Optional[str] = None

    model_config = {"from_attributes": True}


class UserMeOut(BaseModel):
    id: int
    full_name: str
    email: str
    phone: Optional[str] = None
    role: str
    preferred_language: str
    personalization_consent: bool
    is_verified: bool
    is_active: bool
    greeting: str
    profile: Optional[UserProfileOut] = None

    model_config = {"from_attributes": True}


class UserMeUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=20)
    preferred_language: Optional[Literal["en", "hi", "bn"]] = None
    personalization_consent: Optional[bool] = None
    preferred_categories: Optional[List[str]] = None
    budget_min: Optional[float] = Field(default=None, ge=0)
    budget_max: Optional[float] = Field(default=None, ge=0)
    preferred_payment_method: Optional[Literal["upi", "card", "net_banking", "cod", "wallet"]] = None
    store_name: Optional[str] = Field(default=None, max_length=150)
    gst_number: Optional[str] = Field(default=None, max_length=30)


class AddressCreate(BaseModel):
    label: str = Field(default="Home", max_length=40)
    recipient_name: str = Field(..., min_length=2, max_length=120)
    phone: str = Field(..., min_length=6, max_length=20)
    line1: str = Field(..., min_length=3, max_length=255)
    line2: Optional[str] = Field(default=None, max_length=255)
    city: str = Field(..., min_length=2, max_length=100)
    state: str = Field(..., min_length=2, max_length=100)
    postal_code: str = Field(..., min_length=4, max_length=20)
    country: str = Field(default="India", max_length=60)
    is_default: bool = False


class AddressOut(AddressCreate):
    id: int
    user_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationOut(BaseModel):
    id: int
    channel: str
    event_type: str
    title: str
    message: str
    status: str
    metadata_json: Dict[str, Any] = {}
    created_at: datetime

    model_config = {"from_attributes": True}


class AdminUserUpdate(BaseModel):
    is_active: Optional[bool] = None
    is_verified: Optional[bool] = None
    role: Optional[Literal["customer", "seller", "admin"]] = None
