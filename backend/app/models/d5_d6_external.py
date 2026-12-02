from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class PaymentTransaction(Base):
    """D5: Simulated Payment Gateway transactions (DFD 5.0)."""

    __tablename__ = "payment_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    gateway_ref: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    method: Mapped[str] = mapped_column(String(30), nullable=False)  # upi | card | net_banking | cod | wallet
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="INR")
    status: Mapped[str] = mapped_column(String(30), default="initiated")
    masked_instrument: Mapped[str] = mapped_column(String(80), nullable=False)
    gateway_response_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class DeliveryShipment(Base):
    """D6: Simulated Delivery Partner shipment state (DFD 6.0)."""

    __tablename__ = "delivery_shipments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), unique=True, nullable=False)
    partner_name: Mapped[str] = mapped_column(String(80), default="SwiftShip Express")
    tracking_number: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    current_status: Mapped[str] = mapped_column(String(40), default="label_created")
    current_hub: Mapped[str] = mapped_column(String(120), default="Kolkata Fulfillment Hub")
    estimated_delivery: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    events: Mapped[List["DeliveryTrackingEvent"]] = relationship(
        back_populates="shipment", cascade="all, delete-orphan", order_by="DeliveryTrackingEvent.event_time"
    )


class DeliveryTrackingEvent(Base):
    """D6: Real-time delivery milestone timeline events (SRS 3.2.9)."""

    __tablename__ = "delivery_tracking_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    shipment_id: Mapped[int] = mapped_column(
        ForeignKey("delivery_shipments.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    location: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    shipment: Mapped["DeliveryShipment"] = relationship(back_populates="events")
