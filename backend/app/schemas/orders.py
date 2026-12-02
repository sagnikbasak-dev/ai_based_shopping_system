from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


PaymentMethod = Literal["upi", "card", "net_banking", "cod", "wallet"]


class InlineAddress(BaseModel):
    recipient_name: str = Field(..., min_length=2, max_length=120)
    phone: str = Field(..., min_length=6, max_length=20)
    line1: str = Field(..., min_length=3, max_length=255)
    line2: Optional[str] = None
    city: str = Field(..., min_length=2, max_length=100)
    state: str = Field(..., min_length=2, max_length=100)
    postal_code: str = Field(..., min_length=4, max_length=20)
    country: str = "India"


class CheckoutRequest(BaseModel):
    address_id: Optional[int] = None
    shipping_address: Optional[InlineAddress] = None
    promo_code: Optional[str] = None
    payment_method: PaymentMethod
    payment_details: Dict[str, Any] = {}
    simulate_fail: bool = False


class OrderItemOut(BaseModel):
    id: int
    product_id: int
    seller_id: int
    product_title_snapshot: str
    unit_price: float
    tax_rate_percent: float
    quantity: int
    line_total: float

    model_config = {"from_attributes": True}


class PaymentTransactionOut(BaseModel):
    id: int
    order_id: int
    gateway_ref: str
    method: str
    amount: float
    currency: str
    status: str
    masked_instrument: str
    gateway_response_json: Dict[str, Any] = {}
    created_at: datetime

    model_config = {"from_attributes": True}


class TrackingEventOut(BaseModel):
    id: int
    status: str
    location: str
    description: str
    event_time: datetime

    model_config = {"from_attributes": True}


class ShipmentOut(BaseModel):
    id: int
    order_id: int
    partner_name: str
    tracking_number: str
    current_status: str
    current_hub: str
    estimated_delivery: Optional[datetime] = None
    events: List[TrackingEventOut] = []

    model_config = {"from_attributes": True}


class OrderOut(BaseModel):
    id: int
    order_number: str
    user_id: int
    shipping_address_json: Dict[str, Any]
    subtotal: float
    discount_amount: float
    tax_amount: float
    shipping_fee: float
    total_amount: float
    applied_promo_code: Optional[str] = None
    payment_method: str
    payment_status: str
    order_status: str
    expected_delivery_date: Optional[datetime] = None
    created_at: datetime
    items: List[OrderItemOut] = []

    model_config = {"from_attributes": True}


class CheckoutResponse(BaseModel):
    message: str
    order: OrderOut
    payment: PaymentTransactionOut
    shipment: Optional[ShipmentOut] = None


class PaymentSimulateRequest(BaseModel):
    order_id: int
    payment_method: Optional[PaymentMethod] = None
    payment_details: Dict[str, Any] = {}
    simulate_fail: bool = False


class TrackingAdvanceRequest(BaseModel):
    next_status: Optional[Literal["label_created", "picked_up", "in_transit", "out_for_delivery", "delivered"]] = None
    location: Optional[str] = None
    description: Optional[str] = None


class ReturnCreateRequest(BaseModel):
    order_item_id: Optional[int] = None
    reason: str = Field(..., min_length=5, max_length=200)
    comments: Optional[str] = Field(default=None, max_length=1000)


class ReturnOut(BaseModel):
    id: int
    order_id: int
    order_item_id: Optional[int] = None
    user_id: int
    reason: str
    comments: Optional[str] = None
    status: str
    refund_amount: float
    refund_status: str
    requested_at: datetime
    resolved_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class AdminReturnDecisionRequest(BaseModel):
    status: Literal["approved", "pickup_scheduled", "received", "refunded", "rejected"]
    refund_status: Optional[Literal["pending", "initiated", "completed", "not_applicable"]] = None
