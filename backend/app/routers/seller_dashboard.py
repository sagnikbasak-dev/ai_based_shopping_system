from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.models.d1_users import User
from app.models.d3_catalog import Product
from app.models.d4_orders import Order, OrderItem
from app.services.ai.demand import compute_seller_demand_forecasts

router = APIRouter(prefix="/api/v1/seller", tags=["Seller Insights & Demand AI (D2 / D3)"])


@router.get("/dashboard")
def get_seller_dashboard(
    current_user: User = Depends(require_roles("seller", "admin")),
    db: Session = Depends(get_db),
) -> dict:
    """Seller KPIs, low-stock inventory alerts, and AI demand forecasts."""
    is_admin = current_user.role == "admin"

    prod_query = db.query(Product)
    if not is_admin:
        prod_query = prod_query.filter(Product.seller_id == current_user.id)
    seller_products = prod_query.all()

    item_query = db.query(OrderItem).join(Order, OrderItem.order_id == Order.id)
    if not is_admin:
        item_query = item_query.filter(OrderItem.seller_id == current_user.id)
    order_items = [oi for oi in item_query.all() if oi.order.order_status != "cancelled"]

    total_revenue = round(sum(oi.line_total for oi in order_items), 2)
    total_units_sold = sum(oi.quantity for oi in order_items)
    distinct_orders = len({oi.order_id for oi in order_items})

    low_stock_alerts = [
        {
            "product_id": p.id,
            "sku": p.sku,
            "title": p.title,
            "stock_quantity": p.stock_quantity,
            "low_stock_threshold": p.low_stock_threshold,
            "status": "out_of_stock" if p.stock_quantity == 0 else "low_stock",
        }
        for p in seller_products
        if p.is_active and p.stock_quantity <= p.low_stock_threshold
    ]

    demand_forecasts = compute_seller_demand_forecasts(
        db,
        seller_id=current_user.id,
        is_admin=is_admin,
    )

    return {
        "seller_id": current_user.id,
        "store_name": current_user.profile.store_name if current_user.profile else current_user.full_name,
        "kpis": {
            "active_products": sum(1 for p in seller_products if p.is_active),
            "total_orders": distinct_orders,
            "total_units_sold": total_units_sold,
            "total_revenue": total_revenue,
            "low_stock_count": len(low_stock_alerts),
        },
        "low_stock_alerts": low_stock_alerts,
        "demand_forecasts": demand_forecasts,
    }
