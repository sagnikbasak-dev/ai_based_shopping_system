"""Phase 6: End-to-End Customer, Seller, Admin journeys and edge-case/fallback tests."""

import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import create_app
from app.models import (
    Category,
    DeliveryShipment,
    FraudAndAuditLog,
    Order,
    OrderItem,
    Product,
    User,
    UserAddress,
    UserProfile,
)


@pytest.fixture(scope="module")
def e2e_client():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_phase6.db"
        engine = create_engine(f"sqlite:///{db_path.as_posix()}", connect_args={"check_same_thread": False})

        @event.listens_for(engine, "connect")
        def _fk_on(dbapi_conn, _rec):
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()

        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        Base.metadata.create_all(bind=engine)

        db = TestingSessionLocal()
        pw = hash_password("Demo@1234")
        coldstart_user = User(
            full_name="Fresh Cold Start",
            email="fresh@example.com",
            phone="+919800000009",
            password_hash=pw,
            role="customer",
            preferred_language="en",
            personalization_consent=True,
            is_verified=True,
        )
        customer = User(
            full_name="Returning Shopper",
            email="coldstart@example.com",
            phone="+919800000001",
            password_hash=pw,
            role="customer",
            preferred_language="en",
            personalization_consent=True,
            is_verified=True,
        )
        seller = User(
            full_name="Arjun Seller",
            email="seller.e2e@example.com",
            password_hash=pw,
            role="seller",
            is_verified=True,
        )
        admin = User(
            full_name="Admin E2E",
            email="admin.e2e@example.com",
            password_hash=pw,
            role="admin",
            is_verified=True,
        )
        db.add_all([coldstart_user, customer, seller, admin])
        db.flush()

        db.add(UserProfile(user_id=coldstart_user.id, preferred_categories=[]))
        db.add(UserProfile(user_id=customer.id, preferred_categories=[]))
        db.add(UserProfile(user_id=seller.id, store_name="E2E Tech Store"))
        db.add(
            UserAddress(
                user_id=customer.id,
                label="Home",
                recipient_name="Cold Start Shopper",
                phone="+919800000001",
                line1="12 Park Street",
                city="Kolkata",
                state="West Bengal",
                postal_code="700016",
                is_default=True,
            )
        )

        cat = Category(name="Electronics", slug="electronics", display_order=1)
        db.add(cat)
        db.flush()

        prod_active = Product(
            seller_id=seller.id,
            category_id=cat.id,
            sku="E2E-HEAD-01",
            title="Pro Wireless Headphones",
            slug="pro-wireless-headphones",
            brand="AudioMax",
            short_description="Comfortable wireless headphones.",
            description="Great sound with 7-day return policy.",
            mrp=4999.0,
            price=2999.0,
            tax_rate_percent=18.0,
            stock_quantity=10,
            low_stock_threshold=4,
            is_returnable=True,
            return_window_days=7,
            tags_json=["headphones", "wireless"],
            image_url="https://placehold.co/600x400",
            avg_rating=4.6,
            review_count=5,
        )
        prod_oos = Product(
            seller_id=seller.id,
            category_id=cat.id,
            sku="E2E-OOS-02",
            title="Out of Stock Speaker",
            slug="out-of-stock-speaker",
            brand="AudioMax",
            short_description="Temporarily unavailable speaker.",
            description="Out of stock speaker.",
            mrp=3999.0,
            price=2499.0,
            stock_quantity=0,
            low_stock_threshold=5,
            image_url="https://placehold.co/600x400",
        )
        db.add_all([prod_active, prod_oos])
        db.flush()

        # Seed an old delivered order (20 days ago) to test expired 7-day return window
        old_time = datetime.now(timezone.utc) - timedelta(days=20)
        old_order = Order(
            order_number="ORD-OLD-0001",
            user_id=customer.id,
            shipping_address_json={
                "recipient_name": "Cold Start Shopper",
                "phone": "+919800000001",
                "line1": "12 Park Street",
                "city": "Kolkata",
                "state": "West Bengal",
                "postal_code": "700016",
            },
            subtotal=2999.0,
            discount_amount=0.0,
            tax_amount=539.82,
            shipping_fee=0.0,
            total_amount=3538.82,
            payment_method="upi",
            payment_status="paid",
            order_status="delivered",
            created_at=old_time - timedelta(days=3),
            updated_at=old_time,
        )
        db.add(old_order)
        db.flush()
        db.add(
            OrderItem(
                order_id=old_order.id,
                product_id=prod_active.id,
                seller_id=seller.id,
                product_title_snapshot=prod_active.title,
                unit_price=prod_active.price,
                tax_rate_percent=18.0,
                quantity=1,
                line_total=2999.0,
            )
        )
        db.add(
            DeliveryShipment(
                order_id=old_order.id,
                partner_name="SwiftShip Express",
                tracking_number="SSE-OLD-0001",
                current_status="delivered",
                current_hub="Kolkata Hub",
                estimated_delivery=old_time,
            )
        )
        db.add(
            FraudAndAuditLog(
                user_id=customer.id,
                actor_role="customer",
                action="SUSPICIOUS_VELOCITY",
                resource_type="order",
                resource_id="ORD-OLD-0001",
                severity="warning",
                details_json={"note": "Demo alert"},
                is_resolved=False,
            )
        )
        db.commit()
        ids = {
            "customer_id": customer.id,
            "seller_id": seller.id,
            "admin_id": admin.id,
            "prod_active_id": prod_active.id,
            "prod_oos_id": prod_oos.id,
            "old_order_id": old_order.id,
        }
        db.close()

        app = create_app()

        def override_get_db():
            s = TestingSessionLocal()
            try:
                yield s
            finally:
                s.close()

        app.dependency_overrides[get_db] = override_get_db
        try:
            with TestClient(app) as client:
                yield client, ids
        finally:
            engine.dispose()


def _login(client: TestClient, email: str) -> dict:
    r = client.post("/api/v1/auth/login", json={"identifier": email, "password": "Demo@1234"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_cold_start_and_ai_fallbacks(e2e_client):
    client, _ = e2e_client
    cust_h = _login(client, "fresh@example.com")

    # Cold-start user with no interactions/orders/preferred categories gets popular fallback
    recs = client.get("/api/v1/recommendations?limit=4", headers=cust_h)
    assert recs.status_code == 200
    body = recs.json()
    assert body["personalized"] is False
    assert body["fallback_used"] is False
    assert len(body["items"]) >= 1
    assert body["items"][0]["strategy"] == "popular_fallback"

    # Simulated AI recommendation failure triggers automatic fallback
    err_recs = client.get("/api/v1/recommendations?limit=4&simulate_ai_error=true", headers=cust_h)
    assert err_recs.status_code == 200
    assert err_recs.json()["fallback_used"] is True
    assert "unavailable" in err_recs.json()["fallback_reason"].lower()

    # Simulated Chatbot timeout triggers fallback & human escalation
    sess = client.post("/api/v1/chat/sessions", headers=cust_h, json={"language": "en"}).json()
    reply = client.post(
        f"/api/v1/chat/sessions/{sess['id']}/messages",
        headers=cust_h,
        json={"content": "Need help with refund", "simulate_timeout": True},
    )
    assert reply.status_code == 200
    assert reply.json()["fallback_used"] is True
    assert reply.json()["escalated_to_human"] is True


def test_stock_quantity_payment_and_expired_return_window_edge_cases(e2e_client):
    client, ids = e2e_client
    cust_h = _login(client, "coldstart@example.com")
    seller_h = _login(client, "seller.e2e@example.com")

    # Out-of-stock rejected
    r_oos = client.post("/api/v1/cart/items", headers=cust_h, json={"product_id": ids["prod_oos_id"], "quantity": 1})
    assert r_oos.status_code == 400

    # Invalid quantities rejected (0, -1, > stock)
    assert client.post("/api/v1/cart/items", headers=cust_h, json={"product_id": ids["prod_active_id"], "quantity": 0}).status_code == 422
    assert client.post("/api/v1/cart/items", headers=cust_h, json={"product_id": ids["prod_active_id"], "quantity": -2}).status_code == 422
    assert client.post("/api/v1/cart/items", headers=cust_h, json={"product_id": ids["prod_active_id"], "quantity": 50}).status_code == 400

    # Add 2 units to cart, then seller drops stock to 1 -> cart flags has_stock_issues & checkout fails cleanly
    add = client.post("/api/v1/cart/items", headers=cust_h, json={"product_id": ids["prod_active_id"], "quantity": 2})
    assert add.status_code == 201
    client.patch(f"/api/v1/seller/products/{ids['prod_active_id']}", headers=seller_h, json={"stock_quantity": 1})

    cart_check = client.get("/api/v1/cart", headers=cust_h).json()
    assert cart_check["has_stock_issues"] is True
    assert "only 1 unit" in cart_check["items"][0]["stock_warning"].lower()

    fail_stock_co = client.post("/api/v1/orders/checkout", headers=cust_h, json={"payment_method": "upi"})
    assert fail_stock_co.status_code == 400

    # Restore stock & fix cart qty to 1, then simulate payment failure -> 402 -> retry succeeds
    client.patch(f"/api/v1/seller/products/{ids['prod_active_id']}", headers=seller_h, json={"stock_quantity": 10})
    item_id = cart_check["items"][0]["id"]
    client.patch(f"/api/v1/cart/items/{item_id}", headers=cust_h, json={"quantity": 1})

    fail_pay = client.post(
        "/api/v1/orders/checkout",
        headers=cust_h,
        json={"payment_method": "upi", "simulate_fail": True},
    )
    assert fail_pay.status_code == 402
    failed_order_id = fail_pay.json()["detail"]["order_id"]

    retry = client.post(
        "/api/v1/payments/simulate",
        headers=cust_h,
        json={"order_id": failed_order_id, "payment_method": "upi", "simulate_fail": False},
    )
    assert retry.status_code == 200
    assert retry.json()["status"] == "captured"

    # Expired return window on 20-day-old delivered order -> 400
    exp_ret = client.post(
        f"/api/v1/orders/{ids['old_order_id']}/returns",
        headers=cust_h,
        json={"order_item_id": None, "reason": "Too late return test"},
    )
    assert exp_ret.status_code == 400
    assert "expired" in exp_ret.json()["detail"].lower()


def test_seller_and_admin_portals_e2e(e2e_client):
    client, ids = e2e_client
    seller_h = _login(client, "seller.e2e@example.com")
    admin_h = _login(client, "admin.e2e@example.com")

    # Seller creates a new product and a promo offer
    new_prod = client.post(
        "/api/v1/seller/products",
        headers=seller_h,
        json={
            "category_id": 1,
            "sku": "E2E-MOUSE-99",
            "title": "Ergonomic Coding Mouse",
            "brand": "LogiTech",
            "short_description": "Silent wireless mouse for developers.",
            "description": "High precision USB-C rechargeable ergonomic mouse.",
            "mrp": 5999.0,
            "price": 4499.0,
            "stock_quantity": 2,
            "low_stock_threshold": 5,
        },
    )
    assert new_prod.status_code == 201, new_prod.text
    prod_id = new_prod.json()["id"]

    offer = client.post(
        "/api/v1/seller/offers",
        headers=seller_h,
        json={
            "product_id": prod_id,
            "title": "Dev Mouse 10% Off",
            "promo_code": "DEVMOUSE10",
            "discount_type": "percent",
            "discount_value": 10,
            "min_order_amount": 1000,
        },
    )
    assert offer.status_code == 201, offer.text

    dash = client.get("/api/v1/seller/dashboard", headers=seller_h)
    assert dash.status_code == 200
    assert dash.json()["kpis"]["low_stock_count"] >= 1
    assert len(dash.json()["demand_forecasts"]) >= 1

    seller_orders = client.get("/api/v1/seller/orders", headers=seller_h)
    assert seller_orders.status_code == 200
    assert len(seller_orders.json()) >= 1

    # Admin overview, user management, self-deactivate guard, and audit log resolution
    ov = client.get("/api/v1/admin/overview", headers=admin_h)
    assert ov.status_code == 200
    assert ov.json()["unresolved_alerts"] >= 1
    assert "Electronics" in ov.json()["category_sales"]

    self_deact = client.patch(
        f"/api/v1/admin/users/{ids['admin_id']}",
        headers=admin_h,
        json={"is_active": False},
    )
    assert self_deact.status_code == 400

    logs = client.get("/api/v1/admin/audit-logs", headers=admin_h).json()
    unresolved = [l for l in logs if not l["is_resolved"]]
    assert len(unresolved) >= 1
    res_resp = client.patch(f"/api/v1/admin/audit-logs/{unresolved[0]['id']}/resolve", headers=admin_h)
    assert res_resp.status_code == 200
