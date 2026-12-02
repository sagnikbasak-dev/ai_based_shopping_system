import tempfile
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
    Order,
    OrderItem,
    Product,
    User,
    UserInteraction,
    UserProfile,
)


@pytest.fixture(scope="module")
def ai_client():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_phase3.db"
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
        cust_consented = User(
            full_name="Sagnik Basak",
            email="sagnik@example.com",
            password_hash=pw,
            role="customer",
            preferred_language="en",
            personalization_consent=True,
            is_verified=True,
        )
        cust_opted_out = User(
            full_name="Rahul Verma",
            email="rahul@example.com",
            password_hash=pw,
            role="customer",
            preferred_language="hi",
            personalization_consent=False,
            is_verified=True,
        )
        cust_cold_start = User(
            full_name="New Shopper",
            email="newuser@example.com",
            password_hash=pw,
            role="customer",
            preferred_language="en",
            personalization_consent=True,
            is_verified=True,
        )
        seller = User(
            full_name="TechNova Seller",
            email="seller.tech@example.com",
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
        db.add_all([cust_consented, cust_opted_out, cust_cold_start, seller, admin])
        db.flush()

        db.add(
            UserProfile(
                user_id=cust_consented.id,
                preferred_categories=["Electronics"],
                budget_min=500.0,
                budget_max=15000.0,
            )
        )
        db.add(UserProfile(user_id=cust_cold_start.id, preferred_categories=[]))
        db.add(UserProfile(user_id=seller.id, store_name="TechNova Retail"))

        cat_elec = Category(name="Electronics", slug="electronics", display_order=1)
        cat_groc = Category(name="Groceries", slug="groceries", display_order=2)
        db.add_all([cat_elec, cat_groc])
        db.flush()

        p_sony = Product(
            seller_id=seller.id,
            category_id=cat_elec.id,
            sku="ELEC-SONY-XM5",
            title="Sony WH-1000XM5 Wireless ANC Headphones",
            slug="sony-wh-1000xm5",
            brand="Sony",
            short_description="Flagship active noise cancelling wireless headphones.",
            description="30-hour battery life, multipoint Bluetooth, premium ANC.",
            mrp=34990.0,
            price=26990.0,
            tax_rate_percent=18.0,
            stock_quantity=15,
            low_stock_threshold=5,
            specifications_json={"Battery Life": "30h", "ANC": "Active", "Weight": "250g"},
            tags_json=["headphones", "wireless", "anc", "bluetooth", "audio"],
            image_url="https://placehold.co/600x400",
            avg_rating=4.9,
            review_count=10,
        )
        p_boat = Product(
            seller_id=seller.id,
            category_id=cat_elec.id,
            sku="ELEC-BOAT-550",
            title="boAt Rockerz 550 Wireless Headphones",
            slug="boat-rockerz-550",
            brand="boAt",
            short_description="Budget wireless over-ear headphones.",
            description="20-hour battery playback, deep bass, passive isolation.",
            mrp=4999.0,
            price=1999.0,
            tax_rate_percent=18.0,
            stock_quantity=4,
            low_stock_threshold=10,
            specifications_json={"Battery Life": "20h", "ANC": "Passive", "Weight": "245g"},
            tags_json=["headphones", "wireless", "budget", "audio"],
            image_url="https://placehold.co/600x400",
            avg_rating=4.3,
            review_count=8,
        )
        p_mouse = Product(
            seller_id=seller.id,
            category_id=cat_elec.id,
            sku="ELEC-LOGI-MX3S",
            title="Logitech MX Master 3S Wireless Mouse",
            slug="logitech-mx-master-3s",
            brand="Logitech",
            short_description="Silent ergonomic wireless coding mouse.",
            description="8000 DPI sensor, Bluetooth, multi-device flow.",
            mrp=11995.0,
            price=8995.0,
            tax_rate_percent=18.0,
            stock_quantity=20,
            low_stock_threshold=5,
            specifications_json={"Sensor": "8000 DPI", "Weight": "141g"},
            tags_json=["mouse", "wireless", "ergonomic", "coding"],
            image_url="https://placehold.co/600x400",
            avg_rating=4.8,
            review_count=6,
        )
        p_tea = Product(
            seller_id=seller.id,
            category_id=cat_groc.id,
            sku="GROC-TEA-DARJ",
            title="Darjeeling First Flush Organic Tea",
            slug="darjeeling-organic-tea",
            brand="Happy Valley",
            short_description="Fresh whole-leaf Darjeeling tea.",
            description="Single-estate organic black tea.",
            mrp=650.0,
            price=520.0,
            tax_rate_percent=5.0,
            stock_quantity=30,
            low_stock_threshold=10,
            specifications_json={"Net Weight": "250g"},
            tags_json=["tea", "organic", "darjeeling", "groceries"],
            image_url="https://placehold.co/600x400",
            avg_rating=4.7,
            review_count=5,
        )
        db.add_all([p_sony, p_boat, p_mouse, p_tea])
        db.flush()

        # Interactions & purchase history for Sagnik and a peer shopper
        ord1 = Order(
            order_number="ORD-TEST-01",
            user_id=cust_consented.id,
            shipping_address_json={"city": "Kolkata"},
            subtotal=26990.0,
            total_amount=31848.2,
            payment_method="upi",
            payment_status="paid",
            order_status="delivered",
        )
        db.add(ord1)
        db.flush()
        db.add(
            OrderItem(
                order_id=ord1.id,
                product_id=p_sony.id,
                seller_id=seller.id,
                product_title_snapshot=p_sony.title,
                unit_price=p_sony.price,
                tax_rate_percent=18.0,
                quantity=1,
                line_total=p_sony.price,
            )
        )
        db.add_all(
            [
                UserInteraction(user_id=cust_consented.id, product_id=p_sony.id, event_type="purchase", weight=5.0),
                UserInteraction(user_id=cust_opted_out.id, product_id=p_sony.id, event_type="view", weight=1.0),
                UserInteraction(user_id=cust_opted_out.id, product_id=p_mouse.id, event_type="add_to_cart", weight=3.0),
            ]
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


def _token_header(client: TestClient, email: str) -> dict:
    res = client.post("/api/v1/auth/login", json={"identifier": email, "password": "Demo@1234"})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_keyword_nl_voice_and_image_search(ai_client: TestClient):
    # NL query with budget constraint: "wireless headphones under 5000"
    nl_resp = ai_client.get("/api/v1/search", params={"q": "wireless headphones under 5000"})
    assert nl_resp.status_code == 200
    data = nl_resp.json()
    assert data["mode"] == "keyword_nl"
    assert data["intent"]["max_price"] == 5000.0
    assert data["intent"]["detected_category"] == "electronics"
    assert data["total_results"] == 1
    assert data["results"][0]["product"]["sku"] == "ELEC-BOAT-550"

    # Voice search in Bengali ("দারজিলিং চা" -> normalized tea)
    voice_resp = ai_client.post(
        "/api/v1/search/voice",
        json={"transcript": "সস্তা হেডফোন under 5000", "language": "bn"},
    )
    assert voice_resp.status_code == 200
    v_data = voice_resp.json()
    assert v_data["mode"] == "voice"
    assert v_data["total_results"] >= 1
    assert v_data["results"][0]["product"]["sku"] == "ELEC-BOAT-550"

    # Image search valid PNG
    img_ok = ai_client.post(
        "/api/v1/search/image",
        files={"file": ("wireless_headphones.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
        data={"hint_tags": "audio, wireless"},
    )
    assert img_ok.status_code == 200
    i_data = img_ok.json()
    assert i_data["mode"] == "image"
    assert "headphones" in i_data["detected_labels"]
    assert i_data["total_results"] >= 1

    # Image search unsupported format -> 400
    img_bad = ai_client.post(
        "/api/v1/search/image",
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert img_bad.status_code == 400


def test_recommendations_reasons_cold_start_consent_and_error_fallback(ai_client: TestClient):
    consented_h = _token_header(ai_client, "sagnik@example.com")
    opted_out_h = _token_header(ai_client, "rahul@example.com")
    cold_h = _token_header(ai_client, "newuser@example.com")

    # 1. Personalized hybrid recommendations for consented user with history
    rec_resp = ai_client.get("/api/v1/recommendations", headers=consented_h)
    assert rec_resp.status_code == 200
    r_data = rec_resp.json()
    assert r_data["personalized"] is True
    assert r_data["fallback_used"] is False
    assert len(r_data["items"]) >= 1
    assert all(item["reason"] for item in r_data["items"])

    # 2. Opted-out user gets popular_fallback (privacy respected)
    opt_resp = ai_client.get("/api/v1/recommendations", headers=opted_out_h).json()
    assert opt_resp["personalized"] is False
    assert all(item["strategy"] == "popular_fallback" for item in opt_resp["items"])

    # 3. Cold-start user (no history/preferences) gets popular_fallback
    cold_resp = ai_client.get("/api/v1/recommendations", headers=cold_h).json()
    assert cold_resp["personalized"] is False
    assert all(item["strategy"] == "popular_fallback" for item in cold_resp["items"])

    # 4. Simulated AI scoring failure -> automatic fallback without error
    err_resp = ai_client.get(
        "/api/v1/recommendations",
        headers=consented_h,
        params={"simulate_ai_error": True},
    )
    assert err_resp.status_code == 200
    e_data = err_resp.json()
    assert e_data["fallback_used"] is True
    assert "popular items" in e_data["fallback_reason"].lower()
    assert len(e_data["items"]) >= 1

    # 5. Budget-aware alternatives to Sony WH-1000XM5 (id=1)
    alt_resp = ai_client.get("/api/v1/recommendations/alternatives/1", params={"max_budget": 10000})
    assert alt_resp.status_code == 200
    alts = alt_resp.json()["items"]
    assert any(a["product"]["sku"] == "ELEC-BOAT-550" for a in alts)
    assert all(a["strategy"] == "budget_alternative" for a in alts)

    # 6. Interaction logging respects consent
    assert ai_client.post(
        "/api/v1/interactions",
        headers=opted_out_h,
        json={"product_id": 1, "event_type": "click"},
    ).json()["recorded"] is False
    assert ai_client.post(
        "/api/v1/interactions",
        headers=consented_h,
        json={"product_id": 2, "event_type": "click"},
    ).json()["recorded"] is True


def test_comparison_aggregation_and_ai_chatbot(ai_client: TestClient):
    cust_h = _token_header(ai_client, "sagnik@example.com")

    # Enriched side-by-side comparison
    cmp_resp = ai_client.get("/api/v1/products/compare", params={"ids": "1,2"})
    assert cmp_resp.status_code == 200
    c_data = cmp_resp.json()
    assert c_data["best_price_product_id"] == 2
    assert c_data["highest_rated_product_id"] == 1
    assert "Battery Life" in c_data["differences_only_keys"]
    assert "Lowest price" in c_data["summary"]

    # Create chat session
    sess = ai_client.post(
        "/api/v1/chat/sessions",
        headers=cust_h,
        json={"title": "Headphone Advice", "language": "en"},
    )
    assert sess.status_code == 201
    sid = sess.json()["id"]

    # Budget search message -> returns product links
    msg1 = ai_client.post(
        f"/api/v1/chat/sessions/{sid}/messages",
        headers=cust_h,
        json={"content": "Suggest wireless headphones under 5000"},
    )
    assert msg1.status_code == 200
    m1 = msg1.json()
    assert m1["assistant_message"]["intent"] == "product_recommendation"
    assert len(m1["assistant_message"]["suggested_products"]) >= 1
    assert m1["assistant_message"]["suggested_products"][0]["url"].startswith("/products/")

    # Comparison message
    msg2 = ai_client.post(
        f"/api/v1/chat/sessions/{sid}/messages",
        headers=cust_h,
        json={"content": "Compare 1 and 2"},
    )
    assert msg2.status_code == 200
    assert msg2.json()["assistant_message"]["intent"] == "product_comparison"

    # Simulated timeout fallback
    msg3 = ai_client.post(
        f"/api/v1/chat/sessions/{sid}/messages",
        headers=cust_h,
        json={"content": "Tell me about headphones", "simulate_timeout": True},
    )
    assert msg3.status_code == 200
    assert msg3.json()["fallback_used"] is True
    assert msg3.json()["escalated_to_human"] is True


def test_seller_demand_predictions_and_admin_overview(ai_client: TestClient):
    seller_h = _token_header(ai_client, "seller.tech@example.com")
    admin_h = _token_header(ai_client, "admin@example.com")

    dash = ai_client.get("/api/v1/seller/dashboard", headers=seller_h)
    assert dash.status_code == 200
    d_data = dash.json()
    assert d_data["kpis"]["low_stock_count"] == 1
    assert d_data["low_stock_alerts"][0]["sku"] == "ELEC-BOAT-550"
    assert len(d_data["demand_forecasts"]) == 4
    assert any(f["restock_recommended"] is True for f in d_data["demand_forecasts"])

    overview = ai_client.get("/api/v1/admin/overview", headers=admin_h)
    assert overview.status_code == 200
    o_data = overview.json()
    assert o_data["users"]["customers"] == 3
    assert o_data["orders"]["total_gmv"] > 0
    assert "Electronics" in o_data["category_sales"]
