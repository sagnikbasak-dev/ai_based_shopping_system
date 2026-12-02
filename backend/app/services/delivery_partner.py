import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models.d4_orders import Order
from app.models.d5_d6_external import DeliveryShipment, DeliveryTrackingEvent, PaymentTransaction
from app.services.notifications import log_notification

SHIPMENT_PIPELINE = [
    "label_created",
    "picked_up",
    "in_transit",
    "out_for_delivery",
    "delivered",
]

SHIPMENT_TO_ORDER_STATUS = {
    "label_created": "confirmed",
    "picked_up": "packed",
    "in_transit": "shipped",
    "out_for_delivery": "out_for_delivery",
    "delivered": "delivered",
}

DEFAULT_EVENT_TEXT = {
    "label_created": "Shipment label generated and order handed to warehouse.",
    "picked_up": "Courier partner picked up package from seller hub.",
    "in_transit": "Package is in transit through regional sortation center.",
    "out_for_delivery": "Delivery executive is out for delivery to your address.",
    "delivered": "Package delivered successfully.",
}


def create_shipment_for_order(db: Session, order: Order) -> DeliveryShipment:
    """Create initial D6 shipment and tracking milestone when order is confirmed."""
    city = str((order.shipping_address_json or {}).get("city") or "Kolkata")
    city_code = "".join(ch for ch in city.upper() if ch.isalpha())[:3] or "IND"
    tracking_no = f"SSE-{city_code}-{uuid.uuid4().hex[:6].upper()}"
    eta = datetime.now(timezone.utc) + timedelta(days=3)

    shipment = DeliveryShipment(
        order_id=order.id,
        partner_name="SwiftShip Express",
        tracking_number=tracking_no,
        current_status="label_created",
        current_hub=f"{city} Fulfillment Hub",
        estimated_delivery=eta,
    )
    db.add(shipment)
    db.flush()

    db.add(
        DeliveryTrackingEvent(
            shipment_id=shipment.id,
            status="label_created",
            location=f"{city} Fulfillment Hub",
            description=DEFAULT_EVENT_TEXT["label_created"],
        )
    )
    order.expected_delivery_date = eta
    return shipment


def advance_shipment_status(
    db: Session,
    *,
    order: Order,
    shipment: DeliveryShipment,
    next_status: Optional[str] = None,
    location: Optional[str] = None,
    description: Optional[str] = None,
) -> DeliveryShipment:
    """Advance D6 delivery milestone and synchronize Order & COD Payment state."""
    if next_status is None:
        if shipment.current_status not in SHIPMENT_PIPELINE:
            raise ValueError(f"Cannot auto-advance from status '{shipment.current_status}'")
        idx = SHIPMENT_PIPELINE.index(shipment.current_status)
        if idx >= len(SHIPMENT_PIPELINE) - 1:
            raise ValueError("Shipment is already delivered")
        target_status = SHIPMENT_PIPELINE[idx + 1]
    else:
        if next_status not in SHIPMENT_PIPELINE:
            raise ValueError(f"Invalid shipment status '{next_status}'")
        target_status = next_status

    city = str((order.shipping_address_json or {}).get("city") or "Destination Hub")
    hub_location = location.strip() if location else f"{city} Regional Hub"
    event_desc = description.strip() if description else DEFAULT_EVENT_TEXT[target_status]

    shipment.current_status = target_status
    shipment.current_hub = hub_location
    if target_status == "delivered":
        shipment.estimated_delivery = datetime.now(timezone.utc)
        order.expected_delivery_date = shipment.estimated_delivery

    order.order_status = SHIPMENT_TO_ORDER_STATUS[target_status]

    if target_status == "delivered" and order.payment_method == "cod" and order.payment_status != "paid":
        order.payment_status = "paid"
        txn = (
            db.query(PaymentTransaction)
            .filter(PaymentTransaction.order_id == order.id)
            .order_by(PaymentTransaction.id.desc())
            .first()
        )
        if txn:
            txn.status = "captured"

    db.add(
        DeliveryTrackingEvent(
            shipment_id=shipment.id,
            status=target_status,
            location=hub_location,
            description=event_desc,
        )
    )

    log_notification(
        db,
        user_id=order.user_id,
        channel="sms",
        event_type="delivery_update",
        title=f"Order {order.order_number}: {target_status.replace('_', ' ').title()}",
        message=f"{event_desc} (Tracking: {shipment.tracking_number})",
        metadata={"order_id": order.id, "tracking_number": shipment.tracking_number, "status": target_status},
    )
    return shipment
