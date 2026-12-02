from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class CartItemAdd(BaseModel):
    product_id: int
    quantity: int = Field(default=1, ge=1, le=99)


class CartItemUpdate(BaseModel):
    quantity: int = Field(..., ge=1, le=99)


class CartItemOut(BaseModel):
    id: int
    product_id: int
    sku: str
    title: str
    brand: str
    image_url: str
    unit_price: float
    tax_rate_percent: float
    quantity: int
    stock_quantity: int
    is_available: bool
    stock_warning: Optional[str] = None
    line_subtotal: float


class CartOut(BaseModel):
    cart_id: int
    items: List[CartItemOut]
    item_count: int
    subtotal: float
    estimated_tax: float
    shipping_fee: float
    estimated_total: float
    has_stock_issues: bool


class WishlistItemOut(BaseModel):
    id: int
    product_id: int
    title: str
    brand: str
    price: float
    mrp: float
    stock_quantity: int
    image_url: str
    avg_rating: float
    created_at: datetime
