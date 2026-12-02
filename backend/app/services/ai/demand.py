from datetime import datetime, timezone
from typing import List

from sqlalchemy.orm import Session

from app.models.d2_ai import DemandForecast, UserInteraction
from app.models.d3_catalog import Product
from app.models.d4_orders import OrderItem


def compute_seller_demand_forecasts(db: Session, *, seller_id: int, is_admin: bool = False) -> List[dict]:
    """Compute live 30-day demand predictions and low-stock/stockout alerts for Seller products."""
    query = db.query(Product).filter(Product.is_active.is_(True))
    if not is_admin:
        query = query.filter(Product.seller_id == seller_id)
    products = query.all()

    forecasts_out: List[dict] = []
    for prod in products:
        sales_units = sum(
            row.quantity
            for row in db.query(OrderItem).filter(OrderItem.product_id == prod.id).all()
        )
        interaction_score = sum(
            row.weight
            for row in db.query(UserInteraction).filter(UserInteraction.product_id == prod.id).all()
        )

        # Heuristic projection combining historical sales, interaction velocity & rating
        projected = max(
            5,
            int(round(sales_units * 4 + interaction_score * 1.8 + prod.avg_rating * 2.5)),
        )
        confidence = round(min(0.95, 0.65 + min(sales_units + interaction_score, 20) * 0.015), 2)

        if prod.stock_quantity == 0 or (prod.stock_quantity <= prod.low_stock_threshold and projected > prod.stock_quantity * 2):
            alert_level = "stockout_risk"
            restock_recommended = True
            explanation = (
                f"Stock ({prod.stock_quantity}) is critical against 30-day projected demand ({projected} units)."
            )
        elif prod.stock_quantity <= prod.low_stock_threshold:
            alert_level = "low_stock"
            restock_recommended = True
            explanation = (
                f"Stock ({prod.stock_quantity}) is at or below threshold ({prod.low_stock_threshold})."
            )
        elif projected > prod.stock_quantity:
            alert_level = "surge_expected"
            restock_recommended = True
            explanation = (
                f"Rising demand signals ({projected} projected units) may exceed current stock ({prod.stock_quantity})."
            )
        else:
            alert_level = "normal"
            restock_recommended = False
            explanation = (
                f"Healthy inventory ({prod.stock_quantity} units) covers projected 30-day demand ({projected} units)."
            )

        existing = db.query(DemandForecast).filter(DemandForecast.product_id == prod.id).first()
        if existing:
            existing.predicted_units = projected
            existing.confidence_score = confidence
            existing.restock_recommended = restock_recommended
            existing.alert_level = alert_level
            existing.explanation = explanation
            existing.generated_at = datetime.now(timezone.utc)
        else:
            db.add(
                DemandForecast(
                    product_id=prod.id,
                    seller_id=prod.seller_id,
                    forecast_period="Next 30 Days",
                    predicted_units=projected,
                    confidence_score=confidence,
                    restock_recommended=restock_recommended,
                    alert_level=alert_level,
                    explanation=explanation,
                )
            )

        forecasts_out.append(
            {
                "product_id": prod.id,
                "sku": prod.sku,
                "title": prod.title,
                "current_stock": prod.stock_quantity,
                "low_stock_threshold": prod.low_stock_threshold,
                "forecast_period": "Next 30 Days",
                "predicted_units": projected,
                "confidence_score": confidence,
                "restock_recommended": restock_recommended,
                "alert_level": alert_level,
                "explanation": explanation,
            }
        )

    db.commit()
    priority = {"stockout_risk": 0, "low_stock": 1, "surge_expected": 2, "normal": 3}
    forecasts_out.sort(key=lambda item: (priority.get(item["alert_level"], 9), -item["predicted_units"]))
    return forecasts_out
