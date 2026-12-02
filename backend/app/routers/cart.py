from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.models.d1_users import User
from app.models.d2_ai import UserInteraction
from app.models.d3_catalog import Product
from app.models.d4_orders import Cart, CartItem, WishlistItem
from app.schemas.cart import (
    CartItemAdd,
    CartItemOut,
    CartItemUpdate,
    CartOut,
    WishlistItemOut,
)

router = APIRouter(prefix="/api/v1", tags=["Cart & Wishlist (D4 / DFD 4.1)"])


def _get_or_create_cart(db: Session, user_id: int) -> Cart:
    cart = db.query(Cart).filter(Cart.user_id == user_id).first()
    if not cart:
        cart = Cart(user_id=user_id)
        db.add(cart)
        db.flush()
    return cart


def _build_cart_out(db: Session, cart: Cart) -> CartOut:
    items_out: List[CartItemOut] = []
    subtotal = 0.0
    estimated_tax = 0.0
    has_stock_issues = False
    total_qty = 0

    for ci in cart.items:
        product = db.query(Product).filter(Product.id == ci.product_id).first()
        if not product:
            continue
        is_available = product.is_active and product.stock_quantity >= ci.quantity
        stock_warning = None
        if not product.is_active:
            stock_warning = "Product is no longer active"
            has_stock_issues = True
        elif product.stock_quantity == 0:
            stock_warning = "Out of stock"
            has_stock_issues = True
        elif ci.quantity > product.stock_quantity:
            stock_warning = f"Only {product.stock_quantity} unit(s) left in stock"
            has_stock_issues = True

        line_sub = round(product.price * ci.quantity, 2)
        line_tax = round(line_sub * (product.tax_rate_percent / 100.0), 2)
        subtotal += line_sub
        estimated_tax += line_tax
        total_qty += ci.quantity

        items_out.append(
            CartItemOut(
                id=ci.id,
                product_id=product.id,
                sku=product.sku,
                title=product.title,
                brand=product.brand,
                image_url=product.image_url,
                unit_price=product.price,
                tax_rate_percent=product.tax_rate_percent,
                quantity=ci.quantity,
                stock_quantity=product.stock_quantity,
                is_available=is_available,
                stock_warning=stock_warning,
                line_subtotal=line_sub,
            )
        )

    subtotal = round(subtotal, 2)
    estimated_tax = round(estimated_tax, 2)
    shipping_fee = 0.0 if (subtotal == 0.0 or subtotal >= 999.0) else 49.0
    estimated_total = round(subtotal + estimated_tax + shipping_fee, 2)

    return CartOut(
        cart_id=cart.id,
        items=items_out,
        item_count=total_qty,
        subtotal=subtotal,
        estimated_tax=estimated_tax,
        shipping_fee=shipping_fee,
        estimated_total=estimated_total,
        has_stock_issues=has_stock_issues,
    )


@router.get("/cart", response_model=CartOut)
def get_cart(
    current_user: User = Depends(require_roles("customer")),
    db: Session = Depends(get_db),
) -> CartOut:
    cart = _get_or_create_cart(db, current_user.id)
    db.commit()
    db.refresh(cart)
    return _build_cart_out(db, cart)


@router.post("/cart/items", response_model=CartOut, status_code=status.HTTP_201_CREATED)
def add_to_cart(
    payload: CartItemAdd,
    current_user: User = Depends(require_roles("customer")),
    db: Session = Depends(get_db),
) -> CartOut:
    product = db.query(Product).filter(Product.id == payload.product_id, Product.is_active.is_(True)).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found or inactive")
    if product.stock_quantity <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Product is out of stock")

    cart = _get_or_create_cart(db, current_user.id)
    existing = (
        db.query(CartItem)
        .filter(CartItem.cart_id == cart.id, CartItem.product_id == product.id)
        .first()
    )
    new_qty = (existing.quantity if existing else 0) + payload.quantity
    if new_qty > product.stock_quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Requested quantity ({new_qty}) exceeds available stock ({product.stock_quantity})",
        )

    if existing:
        existing.quantity = new_qty
    else:
        db.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=payload.quantity))

    if current_user.personalization_consent:
        db.add(
            UserInteraction(
                user_id=current_user.id,
                product_id=product.id,
                event_type="add_to_cart",
                weight=3.0,
            )
        )

    db.commit()
    db.refresh(cart)
    return _build_cart_out(db, cart)


@router.patch("/cart/items/{item_id}", response_model=CartOut)
def update_cart_item(
    item_id: int,
    payload: CartItemUpdate,
    current_user: User = Depends(require_roles("customer")),
    db: Session = Depends(get_db),
) -> CartOut:
    cart = _get_or_create_cart(db, current_user.id)
    item = db.query(CartItem).filter(CartItem.id == item_id, CartItem.cart_id == cart.id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found")

    product = db.query(Product).filter(Product.id == item.product_id, Product.is_active.is_(True)).first()
    if not product or product.stock_quantity <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Product is out of stock")
    if payload.quantity > product.stock_quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Requested quantity ({payload.quantity}) exceeds available stock ({product.stock_quantity})",
        )

    item.quantity = payload.quantity
    db.commit()
    db.refresh(cart)
    return _build_cart_out(db, cart)


@router.delete("/cart/items/{item_id}", response_model=CartOut)
def remove_cart_item(
    item_id: int,
    current_user: User = Depends(require_roles("customer")),
    db: Session = Depends(get_db),
) -> CartOut:
    cart = _get_or_create_cart(db, current_user.id)
    item = db.query(CartItem).filter(CartItem.id == item_id, CartItem.cart_id == cart.id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found")

    db.delete(item)
    db.commit()
    db.refresh(cart)
    return _build_cart_out(db, cart)


# ----------------------------------------------------------------------
# Wishlist (SRS 3.2.7)
# ----------------------------------------------------------------------
@router.get("/wishlist", response_model=List[WishlistItemOut])
def get_wishlist(
    current_user: User = Depends(require_roles("customer")),
    db: Session = Depends(get_db),
) -> List[WishlistItemOut]:
    rows = (
        db.query(WishlistItem, Product)
        .join(Product, WishlistItem.product_id == Product.id)
        .filter(WishlistItem.user_id == current_user.id, Product.is_active.is_(True))
        .order_by(WishlistItem.created_at.desc())
        .all()
    )
    return [
        WishlistItemOut(
            id=wl.id,
            product_id=prod.id,
            title=prod.title,
            brand=prod.brand,
            price=prod.price,
            mrp=prod.mrp,
            stock_quantity=prod.stock_quantity,
            image_url=prod.image_url,
            avg_rating=prod.avg_rating,
            created_at=wl.created_at,
        )
        for wl, prod in rows
    ]


@router.post("/wishlist/{product_id}", status_code=status.HTTP_201_CREATED)
def add_to_wishlist(
    product_id: int,
    current_user: User = Depends(require_roles("customer")),
    db: Session = Depends(get_db),
) -> dict:
    product = db.query(Product).filter(Product.id == product_id, Product.is_active.is_(True)).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    existing = (
        db.query(WishlistItem)
        .filter(WishlistItem.user_id == current_user.id, WishlistItem.product_id == product_id)
        .first()
    )
    if not existing:
        db.add(WishlistItem(user_id=current_user.id, product_id=product_id))
        if current_user.personalization_consent:
            db.add(
                UserInteraction(
                    user_id=current_user.id,
                    product_id=product_id,
                    event_type="wishlist",
                    weight=2.5,
                )
            )
        db.commit()
    return {"message": "Product saved to wishlist", "product_id": product_id}


@router.delete("/wishlist/{product_id}")
def remove_from_wishlist(
    product_id: int,
    current_user: User = Depends(require_roles("customer")),
    db: Session = Depends(get_db),
) -> dict:
    item = (
        db.query(WishlistItem)
        .filter(WishlistItem.user_id == current_user.id, WishlistItem.product_id == product_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not in wishlist")
    db.delete(item)
    db.commit()
    return {"message": "Product removed from wishlist", "product_id": product_id}
