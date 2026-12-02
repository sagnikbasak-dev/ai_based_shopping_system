from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class CategoryOut(BaseModel):
    id: int
    name: str
    slug: str
    description: Optional[str] = None
    icon_name: str
    display_order: int

    model_config = {"from_attributes": True}


class OfferOut(BaseModel):
    id: int
    product_id: Optional[int] = None
    category_id: Optional[int] = None
    title: str
    promo_code: Optional[str] = None
    discount_type: str
    discount_value: float
    min_order_amount: float
    is_personalized: bool
    is_active: bool
    starts_at: datetime
    ends_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class OfferCreate(BaseModel):
    product_id: Optional[int] = None
    category_id: Optional[int] = None
    title: str = Field(..., min_length=3, max_length=150)
    promo_code: Optional[str] = Field(default=None, min_length=3, max_length=40)
    discount_type: Literal["percent", "flat"] = "percent"
    discount_value: float = Field(..., gt=0)
    min_order_amount: float = Field(default=0.0, ge=0)
    is_personalized: bool = False
    ends_at: Optional[datetime] = None


class ReviewOut(BaseModel):
    id: int
    product_id: int
    user_id: int
    rating: int
    title: str
    comment: str
    is_verified_purchase: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ReviewCreate(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    title: str = Field(..., min_length=2, max_length=150)
    comment: str = Field(..., min_length=3, max_length=2000)


class ProductOut(BaseModel):
    id: int
    seller_id: int
    category_id: int
    category_name: Optional[str] = None
    sku: str
    title: str
    slug: str
    brand: str
    short_description: str
    description: str
    mrp: float
    price: float
    tax_rate_percent: float
    stock_quantity: int
    low_stock_threshold: int
    is_returnable: bool
    return_window_days: int
    specifications_json: Dict[str, Any] = {}
    tags_json: List[str] = []
    image_url: str
    gallery_urls_json: List[str] = []
    avg_rating: float
    review_count: int
    is_active: bool

    model_config = {"from_attributes": True}


class ProductDetailOut(ProductOut):
    offers: List[OfferOut] = []
    reviews: List[ReviewOut] = []


class ProductCreate(BaseModel):
    category_id: int
    sku: str = Field(..., min_length=3, max_length=64)
    title: str = Field(..., min_length=3, max_length=200)
    brand: str = Field(..., min_length=1, max_length=100)
    short_description: str = Field(..., min_length=5, max_length=350)
    description: str = Field(..., min_length=5)
    mrp: float = Field(..., gt=0)
    price: float = Field(..., gt=0)
    tax_rate_percent: float = Field(default=18.0, ge=0, le=50)
    stock_quantity: int = Field(default=0, ge=0)
    low_stock_threshold: int = Field(default=10, ge=0)
    is_returnable: bool = True
    return_window_days: int = Field(default=7, ge=0, le=90)
    specifications_json: Dict[str, Any] = {}
    tags_json: List[str] = []
    image_url: str = Field(default="https://placehold.co/600x400/1e293b/f8fafc?text=Product")
    gallery_urls_json: List[str] = []


class ProductUpdate(BaseModel):
    category_id: Optional[int] = None
    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    brand: Optional[str] = Field(default=None, min_length=1, max_length=100)
    short_description: Optional[str] = Field(default=None, min_length=5, max_length=350)
    description: Optional[str] = Field(default=None, min_length=5)
    mrp: Optional[float] = Field(default=None, gt=0)
    price: Optional[float] = Field(default=None, gt=0)
    tax_rate_percent: Optional[float] = Field(default=None, ge=0, le=50)
    stock_quantity: Optional[int] = Field(default=None, ge=0)
    low_stock_threshold: Optional[int] = Field(default=None, ge=0)
    is_returnable: Optional[bool] = None
    return_window_days: Optional[int] = Field(default=None, ge=0, le=90)
    specifications_json: Optional[Dict[str, Any]] = None
    tags_json: Optional[List[str]] = None
    image_url: Optional[str] = None
    is_active: Optional[bool] = None


class ProductCompareResponse(BaseModel):
    products: List[ProductOut]
    spec_keys: List[str]
    differences_only_keys: List[str] = []
    best_price_product_id: Optional[int] = None
    highest_rated_product_id: Optional[int] = None
    best_value_product_id: Optional[int] = None
    savings_by_product_id: Dict[int, float] = {}
    summary: str = ""
