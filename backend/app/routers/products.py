from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_optional_current_user, require_roles
from app.core.utils import ensure_utc, slugify
from app.models.d1_users import User
from app.models.d2_ai import UserInteraction
from app.models.d3_catalog import Category, Product, ProductOffer, ProductReview
from app.models.d4_orders import Order, OrderItem
from app.schemas.products import (
    CategoryOut,
    OfferCreate,
    OfferOut,
    ProductCompareResponse,
    ProductCreate,
    ProductDetailOut,
    ProductOut,
    ProductUpdate,
    ReviewCreate,
    ReviewOut,
)
from app.services.notifications import log_audit, log_notification

router = APIRouter(prefix="/api/v1", tags=["Products & Inventory (D3 / DFD 2.0)"])


def _serialize_product(product: Product) -> ProductOut:
    return ProductOut(
        id=product.id,
        seller_id=product.seller_id,
        category_id=product.category_id,
        category_name=product.category.name if product.category else None,
        sku=product.sku,
        title=product.title,
        slug=product.slug,
        brand=product.brand,
        short_description=product.short_description,
        description=product.description,
        mrp=product.mrp,
        price=product.price,
        tax_rate_percent=product.tax_rate_percent,
        stock_quantity=product.stock_quantity,
        low_stock_threshold=product.low_stock_threshold,
        is_returnable=product.is_returnable,
        return_window_days=product.return_window_days,
        specifications_json=product.specifications_json or {},
        tags_json=product.tags_json or [],
        image_url=product.image_url,
        gallery_urls_json=product.gallery_urls_json or [],
        avg_rating=product.avg_rating,
        review_count=product.review_count,
        is_active=product.is_active,
    )


def _get_product_for_seller_or_admin(db: Session, product_id: int, actor: User) -> Product:
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    if actor.role != "admin" and product.seller_id != actor.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only manage your own products")
    return product


@router.get("/categories", response_model=List[CategoryOut])
def list_categories(db: Session = Depends(get_db)) -> List[CategoryOut]:
    return db.query(Category).order_by(Category.display_order.asc(), Category.id.asc()).all()


@router.get("/offers", response_model=List[OfferOut])
def list_active_offers(db: Session = Depends(get_db)) -> List[OfferOut]:
    now = datetime.now(timezone.utc)
    offers = db.query(ProductOffer).filter(ProductOffer.is_active.is_(True)).all()
    return [o for o in offers if o.ends_at is None or ensure_utc(o.ends_at) >= now]


@router.get("/products", response_model=List[ProductOut])
def list_products(
    category: Optional[str] = Query(default=None, description="Category slug or ID"),
    q: Optional[str] = Query(default=None, description="Keyword filter"),
    min_price: Optional[float] = Query(default=None, ge=0),
    max_price: Optional[float] = Query(default=None, ge=0),
    min_rating: Optional[float] = Query(default=None, ge=0, le=5),
    in_stock: bool = Query(default=False),
    sort: str = Query(default="featured", pattern="^(featured|price_asc|price_desc|rating_desc|newest)$"),
    db: Session = Depends(get_db),
) -> List[ProductOut]:
    query = db.query(Product).filter(Product.is_active.is_(True))

    if category:
        if category.isdigit():
            query = query.filter(Product.category_id == int(category))
        else:
            cat = db.query(Category).filter(Category.slug == category.lower()).first()
            if not cat:
                return []
            query = query.filter(Product.category_id == cat.id)

    if q:
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Product.title.ilike(term),
                Product.brand.ilike(term),
                Product.short_description.ilike(term),
            )
        )
    if min_price is not None:
        query = query.filter(Product.price >= min_price)
    if max_price is not None:
        query = query.filter(Product.price <= max_price)
    if min_rating is not None:
        query = query.filter(Product.avg_rating >= min_rating)
    if in_stock:
        query = query.filter(Product.stock_quantity > 0)

    if sort == "price_asc":
        query = query.order_by(Product.price.asc())
    elif sort == "price_desc":
        query = query.order_by(Product.price.desc())
    elif sort == "rating_desc":
        query = query.order_by(Product.avg_rating.desc(), Product.review_count.desc())
    elif sort == "newest":
        query = query.order_by(Product.created_at.desc())
    else:
        query = query.order_by(Product.avg_rating.desc(), Product.id.asc())

    return [_serialize_product(p) for p in query.all()]


@router.get("/products/compare", response_model=ProductCompareResponse)
def compare_products(
    ids: str = Query(..., description="Comma-separated product IDs, e.g. 1,2"),
    db: Session = Depends(get_db),
) -> ProductCompareResponse:
    """Side-by-side comparison of 2–4 products and their specification attributes (SRS 3.2.6)."""
    try:
        id_list = [int(x.strip()) for x in ids.split(",") if x.strip()]
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Product IDs must be integers") from exc

    if len(id_list) < 2 or len(id_list) > 4:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide between 2 and 4 product IDs to compare",
        )

    found = db.query(Product).filter(Product.id.in_(id_list), Product.is_active.is_(True)).all()
    if len(found) < 2:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="At least 2 active products must exist")

    by_id = {p.id: p for p in found}
    ordered = [by_id[pid] for pid in id_list if pid in by_id]
    spec_keys: List[str] = []
    for p in ordered:
        for key in (p.specifications_json or {}).keys():
            if key not in spec_keys:
                spec_keys.append(key)

    differences_only_keys = []
    for key in spec_keys:
        vals = {str((p.specifications_json or {}).get(key, "—")) for p in ordered}
        if len(vals) > 1:
            differences_only_keys.append(key)

    best_price_prod = min(ordered, key=lambda p: p.price)
    highest_rated_prod = max(ordered, key=lambda p: (p.avg_rating, p.review_count))
    best_value_prod = max(ordered, key=lambda p: ((p.avg_rating + 1.0) / max(p.price, 1.0)))
    savings_by_id = {p.id: round(max(0.0, p.mrp - p.price), 2) for p in ordered}

    summary = (
        f"Lowest price: {best_price_prod.title} (₹{best_price_prod.price:,.0f}). "
        f"Highest rated: {highest_rated_prod.title} ({highest_rated_prod.avg_rating:.1f}★). "
        f"Best overall value: {best_value_prod.title}."
    )

    return ProductCompareResponse(
        products=[_serialize_product(p) for p in ordered],
        spec_keys=spec_keys,
        differences_only_keys=differences_only_keys,
        best_price_product_id=best_price_prod.id,
        highest_rated_product_id=highest_rated_prod.id,
        best_value_product_id=best_value_prod.id,
        savings_by_product_id=savings_by_id,
        summary=summary,
    )


@router.get("/products/{product_id}", response_model=ProductDetailOut)
def get_product_detail(
    product_id: int,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> ProductDetailOut:
    """Return full product details, offers, and reviews; logs view if user consented."""
    product = db.query(Product).filter(Product.id == product_id, Product.is_active.is_(True)).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    if current_user and current_user.personalization_consent:
        db.add(
            UserInteraction(
                user_id=current_user.id,
                product_id=product.id,
                event_type="view",
                weight=1.0,
            )
        )
        db.commit()

    active_offers = (
        db.query(ProductOffer)
        .filter(
            ProductOffer.is_active.is_(True),
            or_(ProductOffer.product_id == product.id, ProductOffer.category_id == product.category_id),
        )
        .all()
    )
    reviews = (
        db.query(ProductReview)
        .filter(ProductReview.product_id == product.id)
        .order_by(ProductReview.created_at.desc())
        .all()
    )

    base = _serialize_product(product).model_dump()
    return ProductDetailOut(
        **base,
        offers=[OfferOut.model_validate(o) for o in active_offers],
        reviews=[ReviewOut.model_validate(r) for r in reviews],
    )


@router.post("/products/{product_id}/reviews", response_model=ReviewOut, status_code=status.HTTP_201_CREATED)
def create_review(
    product_id: int,
    payload: ReviewCreate,
    current_user: User = Depends(require_roles("customer")),
    db: Session = Depends(get_db),
) -> ReviewOut:
    """Allow customers to rate and review a product."""
    product = db.query(Product).filter(Product.id == product_id, Product.is_active.is_(True)).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    purchased = (
        db.query(OrderItem)
        .join(Order, OrderItem.order_id == Order.id)
        .filter(
            Order.user_id == current_user.id,
            OrderItem.product_id == product.id,
            Order.order_status.in_(["delivered", "return_requested", "returned"]),
        )
        .first()
    )

    review = ProductReview(
        product_id=product.id,
        user_id=current_user.id,
        rating=payload.rating,
        title=payload.title.strip(),
        comment=payload.comment.strip(),
        is_verified_purchase=purchased is not None,
    )
    db.add(review)
    db.flush()

    all_reviews = db.query(ProductReview).filter(ProductReview.product_id == product.id).all()
    product.review_count = len(all_reviews)
    product.avg_rating = round(sum(r.rating for r in all_reviews) / len(all_reviews), 2)
    db.commit()
    db.refresh(review)
    return review


# ----------------------------------------------------------------------
# Seller / Admin Product & Inventory Management (DFD 2.0)
# ----------------------------------------------------------------------
@router.get("/seller/products", response_model=List[ProductOut])
def list_seller_products(
    current_user: User = Depends(require_roles("seller", "admin")),
    db: Session = Depends(get_db),
) -> List[ProductOut]:
    query = db.query(Product)
    if current_user.role != "admin":
        query = query.filter(Product.seller_id == current_user.id)
    return [_serialize_product(p) for p in query.order_by(Product.id.desc()).all()]


@router.post("/seller/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    current_user: User = Depends(require_roles("seller", "admin")),
    db: Session = Depends(get_db),
) -> ProductOut:
    if payload.price > payload.mrp:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Selling price cannot exceed MRP")
    category = db.query(Category).filter(Category.id == payload.category_id).first()
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    if db.query(Product).filter(Product.sku == payload.sku.strip()).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="SKU already exists")

    base_slug = slugify(payload.title)
    slug = base_slug
    counter = 1
    while db.query(Product).filter(Product.slug == slug).first():
        counter += 1
        slug = f"{base_slug}-{counter}"

    product = Product(
        seller_id=current_user.id,
        category_id=payload.category_id,
        sku=payload.sku.strip(),
        title=payload.title.strip(),
        slug=slug,
        brand=payload.brand.strip(),
        short_description=payload.short_description.strip(),
        description=payload.description.strip(),
        mrp=payload.mrp,
        price=payload.price,
        tax_rate_percent=payload.tax_rate_percent,
        stock_quantity=payload.stock_quantity,
        low_stock_threshold=payload.low_stock_threshold,
        is_returnable=payload.is_returnable,
        return_window_days=payload.return_window_days,
        specifications_json=payload.specifications_json,
        tags_json=payload.tags_json,
        image_url=payload.image_url,
        gallery_urls_json=payload.gallery_urls_json,
        is_active=True,
    )
    db.add(product)
    db.flush()

    log_audit(
        db,
        user_id=current_user.id,
        actor_role=current_user.role,
        action="PRODUCT_CREATED",
        resource_type="product",
        resource_id=str(product.id),
        details={"sku": product.sku, "price": product.price, "stock": product.stock_quantity},
    )
    db.commit()
    db.refresh(product)
    return _serialize_product(product)


@router.patch("/seller/products/{product_id}", response_model=ProductOut)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    current_user: User = Depends(require_roles("seller", "admin")),
    db: Session = Depends(get_db),
) -> ProductOut:
    product = _get_product_for_seller_or_admin(db, product_id, current_user)
    updates = payload.model_dump(exclude_unset=True)

    new_price = updates.get("price", product.price)
    new_mrp = updates.get("mrp", product.mrp)
    if new_price > new_mrp:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Selling price cannot exceed MRP")

    if "category_id" in updates and not db.query(Category).filter(Category.id == updates["category_id"]).first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")

    for field, value in updates.items():
        setattr(product, field, value)

    if product.stock_quantity <= product.low_stock_threshold:
        log_notification(
            db,
            user_id=product.seller_id,
            channel="push",
            event_type="low_stock_alert",
            title=f"Low Stock Alert: {product.title}",
            message=f"Stock for {product.sku} is {product.stock_quantity} (threshold {product.low_stock_threshold}).",
            metadata={"product_id": product.id, "stock": product.stock_quantity},
        )

    log_audit(
        db,
        user_id=current_user.id,
        actor_role=current_user.role,
        action="PRODUCT_UPDATED",
        resource_type="product",
        resource_id=str(product.id),
        details={"updated_fields": list(updates.keys())},
    )
    db.commit()
    db.refresh(product)
    return _serialize_product(product)


@router.delete("/seller/products/{product_id}")
def delete_product(
    product_id: int,
    current_user: User = Depends(require_roles("seller", "admin")),
    db: Session = Depends(get_db),
) -> dict:
    """Remove product: hard-deletes if unreferenced by orders, otherwise soft-deactivates."""
    product = _get_product_for_seller_or_admin(db, product_id, current_user)
    has_orders = db.query(OrderItem).filter(OrderItem.product_id == product.id).first() is not None
    if has_orders:
        product.is_active = False
        action_taken = "soft_deactivated"
    else:
        db.delete(product)
        action_taken = "deleted"

    log_audit(
        db,
        user_id=current_user.id,
        actor_role=current_user.role,
        action="PRODUCT_REMOVED",
        resource_type="product",
        resource_id=str(product_id),
        details={"mode": action_taken},
    )
    db.commit()
    return {"message": f"Product {action_taken} successfully", "product_id": product_id, "mode": action_taken}


@router.post("/seller/offers", response_model=OfferOut, status_code=status.HTTP_201_CREATED)
def create_offer(
    payload: OfferCreate,
    current_user: User = Depends(require_roles("seller", "admin")),
    db: Session = Depends(get_db),
) -> OfferOut:
    if payload.product_id is not None:
        _get_product_for_seller_or_admin(db, payload.product_id, current_user)
    if payload.category_id is not None and not db.query(Category).filter(Category.id == payload.category_id).first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    if payload.promo_code:
        code = payload.promo_code.strip().upper()
        if db.query(ProductOffer).filter(ProductOffer.promo_code == code).first():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Promo code already exists")
    else:
        code = None

    offer = ProductOffer(
        product_id=payload.product_id,
        category_id=payload.category_id,
        title=payload.title.strip(),
        promo_code=code,
        discount_type=payload.discount_type,
        discount_value=payload.discount_value,
        min_order_amount=payload.min_order_amount,
        is_personalized=payload.is_personalized,
        ends_at=payload.ends_at,
    )
    db.add(offer)
    db.commit()
    db.refresh(offer)
    return offer


@router.get("/seller/orders")
def list_seller_orders(
    current_user: User = Depends(require_roles("seller", "admin")),
    db: Session = Depends(get_db),
) -> list:
    """List order line items belonging to the seller (or all for admin)."""
    query = db.query(OrderItem).join(Order, OrderItem.order_id == Order.id)
    if current_user.role != "admin":
        query = query.filter(OrderItem.seller_id == current_user.id)
    items = query.order_by(Order.created_at.desc()).all()
    return [
        {
            "order_id": item.order.id,
            "order_number": item.order.order_number,
            "order_status": item.order.order_status,
            "payment_status": item.order.payment_status,
            "product_id": item.product_id,
            "product_title": item.product_title_snapshot,
            "quantity": item.quantity,
            "unit_price": item.unit_price,
            "line_total": item.line_total,
            "created_at": item.order.created_at,
        }
        for item in items
    ]
