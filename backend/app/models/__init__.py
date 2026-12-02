"""SQLAlchemy ORM models partitioned by DFD Data Stores D1–D6."""

from app.models.d1_users import (
    NotificationLog,
    OTPVerification,
    User,
    UserAddress,
    UserProfile,
)
from app.models.d2_ai import (
    ChatMessage,
    ChatSession,
    DemandForecast,
    FraudAndAuditLog,
    RecommendationLog,
    UserInteraction,
)
from app.models.d3_catalog import Category, Product, ProductOffer, ProductReview
from app.models.d4_orders import (
    Cart,
    CartItem,
    Order,
    OrderItem,
    ReturnRequest,
    WishlistItem,
)
from app.models.d5_d6_external import (
    DeliveryShipment,
    DeliveryTrackingEvent,
    PaymentTransaction,
)

__all__ = [
    "User",
    "UserProfile",
    "UserAddress",
    "OTPVerification",
    "NotificationLog",
    "Category",
    "Product",
    "ProductOffer",
    "ProductReview",
    "Cart",
    "CartItem",
    "WishlistItem",
    "Order",
    "OrderItem",
    "ReturnRequest",
    "PaymentTransaction",
    "DeliveryShipment",
    "DeliveryTrackingEvent",
    "UserInteraction",
    "RecommendationLog",
    "ChatSession",
    "ChatMessage",
    "DemandForecast",
    "FraudAndAuditLog",
]
