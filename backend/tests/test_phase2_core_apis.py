import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import create_app
from app.models import Category, Product, ProductOffer, User, UserAddress, UserProfile


@pytest.fixture(scope="module")
def client_and_session():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_phase2.db"
        engine = create_engine(f"sqlite:///{db_path.as_posix()}", connect_args={"check_same_thread": False})

        @event.listens_for(engine, "connect")
        def _fk_on(dbapi_conn, _rec):
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()

        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        Base.metadata.create_all(bind=engine)

        # Seed minimal baseline data
        db = TestingSessionLocal()
        pw = hash_password("Demo@1234")
        cust = User(
            full_name="Sagnik Basak",
            email="sagnik@example.com",
            phone="+919830011223",
            password_hash=pw,
            role="customer",
            preferred_language="en",
            personalization_consent=True,
            is_verified=True,
        )
        seller1 = User(
            full_name="TechNova Seller",
            email="seller.tech@example.com",
            password_hash=pw,
            role="seller",
            is_verified=True,
        )
        seller2 = User(
            full_name="Lifestyle Seller",
            email="seller.lifestyle@example.com",
            password_hash=pw,
            role="seller",
            is_verified=True,
        )
        admin = User(
            full_name="Admin User",
            email="admin@example.com",
            password_hash=pw,
            role="admin",
            is_verified=True,
        )
        db.add_all([cust, seller1, seller2, admin])
        db.flush()

        db.add(UserProfile(user_id=cust.id, preferred_categories=["Electronics"]))
        db.add(
            UserAddress(
                user_id=cust.id,
                label="Home",
                recipient_name="Sagnik Basak",
                phone="+919830011223",
                line1="Sector V, Salt Lake",
                city="Kolkata",
                state="West Bengal",
                postal_code="700091",
                is_default=True,
            )
        )

        cat_elec = Category(name="Electronics", slug="electronics", display_order=1)
        cat_groc = Category(name="Groceries", slug="groceries", display_order=2)
        db.add_all([cat_elec, cat_groc])
        db.flush()

        p_headphones = Product(
            seller_id=seller1.id,
            category_id=cat_elec.id,
            sku="ELEC-XM5",
            title="Sony WH-1000XM5",
            slug="sony-wh-1000xm5",
            brand="Sony",
            short_description="ANC wireless headphones",
            description="Flagship noise cancelling headphones.",
            mrp=34990.0,
            price=25000.0,
            tax_rate_percent=18.0,
            stock_quantity=5,
            low_stock_threshold=3,
            is_returnable=True,
            return_window_days=7,
            specifications_json={"Battery": "30h", "ANC": "Yes"},
            image_url="https://placehold.co/600x400",
        )
        p_out_of_stock = Product(
            seller_id=seller1.id,
            category_id=cat_elec.id,
            sku="ELEC-OOS",
            title="Sold Out Earbuds",
            slug="sold-out-earbuds",
            brand="SoundX",
            short_description="Currently out of stock",
            description="Out of stock item for validation test.",
            mrp=2999.0,
            price=1999.0,
            tax_rate_percent=18.0,
            stock_quantity=0,
            low_stock_threshold=5,
            is_returnable=True,
            return_window_days=7,
            specifications_json={"Battery": "12h"},
            image_url="https://placehold.co/600x400",
        )
        p_tea = Product(
            seller_id=seller2.id,
            category_id=cat_groc.id,
            sku="GROC-TEA",
            title="Darjeeling Organic Tea",
            slug="darjeeling-organic-tea",
            brand="Happy Valley",
            short_description="First flush loose leaf tea",
            description="Non-returnable grocery item.",
            mrp=650.0,
            price=500.0,
            tax_rate_percent=5.0,
            stock_quantity=20,
            low_stock_threshold=5,
            is_returnable=False,
            return_window_days=0,
            specifications_json={"Weight": "250g"},
            image_url="https://placehold.co/600x400",
        )
        db.add_all([p_headphones, p_out_of_stock, p_tea])
        db.flush()

        db.add(
            ProductOffer(
                title="Welcome 10% Off",
                promo_code="WELCOME10",
                discount_type="percent",
                discount_value=10.0,
                min_order_amount=500.0,
            )
        )
        db.commit()
        db.close()

        app = create_app()

        def override_get_db():
            session = TestingSessionLocal()
            try:
                yield session
            finally:
                session.close()

        app.dependency_overrides[get_db] = override_get_db
        try:
            with TestClient(app) as client:
                yield client
        finally:
            engine.dispose()


def _auth_header(client: TestClient, email: str, password: str = "Demo@1234") -> dict:
    resp = client.post("/api/v1/auth/login", json={"identifier": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_registration_otp_and_login_flow(client_and_session: TestClient):
    client = client_and_session
    # Register new customer
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Priya Sen",
            "email": "priya.sen@example.com",
            "phone": "+919800001111",
            "password": "Password@123",
            "role": "customer",
            "preferred_language": "bn",
        },
    )
    assert reg.status_code == 201, reg.text
    otp = reg.json()["simulated_otp"]

    # Wrong OTP fails
    bad_verify = client.post(
        "/api/v1/auth/verify-otp",
        json={"identifier": "priya.sen@example.com", "otp_code": "000000", "purpose": "register"},
    )
    assert bad_verify.status_code == 400

    # Valid OTP verifies account and returns localized Bengali greeting
    ok_verify = client.post(
        "/api/v1/auth/verify-otp",
        json={"identifier": "priya.sen@example.com", "otp_code": otp, "purpose": "register"},
    )
    assert ok_verify.status_code == 200
    data = ok_verify.json()
    assert data["user"]["is_verified"] is True
    assert "স্বাগতম" in data["greeting"]

    # Request login OTP and sign in with OTP
    req_otp = client.post(
        "/api/v1/auth/request-otp",
        json={"identifier": "priya.sen@example.com", "purpose": "login"},
    )
    assert req_otp.status_code == 200
    login_otp = req_otp.json()["simulated_otp"]
    otp_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "priya.sen@example.com", "otp_code": login_otp},
    )
    assert otp_login.status_code == 200


def test_rbac_and_profile_consent_deletion(client_and_session: TestClient):
    client = client_and_session
    cust_h = _auth_header(client, "sagnik@example.com")
    seller_h = _auth_header(client, "seller.tech@example.com")
    admin_h = _auth_header(client, "admin@example.com")

    # Unauthenticated blocked
    assert client.get("/api/v1/users/me").status_code == 401

    # Customer cannot access Seller or Admin routes
    assert client.get("/api/v1/seller/products", headers=cust_h).status_code == 403
    assert client.get("/api/v1/admin/users", headers=cust_h).status_code == 403

    # Seller cannot access Admin routes
    assert client.get("/api/v1/admin/users", headers=seller_h).status_code == 403

    # Admin can list users
    users_resp = client.get("/api/v1/admin/users", headers=admin_h)
    assert users_resp.status_code == 200
    assert len(users_resp.json()) >= 4

    # Profile update & consent wipe
    patch_resp = client.patch(
        "/api/v1/users/me",
        headers=cust_h,
        json={"preferred_language": "hi", "personalization_consent": True},
    )
    assert patch_resp.status_code == 200
    assert "स्वागत" in patch_resp.json()["greeting"]

    wipe_resp = client.delete("/api/v1/users/me/personal-data", headers=cust_h)
    assert wipe_resp.status_code == 200
    me_after = client.get("/api/v1/users/me", headers=cust_h).json()
    assert me_after["personalization_consent"] is False


def test_seller_product_crud_and_comparison(client_and_session: TestClient):
    client = client_and_session
    seller1_h = _auth_header(client, "seller.tech@example.com")
    seller2_h = _auth_header(client, "seller.lifestyle@example.com")

    # Seller 1 creates a product
    create_resp = client.post(
        "/api/v1/seller/products",
        headers=seller1_h,
        json={
            "category_id": 1,
            "sku": "ELEC-KEYB-01",
            "title": "Mechanical Wireless Keyboard",
            "brand": "Keychron",
            "short_description": "Hot-swappable 75% mechanical keyboard.",
            "description": "Compact wireless mechanical keyboard with Mac/Windows layout.",
            "mrp": 9999.0,
            "price": 7499.0,
            "tax_rate_percent": 18.0,
            "stock_quantity": 12,
            "low_stock_threshold": 5,
            "specifications_json": {"Battery": "4000mAh", "ANC": "N/A"},
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    prod_id = create_resp.json()["id"]

    # Seller 2 cannot modify Seller 1's product
    forbidden = client.patch(
        f"/api/v1/seller/products/{prod_id}",
        headers=seller2_h,
        json={"price": 5000.0},
    )
    assert forbidden.status_code == 403

    # Seller 1 updates stock below threshold -> triggers low stock notification
    upd = client.patch(
        f"/api/v1/seller/products/{prod_id}",
        headers=seller1_h,
        json={"stock_quantity": 2},
    )
    assert upd.status_code == 200
    assert upd.json()["stock_quantity"] == 2
    notifs = client.get("/api/v1/notifications", headers=seller1_h).json()
    assert any(n["event_type"] == "low_stock_alert" for n in notifs)

    # Compare 2 products
    cmp_resp = client.get(f"/api/v1/products/compare?ids=1,{prod_id}")
    assert cmp_resp.status_code == 200
    assert "Battery" in cmp_resp.json()["spec_keys"]

    # Delete unreferenced product
    del_resp = client.delete(f"/api/v1/seller/products/{prod_id}", headers=seller1_h)
    assert del_resp.status_code == 200
    assert del_resp.json()["mode"] == "deleted"


def test_cart_stock_validation_and_checkout_payment_tracking_returns(client_and_session: TestClient):
    client = client_and_session
    cust_h = _auth_header(client, "sagnik@example.com")
    seller1_h = _auth_header(client, "seller.tech@example.com")
    admin_h = _auth_header(client, "admin@example.com")

    # 1. Out-of-stock product (id=2) rejected
    oos_resp = client.post("/api/v1/cart/items", headers=cust_h, json={"product_id": 2, "quantity": 1})
    assert oos_resp.status_code == 400
    assert "out of stock" in oos_resp.json()["detail"].lower()

    # 2. Exceeding available stock (product 1 has stock 5) rejected
    exceed_resp = client.post("/api/v1/cart/items", headers=cust_h, json={"product_id": 1, "quantity": 10})
    assert exceed_resp.status_code == 400

    # 3. Invalid quantity <= 0 rejected
    invalid_qty = client.post("/api/v1/cart/items", headers=cust_h, json={"product_id": 1, "quantity": 0})
    assert invalid_qty.status_code == 422

    # 4. Valid add to cart + wishlist
    add_cart = client.post("/api/v1/cart/items", headers=cust_h, json={"product_id": 1, "quantity": 1})
    assert add_cart.status_code == 201
    assert add_cart.json()["item_count"] == 1

    assert client.post("/api/v1/wishlist/3", headers=cust_h).status_code == 201
    assert len(client.get("/api/v1/wishlist", headers=cust_h).json()) == 1

    # 5. Simulated Payment Failure (Card ending 0000) -> 402 & stock unchanged (still 5)
    fail_checkout = client.post(
        "/api/v1/orders/checkout",
        headers=cust_h,
        json={
            "promo_code": "WELCOME10",
            "payment_method": "card",
            "payment_details": {"card_number": "4111111111110000"},
        },
    )
    assert fail_checkout.status_code == 402
    failed_order_id = fail_checkout.json()["detail"]["order_id"]
    prod_after_fail = client.get("/api/v1/products/1").json()
    assert prod_after_fail["stock_quantity"] == 5

    # 6. Retry failed payment via UPI -> succeeds, deducts stock (5 -> 4), creates shipment
    retry_pay = client.post(
        "/api/v1/payments/simulate",
        headers=cust_h,
        json={
            "order_id": failed_order_id,
            "payment_method": "upi",
            "payment_details": {"upi_id": "sagnik@okaxis"},
        },
    )
    assert retry_pay.status_code == 200, retry_pay.text
    assert retry_pay.json()["status"] == "captured"
    assert client.get("/api/v1/products/1").json()["stock_quantity"] == 4

    # 7. Return rejected before delivery
    early_ret = client.post(
        f"/api/v1/orders/{failed_order_id}/returns",
        headers=cust_h,
        json={"reason": "Changed my mind"},
    )
    assert early_ret.status_code == 400

    # 8. Advance Delivery Partner status to delivered
    for expected_status in ["picked_up", "in_transit", "out_for_delivery", "delivered"]:
        adv = client.post(
            f"/api/v1/tracking/{failed_order_id}/advance",
            headers=seller1_h,
            json={},
        )
        assert adv.status_code == 200, adv.text
        assert adv.json()["current_status"] == expected_status

    track = client.get(f"/api/v1/tracking/{failed_order_id}", headers=cust_h).json()
    assert len(track["events"]) == 5

    # 9. Customer submits eligible return after delivery -> Admin processes refund
    ret_resp = client.post(
        f"/api/v1/orders/{failed_order_id}/returns",
        headers=cust_h,
        json={"reason": "Headband comfort issue"},
    )
    assert ret_resp.status_code == 201, ret_resp.text
    ret_id = ret_resp.json()["id"]

    refund_resp = client.patch(
        f"/api/v1/admin/returns/{ret_id}",
        headers=admin_h,
        json={"status": "refunded", "refund_status": "completed"},
    )
    assert refund_resp.status_code == 200
    assert refund_resp.json()["refund_status"] == "completed"
    assert client.get(f"/api/v1/payments/{failed_order_id}", headers=cust_h).json()["status"] == "refunded"

    # 10. Non-returnable grocery item (product 3) via COD checkout -> delivery -> return rejected
    client.delete(f"/api/v1/cart/items/{client.get('/api/v1/cart', headers=cust_h).json()['items'][0]['id']}", headers=cust_h)
    client.post("/api/v1/cart/items", headers=cust_h, json={"product_id": 3, "quantity": 1})
    cod_checkout = client.post(
        "/api/v1/orders/checkout",
        headers=cust_h,
        json={"payment_method": "cod"},
    )
    assert cod_checkout.status_code == 201, cod_checkout.text
    cod_order_id = cod_checkout.json()["order"]["id"]
    assert cod_checkout.json()["order"]["payment_status"] == "pending"

    # Deliver COD order -> auto-marks payment paid
    adv_del = client.post(
        f"/api/v1/tracking/{cod_order_id}/advance",
        headers=admin_h,
        json={"next_status": "delivered"},
    )
    assert adv_del.status_code == 200
    assert client.get(f"/api/v1/orders/{cod_order_id}", headers=cust_h).json()["payment_status"] == "paid"

    # Attempt return on non-returnable grocery item -> 400
    non_ret = client.post(
        f"/api/v1/orders/{cod_order_id}/returns",
        headers=cust_h,
        json={"reason": "Do not need tea anymore"},
    )
    assert non_ret.status_code == 400


def test_net_banking_wallet_and_product_reviews(client_and_session: TestClient):
    client = client_and_session
    cust_h = _auth_header(client, "sagnik@example.com")

    # Submit a verified-purchase review on product 1
    rev = client.post(
        "/api/v1/products/1/reviews",
        headers=cust_h,
        json={"rating": 5, "title": "Excellent ANC", "comment": "Super quiet and comfortable."},
    )
    assert rev.status_code == 201, rev.text
    assert rev.json()["is_verified_purchase"] is True

    # Net Banking checkout on product 3
    client.post("/api/v1/cart/items", headers=cust_h, json={"product_id": 3, "quantity": 2})
    nb_checkout = client.post(
        "/api/v1/orders/checkout",
        headers=cust_h,
        json={"payment_method": "net_banking", "payment_details": {"bank_name": "SBI NetBanking"}},
    )
    assert nb_checkout.status_code == 201, nb_checkout.text
    assert nb_checkout.json()["payment"]["masked_instrument"] == "SBI NetBanking"

    # Wallet checkout on product 3
    client.post("/api/v1/cart/items", headers=cust_h, json={"product_id": 3, "quantity": 1})
    wallet_checkout = client.post(
        "/api/v1/orders/checkout",
        headers=cust_h,
        json={"payment_method": "wallet", "payment_details": {"wallet_provider": "PayTM Wallet"}},
    )
    assert wallet_checkout.status_code == 201, wallet_checkout.text
    assert wallet_checkout.json()["payment"]["masked_instrument"] == "PayTM Wallet"
