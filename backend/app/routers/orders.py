import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.core.utils import ensure_utc
from app.models.d1_users import User, UserAddress
from app.models.d2_ai import UserInteraction
from app.models.d3_catalog import Product, ProductOffer
from app.models.d4_orders import Cart, CartItem, Order, OrderItem, ReturnRequest
from app.models.d5_d6_external import DeliveryShipment, PaymentTransaction
from app.schemas.orders import (
    CheckoutRequest,
    CheckoutResponse,
    OrderOut,
    PaymentTransactionOut,
    ReturnCreateRequest,
    ReturnOut,
    ShipmentOut,
)
from app.services.delivery_partner import create_shipment_for_order
from app.services.notifications import log_audit, log_notification
from app.services.payment_gateway import simulate_gateway_payment

router = APIRouter(prefix="/api/v1", tags=["Checkout, Orders & Returns (D4 / DFD 4.0)"])


def _resolve_shipping_address(db: Session, user: User, payload: CheckoutRequest) -> dict:
    if payload.shipping_address is not None:
        return payload.shipping_address.model_dump()
    if payload.address_id is not None:
        addr = (
            db.query(UserAddress)
            .filter(UserAddress.id == payload.address_id, UserAddress.user_id == user.id)
            .first()
        )
        if not addr:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shipping address not found")
        return {
            "recipient_name": addr.recipient_name,
            "phone": addr.phone,
            "line1": addr.line1,
            "line2": addr.line2,
            "city": addr.city,
            "state": addr.state,
            "postal_code": addr.postal_code,
            "country": addr.country,
        }
    default_addr = (
        db.query(UserAddress)
        .filter(UserAddress.user_id == user.id)
        .order_by(UserAddress.is_default.desc(), UserAddress.id.asc())
        .first()
    )
    if not default_addr:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Shipping address is required for checkout",
        )
    return {
        "recipient_name": default_addr.recipient_name,
        "phone": default_addr.phone,
        "line1": default_addr.line1,
        "line2": default_addr.line2,
        "city": default_addr.city,
        "state": default_addr.state,
        "postal_code": default_addr.postal_code,
        "country": default_addr.country,
    }


def _compute_promo_discount(
    db: Session,
    promo_code: Optional[str],
    line_pairs: list,
    subtotal: float,
) -> tuple[float, Optional[str]]:
    if not promo_code:
        return 0.0, None
    code = promo_code.strip().upper()
    offer = (
        db.query(ProductOffer)
        .filter(ProductOffer.promo_code == code, ProductOffer.is_active.is_(True))
        .first()
    )
    if not offer:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid promo code '{code}'")
    now = datetime.now(timezone.utc)
    if offer.ends_at and ensure_utc(offer.ends_at) < now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Promo code '{code}' has expired")

    eligible_amount = 0.0
    for product, qty in line_pairs:
        if offer.product_id and product.id != offer.product_id:
            continue
        if offer.category_id and product.category_id != offer.category_id:
            continue
        eligible_amount += product.price * qty

    if eligible_amount <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Promo code '{code}' does not apply to items in your cart",
        )
    if subtotal < offer.min_order_amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Minimum order amount ₹{offer.min_order_amount:.2f} required for '{code}'",
        )

    if offer.discount_type == "percent":
        discount = round(eligible_amount * (offer.discount_value / 100.0), 2)
    else:
        discount = round(min(offer.discount_value, eligible_amount), 2)
    return discount, code


@router.post("/orders/checkout", response_model=CheckoutResponse, status_code=status.HTTP_201_CREATED)
def checkout_order(
    payload: CheckoutRequest,
    current_user: User = Depends(require_roles("customer")),
    db: Session = Depends(get_db),
) -> CheckoutResponse:
    """Validate cart & stock, compute totals, run simulated Payment Gateway (D5), and dispatch Shipment (D6)."""
    cart = db.query(Cart).filter(Cart.user_id == current_user.id).first()
    if not cart or not cart.items:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Your cart is empty")

    shipping_addr = _resolve_shipping_address(db, current_user, payload)

    line_pairs = []
    for ci in cart.items:
        product = db.query(Product).filter(Product.id == ci.product_id, Product.is_active.is_(True)).first()
        if not product:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Product ID {ci.product_id} is no longer available",
            )
        if ci.quantity <= 0 or product.stock_quantity < ci.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient stock for '{product.title}' (available: {product.stock_quantity})",
            )
        line_pairs.append((product, ci.quantity))

    subtotal = round(sum(p.price * q for p, q in line_pairs), 2)
    discount_amount, applied_code = _compute_promo_discount(db, payload.promo_code, line_pairs, subtotal)

    discount_ratio = (discount_amount / subtotal) if subtotal > 0 else 0.0
    tax_amount = round(
        sum((p.price * q * (1.0 - discount_ratio)) * (p.tax_rate_percent / 100.0) for p, q in line_pairs),
        2,
    )
    shipping_fee = 0.0 if subtotal >= 999.0 else 49.0
    total_amount = round(subtotal - discount_amount + tax_amount + shipping_fee, 2)

    order_num = f"ORD-{datetime.now(timezone.utc).year}-{uuid.uuid4().hex[:6].upper()}"
    order = Order(
        order_number=order_num,
        user_id=current_user.id,
        shipping_address_json=shipping_addr,
        subtotal=subtotal,
        discount_amount=discount_amount,
        tax_amount=tax_amount,
        shipping_fee=shipping_fee,
        total_amount=total_amount,
        applied_promo_code=applied_code,
        payment_method=payload.payment_method,
        payment_status="pending",
        order_status="placed",
    )
    db.add(order)
    db.flush()

    for product, qty in line_pairs:
        db.add(
            OrderItem(
                order_id=order.id,
                product_id=product.id,
                seller_id=product.seller_id,
                product_title_snapshot=product.title,
                unit_price=product.price,
                tax_rate_percent=product.tax_rate_percent,
                quantity=qty,
                line_total=round(product.price * qty, 2),
            )
        )

    gw = simulate_gateway_payment(
        method=payload.payment_method,
        amount=total_amount,
        payment_details=payload.payment_details,
        simulate_fail=payload.simulate_fail,
    )
    txn = PaymentTransaction(
        order_id=order.id,
        user_id=current_user.id,
        gateway_ref=gw.gateway_ref,
        method=payload.payment_method,
        amount=total_amount,
        status=gw.transaction_status,
        masked_instrument=gw.masked_instrument,
        gateway_response_json=gw.raw_response,
    )
    db.add(txn)

    if not gw.success:
        order.payment_status = "failed"
        order.order_status = "cancelled"
        log_notification(
            db,
            user_id=current_user.id,
            channel="email",
            event_type="payment_status",
            title=f"Payment Failed for {order.order_number}",
            message=f"{gw.message}. Reference: {gw.gateway_ref}. You can retry payment anytime.",
            metadata={"order_id": order.id, "gateway_ref": gw.gateway_ref},
        )
        log_audit(
            db,
            user_id=current_user.id,
            actor_role=current_user.role,
            action="PAYMENT_FAILED",
            resource_type="order",
            resource_id=order.order_number,
            severity="warning",
            details={"method": payload.payment_method, "reason": gw.message},
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail={
                "message": gw.message,
                "order_id": order.id,
                "order_number": order.order_number,
                "gateway_ref": gw.gateway_ref,
                "payment_status": "failed",
            },
        )

    # Payment succeeded: deduct stock, clear cart, dispatch D6 shipment, log interactions & notifications
    order.payment_status = gw.order_payment_status
    order.order_status = "confirmed"

    for product, qty in line_pairs:
        product.stock_quantity -= qty
        if product.stock_quantity <= product.low_stock_threshold:
            log_notification(
                db,
                user_id=product.seller_id,
                channel="push",
                event_type="low_stock_alert",
                title=f"Low Stock Alert: {product.title}",
                message=f"Stock dropped to {product.stock_quantity} after order {order.order_number}.",
                metadata={"product_id": product.id, "stock": product.stock_quantity},
            )
        if current_user.personalization_consent:
            db.add(
                UserInteraction(
                    user_id=current_user.id,
                    product_id=product.id,
                    event_type="purchase",
                    weight=5.0,
                )
            )

    db.query(CartItem).filter(CartItem.cart_id == cart.id).delete()
    shipment = create_shipment_for_order(db, order)

    log_notification(
        db,
        user_id=current_user.id,
        channel="email",
        event_type="order_placed",
        title=f"Order {order.order_number} Confirmed",
        message=f"Total ₹{total_amount:.2f} via {payload.payment_method.upper()} ({gw.gateway_ref}). Tracking: {shipment.tracking_number}.",
        metadata={"order_id": order.id, "gateway_ref": gw.gateway_ref, "tracking_number": shipment.tracking_number},
    )
    log_audit(
        db,
        user_id=current_user.id,
        actor_role=current_user.role,
        action="ORDER_PLACED",
        resource_type="order",
        resource_id=order.order_number,
        details={"total_amount": total_amount, "payment_method": payload.payment_method},
    )

    db.commit()
    db.refresh(order)
    db.refresh(txn)
    db.refresh(shipment)
    return CheckoutResponse(
        message=gw.message,
        order=OrderOut.model_validate(order),
        payment=PaymentTransactionOut.model_validate(txn),
        shipment=ShipmentOut.model_validate(shipment),
    )


@router.get("/orders", response_model=List[OrderOut])
def list_my_orders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[OrderOut]:
    query = db.query(Order)
    if current_user.role != "admin":
        query = query.filter(Order.user_id == current_user.id)
    return query.order_by(Order.created_at.desc(), Order.id.desc()).all()


@router.get("/orders/{order_id}", response_model=OrderOut)
def get_order_detail(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderOut:
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    if current_user.role != "admin" and order.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return order


@router.post("/orders/{order_id}/returns", response_model=ReturnOut, status_code=status.HTTP_201_CREATED)
def request_return(
    order_id: int,
    payload: ReturnCreateRequest,
    current_user: User = Depends(require_roles("customer")),
    db: Session = Depends(get_db),
) -> ReturnOut:
    """Validate return eligibility & return window and submit a return/refund request (SRS 3.2.10)."""
    order = db.query(Order).filter(Order.id == order_id, Order.user_id == current_user.id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    if order.order_status != "delivered":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only delivered orders can be returned (current status: {order.order_status})",
        )

    existing_return = (
        db.query(ReturnRequest)
        .filter(
            ReturnRequest.order_id == order.id,
            ReturnRequest.order_item_id == payload.order_item_id,
            ReturnRequest.status != "rejected",
        )
        .first()
    )
    if existing_return:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A return request already exists")

    shipment = db.query(DeliveryShipment).filter(DeliveryShipment.order_id == order.id).first()
    delivered_at = shipment.estimated_delivery if (shipment and shipment.estimated_delivery) else order.updated_at
    days_since_delivery = max(0, (datetime.now(timezone.utc) - ensure_utc(delivered_at)).days)

    target_items: List[OrderItem]
    if payload.order_item_id is not None:
        item = (
            db.query(OrderItem)
            .filter(OrderItem.id == payload.order_item_id, OrderItem.order_id == order.id)
            .first()
        )
        if not item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order item not found")
        target_items = [item]
    else:
        target_items = order.items

    refund_amount = 0.0
    eligible_count = 0
    for oi in target_items:
        product = db.query(Product).filter(Product.id == oi.product_id).first()
        if not product:
            continue
        if not product.is_returnable:
            if payload.order_item_id is not None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"'{product.title}' is non-returnable",
                )
            continue
        if days_since_delivery > product.return_window_days:
            if payload.order_item_id is not None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Return window ({product.return_window_days} days) has expired",
                )
            continue
        eligible_count += 1
        refund_amount += oi.line_total * (1.0 + oi.tax_rate_percent / 100.0)

    if eligible_count == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No items in this order are eligible for return or return window has expired",
        )

    refund_amount = round(min(refund_amount, order.total_amount), 2)
    ret = ReturnRequest(
        order_id=order.id,
        order_item_id=payload.order_item_id,
        user_id=current_user.id,
        reason=payload.reason.strip(),
        comments=payload.comments.strip() if payload.comments else None,
        status="requested",
        refund_amount=refund_amount,
        refund_status="pending",
    )
    db.add(ret)
    order.order_status = "return_requested"

    log_notification(
        db,
        user_id=current_user.id,
        channel="email",
        event_type="return_update",
        title=f"Return Requested for {order.order_number}",
        message=f"Return request submitted (estimated refund ₹{refund_amount:.2f}).",
        metadata={"order_id": order.id, "refund_amount": refund_amount},
    )
    log_audit(
        db,
        user_id=current_user.id,
        actor_role=current_user.role,
        action="RETURN_REQUESTED",
        resource_type="order",
        resource_id=order.order_number,
        details={"reason": ret.reason, "refund_amount": refund_amount},
    )
    db.commit()
    db.refresh(ret)
    return ret


@router.get("/returns", response_model=List[ReturnOut])
def list_my_returns(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ReturnOut]:
    query = db.query(ReturnRequest)
    if current_user.role != "admin":
        query = query.filter(ReturnRequest.user_id == current_user.id)
    return query.order_by(ReturnRequest.requested_at.desc(), ReturnRequest.id.desc()).all()
