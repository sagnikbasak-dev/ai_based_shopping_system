from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models import (
    Cart,
    CartItem,
    Category,
    ChatMessage,
    ChatSession,
    DeliveryShipment,
    DeliveryTrackingEvent,
    DemandForecast,
    FraudAndAuditLog,
    NotificationLog,
    Order,
    OrderItem,
    OTPVerification,
    PaymentTransaction,
    Product,
    ProductOffer,
    ProductReview,
    RecommendationLog,
    ReturnRequest,
    User,
    UserAddress,
    UserInteraction,
    UserProfile,
    WishlistItem,
)
from app.schemas.common import HealthResponse, SchemaSummaryResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    """Verify API liveness and SQLite database connectivity."""
    settings = get_settings()
    db.execute(text("SELECT 1"))
    return HealthResponse(
        status="ok",
        app_name=settings.APP_NAME,
        environment=settings.APP_ENV,
        database_connected=True,
    )


@router.get("/api/v1/system/schema-summary", response_model=SchemaSummaryResponse, tags=["System"])
def schema_summary(db: Session = Depends(get_db)) -> SchemaSummaryResponse:
    """Return live row counts grouped by DFD Data Stores D1–D6."""
    settings = get_settings()
    data_stores = {
        "D1_User_Database": {
            "users": db.query(User).count(),
            "user_profiles": db.query(UserProfile).count(),
            "user_addresses": db.query(UserAddress).count(),
            "otp_verifications": db.query(OTPVerification).count(),
            "notification_logs": db.query(NotificationLog).count(),
        },
        "D2_AI_Recommendation_Store": {
            "user_interactions": db.query(UserInteraction).count(),
            "recommendation_logs": db.query(RecommendationLog).count(),
            "chat_sessions": db.query(ChatSession).count(),
            "chat_messages": db.query(ChatMessage).count(),
            "demand_forecasts": db.query(DemandForecast).count(),
            "fraud_and_audit_logs": db.query(FraudAndAuditLog).count(),
        },
        "D3_Product_Database": {
            "categories": db.query(Category).count(),
            "products": db.query(Product).count(),
            "product_offers": db.query(ProductOffer).count(),
            "product_reviews": db.query(ProductReview).count(),
        },
        "D4_Order_Database": {
            "carts": db.query(Cart).count(),
            "cart_items": db.query(CartItem).count(),
            "wishlist_items": db.query(WishlistItem).count(),
            "orders": db.query(Order).count(),
            "order_items": db.query(OrderItem).count(),
            "return_requests": db.query(ReturnRequest).count(),
        },
        "D5_Payment_Gateway": {
            "payment_transactions": db.query(PaymentTransaction).count(),
        },
        "D6_Delivery_Partner": {
            "delivery_shipments": db.query(DeliveryShipment).count(),
            "delivery_tracking_events": db.query(DeliveryTrackingEvent).count(),
        },
    }
    total_tables = sum(len(tables) for tables in data_stores.values())
    return SchemaSummaryResponse(
        database_url=settings.DATABASE_URL,
        data_stores=data_stores,
        total_tables=total_tables,
    )
