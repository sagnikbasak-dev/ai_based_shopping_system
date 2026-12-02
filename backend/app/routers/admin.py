from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.models.d1_users import User
from app.models.d2_ai import FraudAndAuditLog
from app.models.d3_catalog import Category, Product
from app.models.d4_orders import Order, OrderItem, ReturnRequest
from app.models.d5_d6_external import PaymentTransaction
from app.schemas.auth import UserSummaryOut
from app.schemas.orders import AdminReturnDecisionRequest, ReturnOut
from app.schemas.users import AdminUserUpdate
from app.services.notifications import log_audit, log_notification

router = APIRouter(prefix="/api/v1/admin", tags=["Admin Management (RBAC)"])


@router.get("/overview")
def admin_platform_overview(
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict:
    """Platform-wide KPIs, category sales analytics, return metrics, and unresolved alerts."""
    users = db.query(User).all()
    products = db.query(Product).all()
    orders = db.query(Order).all()
    returns = db.query(ReturnRequest).all()
    unresolved_alerts = (
        db.query(FraudAndAuditLog)
        .filter(FraudAndAuditLog.is_resolved.is_(False), FraudAndAuditLog.severity.in_(["warning", "alert"]))
        .count()
    )

    valid_orders = [o for o in orders if o.order_status != "cancelled"]
    total_gmv = round(sum(o.total_amount for o in valid_orders), 2)

    categories_by_id = {c.id: c.name for c in db.query(Category).all()}
    prod_cat = {p.id: categories_by_id.get(p.category_id, "Other") for p in products}
    category_sales: dict[str, float] = {}
    for oi in db.query(OrderItem).all():
        if oi.order and oi.order.order_status != "cancelled":
            cat_name = prod_cat.get(oi.product_id, "Other")
            category_sales[cat_name] = round(category_sales.get(cat_name, 0.0) + oi.line_total, 2)

    return {
        "users": {
            "total": len(users),
            "customers": sum(1 for u in users if u.role == "customer"),
            "sellers": sum(1 for u in users if u.role == "seller"),
            "admins": sum(1 for u in users if u.role == "admin"),
        },
        "catalog": {
            "total_products": len(products),
            "active_products": sum(1 for p in products if p.is_active),
            "low_stock_products": sum(1 for p in products if p.is_active and p.stock_quantity <= p.low_stock_threshold),
        },
        "orders": {
            "total_orders": len(orders),
            "active_or_completed_orders": len(valid_orders),
            "total_gmv": total_gmv,
            "open_returns": sum(1 for r in returns if r.status in ("requested", "approved", "pickup_scheduled")),
        },
        "category_sales": category_sales,
        "unresolved_alerts": unresolved_alerts,
    }


@router.get("/users", response_model=List[UserSummaryOut])
def admin_list_users(
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> List[UserSummaryOut]:
    return db.query(User).order_by(User.id.asc()).all()


@router.patch("/users/{user_id}", response_model=UserSummaryOut)
def admin_update_user(
    user_id: int,
    payload: AdminUserUpdate,
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> UserSummaryOut:
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if target.id == admin_user.id and payload.is_active is False:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot deactivate your own admin account")

    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(target, k, v)

    log_audit(
        db,
        user_id=admin_user.id,
        actor_role="admin",
        action="ADMIN_USER_UPDATED",
        resource_type="user",
        resource_id=str(target.id),
        details=updates,
    )
    db.commit()
    db.refresh(target)
    return target


@router.get("/returns", response_model=List[ReturnOut])
def admin_list_returns(
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> List[ReturnOut]:
    return db.query(ReturnRequest).order_by(ReturnRequest.requested_at.desc()).all()


@router.patch("/returns/{return_id}", response_model=ReturnOut)
def admin_process_return(
    return_id: int,
    payload: AdminReturnDecisionRequest,
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> ReturnOut:
    """Approve, reject, or refund a customer return request (SRS 3.2.10)."""
    ret = db.query(ReturnRequest).filter(ReturnRequest.id == return_id).first()
    if not ret:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Return request not found")

    order = db.query(Order).filter(Order.id == ret.order_id).first()
    ret.status = payload.status

    if payload.status == "rejected":
        ret.refund_status = payload.refund_status or "not_applicable"
        ret.resolved_at = datetime.now(timezone.utc)
        if order:
            order.order_status = "delivered"
    elif payload.status == "refunded":
        ret.refund_status = payload.refund_status or "completed"
        ret.resolved_at = datetime.now(timezone.utc)
        if order:
            order.order_status = "returned"
            order.payment_status = "refunded"
            txn = (
                db.query(PaymentTransaction)
                .filter(PaymentTransaction.order_id == order.id)
                .order_by(PaymentTransaction.id.desc())
                .first()
            )
            if txn:
                txn.status = "refunded"
    elif payload.refund_status:
        ret.refund_status = payload.refund_status
    elif payload.status in ("approved", "pickup_scheduled", "received"):
        ret.refund_status = "initiated"

    log_notification(
        db,
        user_id=ret.user_id,
        channel="email",
        event_type="return_update",
        title=f"Return #{ret.id} Status: {ret.status.replace('_', ' ').title()}",
        message=f"Return status updated to '{ret.status}'. Refund status: '{ret.refund_status}' (₹{ret.refund_amount:.2f}).",
        metadata={"return_id": ret.id, "order_id": ret.order_id},
    )
    log_audit(
        db,
        user_id=admin_user.id,
        actor_role="admin",
        action="RETURN_PROCESSED",
        resource_type="return_request",
        resource_id=str(ret.id),
        details={"status": ret.status, "refund_status": ret.refund_status},
    )
    db.commit()
    db.refresh(ret)
    return ret


@router.get("/audit-logs")
def admin_list_audit_logs(
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> list:
    logs = db.query(FraudAndAuditLog).order_by(FraudAndAuditLog.created_at.desc(), FraudAndAuditLog.id.desc()).limit(100).all()
    return [
        {
            "id": log.id,
            "user_id": log.user_id,
            "actor_role": log.actor_role,
            "action": log.action,
            "resource_type": log.resource_type,
            "resource_id": log.resource_id,
            "severity": log.severity,
            "details_json": log.details_json,
            "is_resolved": log.is_resolved,
            "created_at": log.created_at,
        }
        for log in logs
    ]


@router.patch("/audit-logs/{log_id}/resolve")
def admin_resolve_audit_log(
    log_id: int,
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict:
    log = db.query(FraudAndAuditLog).filter(FraudAndAuditLog.id == log_id).first()
    if not log:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audit log not found")
    log.is_resolved = True
    db.commit()
    return {"message": "Audit alert marked resolved", "id": log_id}
