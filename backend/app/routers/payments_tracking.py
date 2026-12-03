from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.models.d1_users import User
from app.models.d2_ai import UserInteraction
from app.models.d3_catalog import Product
from app.models.d4_orders import Cart, CartItem, Order, OrderItem
from app.models.d5_d6_external import DeliveryShipment, PaymentTransaction
from app.schemas.orders import (
    PaymentSimulateRequest,
    PaymentTransactionOut,
    ShipmentOut,
    TrackingAdvanceRequest,
)
from app.services.delivery_partner import advance_shipment_status, create_shipment_for_order
from app.services.notifications import log_audit, log_notification
from app.services.payment_gateway import simulate_gateway_payment

router = APIRouter(prefix="/api/v1", tags=["Payments (D5) & Delivery Tracking (D6)"])


@router.post("/payments/simulate", response_model=PaymentTransactionOut)
def simulate_or_retry_payment(
    payload: PaymentSimulateRequest,
    current_user: User = Depends(require_roles("customer")),
    db: Session = Depends(get_db),
) -> PaymentTransactionOut:
    """Retry or complete payment for an unpaid/failed order via simulated Payment Gateway (D5)."""
    order = db.query(Order).filter(Order.id == payload.order_id, Order.user_id == current_user.id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    if order.payment_status == "paid":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Order is already paid")

    method = payload.payment_method or order.payment_method
    was_cancelled = order.order_status == "cancelled"

    if was_cancelled:
        for oi in order.items:
            product = db.query(Product).filter(Product.id == oi.product_id, Product.is_active.is_(True)).first()
            if not product or product.stock_quantity < oi.quantity:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Insufficient stock to retry order for '{oi.product_title_snapshot}'",
                )

    gw = simulate_gateway_payment(
        method=method,
        amount=order.total_amount,
        payment_details=payload.payment_details,
        simulate_fail=payload.simulate_fail,
    )
    txn = PaymentTransaction(
        order_id=order.id,
        user_id=current_user.id,
        gateway_ref=gw.gateway_ref,
        method=method,
        amount=order.total_amount,
        status=gw.transaction_status,
        masked_instrument=gw.masked_instrument,
        gateway_response_json=gw.raw_response,
    )
    db.add(txn)

    if not gw.success:
        order.payment_status = "failed"
        log_notification(
            db,
            user_id=current_user.id,
            channel="email",
            event_type="payment_status",
            title=f"Payment Retry Failed for {order.order_number}",
            message=gw.message,
            metadata={"order_id": order.id, "gateway_ref": gw.gateway_ref},
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail={"message": gw.message, "gateway_ref": gw.gateway_ref, "payment_status": "failed"},
        )

    order.payment_method = method
    order.payment_status = gw.order_payment_status
    if was_cancelled:
        for oi in order.items:
            product = db.query(Product).filter(Product.id == oi.product_id).first()
            if product:
                product.stock_quantity -= oi.quantity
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
        cart = db.query(Cart).filter(Cart.user_id == current_user.id).first()
        if cart:
            ordered_pids = [oi.product_id for oi in order.items]
            if ordered_pids:
                db.query(CartItem).filter(
                    CartItem.cart_id == cart.id, CartItem.product_id.in_(ordered_pids)
                ).delete(synchronize_session=False)
        order.order_status = "confirmed"
        existing_ship = db.query(DeliveryShipment).filter(DeliveryShipment.order_id == order.id).first()
        if not existing_ship:
            create_shipment_for_order(db, order)

    log_notification(
        db,
        user_id=current_user.id,
        channel="email",
        event_type="payment_status",
        title=f"Payment Received for {order.order_number}",
        message=f"{gw.message}. Reference: {gw.gateway_ref}",
        metadata={"order_id": order.id, "gateway_ref": gw.gateway_ref},
    )
    log_audit(
        db,
        user_id=current_user.id,
        actor_role=current_user.role,
        action="PAYMENT_COMPLETED",
        resource_type="order",
        resource_id=order.order_number,
        details={"gateway_ref": gw.gateway_ref, "method": method},
    )
    db.commit()
    db.refresh(txn)
    return txn


@router.get("/payments/{order_id}", response_model=PaymentTransactionOut)
def get_order_payment(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaymentTransactionOut:
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    if current_user.role != "admin" and order.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    txn = (
        db.query(PaymentTransaction)
        .filter(PaymentTransaction.order_id == order.id)
        .order_by(PaymentTransaction.id.desc())
        .first()
    )
    if not txn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment record not found")
    return txn


@router.get("/tracking/{order_id}", response_model=ShipmentOut)
def get_order_tracking(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ShipmentOut:
    """Real-time D6 delivery partner tracking & timeline events."""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")

    is_seller_for_order = (
        current_user.role == "seller"
        and db.query(OrderItem).filter(OrderItem.order_id == order.id, OrderItem.seller_id == current_user.id).first()
        is not None
    )
    if current_user.role != "admin" and order.user_id != current_user.id and not is_seller_for_order:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    shipment = db.query(DeliveryShipment).filter(DeliveryShipment.order_id == order.id).first()
    if not shipment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tracking not available for this order")
    return shipment


@router.post("/tracking/{order_id}/advance", response_model=ShipmentOut)
def advance_order_tracking(
    order_id: int,
    payload: TrackingAdvanceRequest,
    current_user: User = Depends(require_roles("seller", "admin")),
    db: Session = Depends(get_db),
) -> ShipmentOut:
    """Advance D6 delivery partner status and push live notification to Customer."""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")

    if current_user.role == "seller":
        owns_item = (
            db.query(OrderItem)
            .filter(OrderItem.order_id == order.id, OrderItem.seller_id == current_user.id)
            .first()
        )
        if not owns_item:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not fulfill items in this order")

    shipment = db.query(DeliveryShipment).filter(DeliveryShipment.order_id == order.id).first()
    if not shipment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shipment not found for order")

    try:
        advance_shipment_status(
            db,
            order=order,
            shipment=shipment,
            next_status=payload.next_status,
            location=payload.location,
            description=payload.description,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    log_audit(
        db,
        user_id=current_user.id,
        actor_role=current_user.role,
        action="SHIPMENT_STATUS_UPDATED",
        resource_type="order",
        resource_id=order.order_number,
        details={"shipment_status": shipment.current_status, "order_status": order.order_status},
    )
    db.commit()
    db.refresh(shipment)
    return shipment
