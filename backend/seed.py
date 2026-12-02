"""Idempotent seed script populating D1–D6 data stores for Phase 1 & 2 testing."""

from datetime import datetime, timedelta, timezone

from app.core.database import SessionLocal, init_db
from app.core.security import hash_password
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


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def seed_database() -> None:
    init_db()
    db = SessionLocal()
    try:
        if db.query(User).count() > 0:
            print("Database already seeded. Skipping duplicate inserts.")
            return

        demo_pw_hash = hash_password("Demo@1234")
        t0 = now_utc()

        # ------------------------------------------------------------------
        # D1: Users, Profiles, Addresses, OTPs, Notification Logs
        # ------------------------------------------------------------------
        sagnik = User(
            full_name="Sagnik Basak",
            email="sagnik@example.com",
            phone="+919830011223",
            password_hash=demo_pw_hash,
            role="customer",
            preferred_language="en",
            personalization_consent=True,
            is_verified=True,
        )
        ananya = User(
            full_name="Ananya Chatterjee",
            email="ananya@example.com",
            phone="+919830044556",
            password_hash=demo_pw_hash,
            role="customer",
            preferred_language="bn",
            personalization_consent=True,
            is_verified=True,
        )
        rahul = User(
            full_name="Rahul Verma",
            email="rahul@example.com",
            phone="+919811122334",
            password_hash=demo_pw_hash,
            role="customer",
            preferred_language="hi",
            personalization_consent=False,  # Opted out of AI personalization (SRS 3.3.8)
            is_verified=True,
        )
        seller_tech = User(
            full_name="Arjun Mehta",
            email="seller.tech@example.com",
            phone="+919820077889",
            password_hash=demo_pw_hash,
            role="seller",
            preferred_language="en",
            personalization_consent=True,
            is_verified=True,
        )
        seller_lifestyle = User(
            full_name="Priya Nair",
            email="seller.lifestyle@example.com",
            phone="+919845099001",
            password_hash=demo_pw_hash,
            role="seller",
            preferred_language="en",
            personalization_consent=True,
            is_verified=True,
        )
        admin_user = User(
            full_name="System Administrator",
            email="admin@example.com",
            phone="+919900000001",
            password_hash=demo_pw_hash,
            role="admin",
            preferred_language="en",
            personalization_consent=True,
            is_verified=True,
        )

        db.add_all([sagnik, ananya, rahul, seller_tech, seller_lifestyle, admin_user])
        db.flush()

        db.add_all(
            [
                UserProfile(
                    user_id=sagnik.id,
                    preferred_categories=["Electronics", "Books & Stationery"],
                    budget_min=500.0,
                    budget_max=25000.0,
                    preferred_payment_method="upi",
                ),
                UserProfile(
                    user_id=ananya.id,
                    preferred_categories=["Fashion", "Groceries"],
                    budget_min=300.0,
                    budget_max=6000.0,
                    preferred_payment_method="card",
                ),
                UserProfile(
                    user_id=rahul.id,
                    preferred_categories=[],
                    budget_min=200.0,
                    budget_max=5000.0,
                    preferred_payment_method="cod",
                ),
                UserProfile(
                    user_id=seller_tech.id,
                    store_name="TechNova Retail",
                    gst_number="19AABCT1234F1Z5",
                    preferred_categories=["Electronics"],
                ),
                UserProfile(
                    user_id=seller_lifestyle.id,
                    store_name="BazaarFresh & Styles",
                    gst_number="19AABCB5678K1Z2",
                    preferred_categories=["Fashion", "Groceries", "Books & Stationery"],
                ),
            ]
        )

        addr_sagnik = UserAddress(
            user_id=sagnik.id,
            label="Home",
            recipient_name="Sagnik Basak",
            phone="+919830011223",
            line1="Sector V, Salt Lake",
            line2="Near Techno Main Campus",
            city="Kolkata",
            state="West Bengal",
            postal_code="700091",
            is_default=True,
        )
        addr_ananya = UserAddress(
            user_id=ananya.id,
            label="Home",
            recipient_name="Ananya Chatterjee",
            phone="+919830044556",
            line1="42B Ballygunge Circular Road",
            city="Kolkata",
            state="West Bengal",
            postal_code="700019",
            is_default=True,
        )
        addr_rahul = UserAddress(
            user_id=rahul.id,
            label="Work",
            recipient_name="Rahul Verma",
            phone="+919811122334",
            line1="18 Connaught Place",
            city="New Delhi",
            state="Delhi",
            postal_code="110001",
            is_default=True,
        )
        db.add_all([addr_sagnik, addr_ananya, addr_rahul])

        db.add(
            OTPVerification(
                user_id=sagnik.id,
                identifier=sagnik.email,
                otp_code="482910",
                purpose="register",
                is_used=True,
                expires_at=t0 + timedelta(minutes=10),
            )
        )

        # ------------------------------------------------------------------
        # D3: Categories, Products, Offers, Reviews
        # ------------------------------------------------------------------
        cat_elec = Category(
            name="Electronics",
            slug="electronics",
            description="Audio, laptops, wearables, and smart accessories",
            icon_name="Cpu",
            display_order=1,
        )
        cat_fashion = Category(
            name="Fashion",
            slug="fashion",
            description="Apparel, footwear, and everyday style",
            icon_name="Shirt",
            display_order=2,
        )
        cat_groceries = Category(
            name="Groceries",
            slug="groceries",
            description="Fresh staples, teas, snacks, and pantry essentials",
            icon_name="ShoppingBasket",
            display_order=3,
        )
        cat_books = Category(
            name="Books & Stationery",
            slug="books-stationery",
            description="Textbooks, fiction, notebooks, and study kits",
            icon_name="BookOpen",
            display_order=4,
        )
        db.add_all([cat_elec, cat_fashion, cat_groceries, cat_books])
        db.flush()

        products_data = [
            # Electronics (seller_tech)
            {
                "seller_id": seller_tech.id,
                "category_id": cat_elec.id,
                "sku": "ELEC-SONY-XM5",
                "title": "Sony WH-1000XM5 Wireless ANC Headphones",
                "slug": "sony-wh-1000xm5-wireless-anc-headphones",
                "brand": "Sony",
                "short_description": "Industry-leading noise cancellation with 30-hour battery life.",
                "description": "Over-ear Bluetooth headphones featuring dual noise-canceling processors, multipoint pairing, and crystal-clear call quality.",
                "mrp": 34990.0,
                "price": 26990.0,
                "tax_rate_percent": 18.0,
                "stock_quantity": 18,
                "low_stock_threshold": 5,
                "specifications_json": {
                    "Battery Life": "30 hours",
                    "Connectivity": "Bluetooth 5.2, USB-C",
                    "Noise Cancellation": "Active (8 Mics)",
                    "Weight": "250 g",
                    "Warranty": "1 Year",
                },
                "tags_json": ["headphones", "wireless", "anc", "bluetooth", "audio", "music", "sony"],
                "image_url": "https://placehold.co/600x400/1e293b/f8fafc?text=Sony+WH-1000XM5",
                "avg_rating": 4.8,
                "review_count": 2,
            },
            {
                "seller_id": seller_tech.id,
                "category_id": cat_elec.id,
                "sku": "ELEC-BOAT-550",
                "title": "boAt Rockerz 550 ANC Budget Headphones",
                "slug": "boat-rockerz-550-anc-budget-headphones",
                "brand": "boAt",
                "short_description": "Affordable wireless over-ear headphones with deep bass.",
                "description": "Designed for daily commutes and study sessions with 20-hour playback, physical noise isolation, and fast charging.",
                "mrp": 4999.0,
                "price": 1999.0,
                "tax_rate_percent": 18.0,
                "stock_quantity": 6,  # Near low stock threshold for alert
                "low_stock_threshold": 10,
                "specifications_json": {
                    "Battery Life": "20 hours",
                    "Connectivity": "Bluetooth 5.0, AUX",
                    "Noise Cancellation": "Passive Isolation",
                    "Weight": "245 g",
                    "Warranty": "1 Year",
                },
                "tags_json": ["headphones", "wireless", "budget", "bluetooth", "audio", "boat"],
                "image_url": "https://placehold.co/600x400/0f172a/38bdf8?text=boAt+Rockerz+550",
                "avg_rating": 4.2,
                "review_count": 1,
            },
            {
                "seller_id": seller_tech.id,
                "category_id": cat_elec.id,
                "sku": "ELEC-LOGI-MX3S",
                "title": "Logitech MX Master 3S Ergonomic Mouse",
                "slug": "logitech-mx-master-3s-ergonomic-mouse",
                "brand": "Logitech",
                "short_description": "8000 DPI silent wireless mouse for coding and productivity.",
                "description": "MagSpeed electromagnetic scrolling, quiet tactile clicks, and multi-device Flow across up to 3 computers.",
                "mrp": 11995.0,
                "price": 8995.0,
                "tax_rate_percent": 18.0,
                "stock_quantity": 24,
                "low_stock_threshold": 8,
                "specifications_json": {
                    "Sensor": "8000 DPI Darkfield",
                    "Connectivity": "Bluetooth / Logi Bolt",
                    "Battery Life": "70 days",
                    "Weight": "141 g",
                    "Warranty": "1 Year",
                },
                "tags_json": ["mouse", "wireless", "ergonomic", "coding", "productivity", "logitech"],
                "image_url": "https://placehold.co/600x400/334155/f1f5f9?text=Logitech+MX+Master+3S",
                "avg_rating": 4.9,
                "review_count": 1,
            },
            {
                "seller_id": seller_tech.id,
                "category_id": cat_elec.id,
                "sku": "ELEC-WATCH-FIT3",
                "title": "Amazfit Active AMOLED Smartwatch",
                "slug": "amazfit-active-amoled-smartwatch",
                "brand": "Amazfit",
                "short_description": "1.75-inch AMOLED display with GPS and 14-day battery.",
                "description": "Lightweight fitness smartwatch featuring built-in GPS, heart-rate and SpO2 monitoring, and Bluetooth calling.",
                "mrp": 14999.0,
                "price": 9999.0,
                "tax_rate_percent": 18.0,
                "stock_quantity": 14,
                "low_stock_threshold": 5,
                "specifications_json": {
                    "Display": "1.75-inch AMOLED",
                    "Battery Life": "14 days",
                    "Water Resistance": "5 ATM",
                    "GPS": "Built-in 5-satellite",
                    "Warranty": "1 Year",
                },
                "tags_json": ["smartwatch", "fitness", "wearable", "amoled", "gps", "watch"],
                "image_url": "https://placehold.co/600x400/1e1b4b/e0e7ff?text=Amazfit+Smartwatch",
                "avg_rating": 4.5,
                "review_count": 1,
            },
            # Fashion (seller_lifestyle)
            {
                "seller_id": seller_lifestyle.id,
                "category_id": cat_fashion.id,
                "sku": "FASH-KURTA-IND",
                "title": "FabIndia Handloom Cotton Kurta",
                "slug": "fabindia-handloom-cotton-kurta",
                "brand": "FabIndia",
                "short_description": "Breathable 100% pure cotton regular-fit festive kurta.",
                "description": "Handwoven cotton kurta tailored for comfort in humid climates, featuring mandarin collar and side pockets.",
                "mrp": 2499.0,
                "price": 1799.0,
                "tax_rate_percent": 5.0,
                "stock_quantity": 35,
                "low_stock_threshold": 10,
                "specifications_json": {
                    "Fabric": "100% Handloom Cotton",
                    "Fit": "Regular Fit",
                    "Sleeve": "Full Sleeve",
                    "Care": "Gentle Machine Wash",
                    "Origin": "India",
                },
                "tags_json": ["kurta", "cotton", "ethnic", "fashion", "menswear", "handloom"],
                "image_url": "https://placehold.co/600x400/7c2d12/fef3c7?text=Handloom+Kurta",
                "avg_rating": 4.6,
                "review_count": 1,
            },
            {
                "seller_id": seller_lifestyle.id,
                "category_id": cat_fashion.id,
                "sku": "FASH-SAREE-TANT",
                "title": "Bengal Tant Pure Cotton Saree",
                "slug": "bengal-tant-pure-cotton-saree",
                "brand": "Tantuja",
                "short_description": "Traditional crisp Bengal Tant saree with woven zari border.",
                "description": "Authentic Santipur handloom cotton saree ideal for daytime wear and cultural occasions.",
                "mrp": 3200.0,
                "price": 2350.0,
                "tax_rate_percent": 5.0,
                "stock_quantity": 8,  # Low stock
                "low_stock_threshold": 10,
                "specifications_json": {
                    "Fabric": "Pure Cotton Tant",
                    "Length": "5.5m + Blouse Piece",
                    "Weave": "Santipur Handloom",
                    "Care": "Hand Wash Cold",
                },
                "tags_json": ["saree", "tant", "bengali", "cotton", "fashion", "womenswear"],
                "image_url": "https://placehold.co/600x400/881337/ffe4e6?text=Bengal+Tant+Saree",
                "avg_rating": 4.8,
                "review_count": 1,
            },
            {
                "seller_id": seller_lifestyle.id,
                "category_id": cat_fashion.id,
                "sku": "FASH-SHOE-RUN",
                "title": "Campus Nitro Cloud Running Shoes",
                "slug": "campus-nitro-cloud-running-shoes",
                "brand": "Campus",
                "short_description": "Lightweight breathable mesh sneakers for daily runs.",
                "description": "Cushioned EVA sole with anti-skid rubber traction designed for road running and walking.",
                "mrp": 2999.0,
                "price": 1699.0,
                "tax_rate_percent": 12.0,
                "stock_quantity": 40,
                "low_stock_threshold": 10,
                "specifications_json": {
                    "Upper Material": "Knitted Mesh",
                    "Sole": "EVA Foam + Rubber",
                    "Closure": "Lace-Up",
                    "Weight": "270 g per shoe",
                },
                "tags_json": ["shoes", "sneakers", "running", "footwear", "sports", "fashion"],
                "image_url": "https://placehold.co/600x400/064e3b/d1fae5?text=Running+Shoes",
                "avg_rating": 4.3,
                "review_count": 0,
            },
            {
                "seller_id": seller_lifestyle.id,
                "category_id": cat_fashion.id,
                "sku": "FASH-BAG-LAP",
                "title": "Wildcraft 28L Waterproof Laptop Backpack",
                "slug": "wildcraft-28l-waterproof-laptop-backpack",
                "brand": "Wildcraft",
                "short_description": "Padded 15.6-inch laptop compartment with rain cover.",
                "description": "Durable everyday campus and travel backpack with ergonomic shoulder straps and organizer pockets.",
                "mrp": 2799.0,
                "price": 1499.0,
                "tax_rate_percent": 18.0,
                "stock_quantity": 25,
                "low_stock_threshold": 8,
                "specifications_json": {
                    "Capacity": "28 Litres",
                    "Laptop Fit": "Up to 15.6 inch",
                    "Material": "Ripstop Nylon",
                    "Waterproof": "Includes Rain Cover",
                },
                "tags_json": ["backpack", "bag", "laptop", "college", "travel", "fashion"],
                "image_url": "https://placehold.co/600x400/1e3a8a/dbeafe?text=Laptop+Backpack",
                "avg_rating": 4.4,
                "review_count": 0,
            },
            # Groceries (seller_lifestyle)
            {
                "seller_id": seller_lifestyle.id,
                "category_id": cat_groceries.id,
                "sku": "GROC-TEA-DARJ",
                "title": "Darjeeling First Flush Organic Leaf Tea (250g)",
                "slug": "darjeeling-first-flush-organic-leaf-tea-250g",
                "brand": "Happy Valley",
                "short_description": "Single-estate floral aroma whole-leaf Darjeeling tea.",
                "description": "Hand-plucked spring harvest loose-leaf tea packed in an airtight tin for lasting freshness.",
                "mrp": 650.0,
                "price": 520.0,
                "tax_rate_percent": 5.0,
                "stock_quantity": 55,
                "low_stock_threshold": 15,
                "is_returnable": False,
                "return_window_days": 0,
                "specifications_json": {
                    "Net Weight": "250 g",
                    "Type": "Whole Leaf Black Tea",
                    "Certification": "India Organic",
                    "Origin": "Darjeeling, West Bengal",
                },
                "tags_json": ["tea", "darjeeling", "organic", "beverage", "groceries"],
                "image_url": "https://placehold.co/600x400/14532d/dcfce7?text=Darjeeling+Tea",
                "avg_rating": 4.9,
                "review_count": 1,
            },
            {
                "seller_id": seller_lifestyle.id,
                "category_id": cat_groceries.id,
                "sku": "GROC-RICE-GOB",
                "title": "Gobindobhog Aromatic Rice (5 kg)",
                "slug": "gobindobhog-aromatic-rice-5kg",
                "brand": "Bengal Harvest",
                "short_description": "Short-grain sweet buttery aromatic rice from Burdwan.",
                "description": "Aged traditional Gobindobhog rice ideal for pulao, khichuri, and payesh.",
                "mrp": 750.0,
                "price": 625.0,
                "tax_rate_percent": 5.0,
                "stock_quantity": 30,
                "low_stock_threshold": 10,
                "is_returnable": False,
                "return_window_days": 0,
                "specifications_json": {
                    "Net Weight": "5 kg",
                    "Grain": "Short Grain Aromatic",
                    "Shelf Life": "12 Months",
                    "Origin": "Purba Bardhaman",
                },
                "tags_json": ["rice", "gobindobhog", "staples", "bengali", "groceries"],
                "image_url": "https://placehold.co/600x400/713f12/fef9c3?text=Gobindobhog+Rice",
                "avg_rating": 4.7,
                "review_count": 0,
            },
            {
                "seller_id": seller_lifestyle.id,
                "category_id": cat_groceries.id,
                "sku": "GROC-HONEY-SUND",
                "title": "Sundarban Wild Forest Raw Honey (500g)",
                "slug": "sundarban-wild-forest-raw-honey-500g",
                "brand": "ForestPure",
                "short_description": "Unprocessed multi-floral raw honey sourced from Sundarbans.",
                "description": "NMR-tested pure raw honey with zero added sugar or artificial preservatives.",
                "mrp": 499.0,
                "price": 399.0,
                "tax_rate_percent": 5.0,
                "stock_quantity": 42,
                "low_stock_threshold": 10,
                "is_returnable": False,
                "return_window_days": 0,
                "specifications_json": {
                    "Net Weight": "500 g",
                    "Purity": "100% Raw & Unheated",
                    "Packaging": "Glass Jar",
                    "Shelf Life": "18 Months",
                },
                "tags_json": ["honey", "organic", "raw", "healthy", "groceries"],
                "image_url": "https://placehold.co/600x400/92400e/fef3c7?text=Sundarban+Honey",
                "avg_rating": 4.6,
                "review_count": 0,
            },
            {
                "seller_id": seller_lifestyle.id,
                "category_id": cat_groceries.id,
                "sku": "GROC-OATS-MUES",
                "title": "True Elements Millet Fruit & Nut Muesli (1 kg)",
                "slug": "true-elements-millet-muesli-1kg",
                "brand": "True Elements",
                "short_description": "Zero-refined-sugar breakfast muesli with almonds and berries.",
                "description": "High-fibre breakfast mix combining rolled oats, ragi, jowar flakes, and roasted seeds.",
                "mrp": 599.0,
                "price": 469.0,
                "tax_rate_percent": 5.0,
                "stock_quantity": 22,
                "low_stock_threshold": 8,
                "is_returnable": False,
                "return_window_days": 0,
                "specifications_json": {
                    "Net Weight": "1 kg",
                    "Protein per 100g": "11.5 g",
                    "Added Sugar": "None (Raw Honey sweetened)",
                },
                "tags_json": ["oats", "muesli", "breakfast", "healthy", "groceries"],
                "image_url": "https://placehold.co/600x400/3f6212/ecfccb?text=Millet+Muesli",
                "avg_rating": 4.5,
                "review_count": 0,
            },
            # Books & Stationery (seller_lifestyle)
            {
                "seller_id": seller_lifestyle.id,
                "category_id": cat_books.id,
                "sku": "BOOK-PRESSMAN-SE",
                "title": "Software Engineering: A Practitioner's Approach (9th Ed)",
                "slug": "software-engineering-practitioners-approach-9e",
                "brand": "McGraw Hill",
                "short_description": "Classic SRS, SDLC, DFD, and agile engineering textbook.",
                "description": "Comprehensive textbook by Roger S. Pressman & Bruce Maxim covering requirements engineering, modeling, testing, and project management.",
                "mrp": 995.0,
                "price": 780.0,
                "tax_rate_percent": 0.0,
                "stock_quantity": 16,
                "low_stock_threshold": 5,
                "specifications_json": {
                    "Authors": "Roger S. Pressman, Bruce R. Maxim",
                    "Edition": "9th Edition",
                    "Binding": "Paperback",
                    "Pages": "704",
                    "Language": "English",
                },
                "tags_json": ["book", "software engineering", "srs", "textbook", "computer science"],
                "image_url": "https://placehold.co/600x400/312e81/e0e7ff?text=Software+Engineering",
                "avg_rating": 4.9,
                "review_count": 1,
            },
            {
                "seller_id": seller_lifestyle.id,
                "category_id": cat_books.id,
                "sku": "BOOK-DESIGN-ML",
                "title": "Designing Machine Learning Systems",
                "slug": "designing-machine-learning-systems",
                "brand": "O'Reilly",
                "short_description": "Iterative guide to production recommender and ML pipelines.",
                "description": "By Chip Huyen. Covers feature engineering, recommendation engines, drift detection, and scalable deployment.",
                "mrp": 1450.0,
                "price": 1190.0,
                "tax_rate_percent": 0.0,
                "stock_quantity": 12,
                "low_stock_threshold": 5,
                "specifications_json": {
                    "Author": "Chip Huyen",
                    "Publisher": "O'Reilly Media",
                    "Binding": "Paperback",
                    "Pages": "386",
                    "Language": "English",
                },
                "tags_json": ["book", "machine learning", "ai", "recommendations", "oreilly"],
                "image_url": "https://placehold.co/600x400/4c1d95/ede9fe?text=Designing+ML+Systems",
                "avg_rating": 4.8,
                "review_count": 0,
            },
            {
                "seller_id": seller_lifestyle.id,
                "category_id": cat_books.id,
                "sku": "STAT-NOTEBOOK-DOT",
                "title": "Factor Notes Dotted Hardcover Journal (A5, 120 GSM)",
                "slug": "factor-notes-dotted-hardcover-journal-a5",
                "brand": "Factor Notes",
                "short_description": "Fountain-pen friendly 192-page dot-grid notebook.",
                "description": "Lay-flat thread-bound A5 notebook with bookmark ribbon and elastic band for architecture sketches and notes.",
                "mrp": 449.0,
                "price": 349.0,
                "tax_rate_percent": 12.0,
                "stock_quantity": 4,  # Critical low stock alert
                "low_stock_threshold": 10,
                "specifications_json": {
                    "Size": "A5 (14.8 x 21 cm)",
                    "Paper GSM": "120 GSM Ivory",
                    "Ruling": "Dotted Grid (5mm)",
                    "Pages": "192",
                },
                "tags_json": ["notebook", "journal", "stationery", "dotted", "writing"],
                "image_url": "https://placehold.co/600x400/374151/f9fafb?text=Dotted+Journal+A5",
                "avg_rating": 4.7,
                "review_count": 0,
            },
            {
                "seller_id": seller_lifestyle.id,
                "category_id": cat_books.id,
                "sku": "BOOK-FELUDA-COMP",
                "title": "Complete Adventures of Feluda (Vol. 1)",
                "slug": "complete-adventures-of-feluda-vol-1",
                "brand": "Penguin India",
                "short_description": "Satyajit Ray's iconic detective mysteries.",
                "description": "Translated timeless stories of Feluda, Topshe, and Jatayu across Kolkata, Darjeeling, and Rajasthan.",
                "mrp": 699.0,
                "price": 525.0,
                "tax_rate_percent": 0.0,
                "stock_quantity": 20,
                "low_stock_threshold": 5,
                "specifications_json": {
                    "Author": "Satyajit Ray",
                    "Publisher": "Penguin Books",
                    "Binding": "Paperback",
                    "Language": "English",
                },
                "tags_json": ["book", "feluda", "bengali", "fiction", "mystery", "satyajit ray"],
                "image_url": "https://placehold.co/600x400/7f1d1d/fee2e2?text=Feluda+Vol+1",
                "avg_rating": 4.9,
                "review_count": 1,
            },
        ]

        products = {}
        for pdata in products_data:
            prod = Product(**pdata)
            db.add(prod)
            db.flush()
            products[prod.sku] = prod

        # Offers
        db.add_all(
            [
                ProductOffer(
                    title="Welcome 10% Off All Orders",
                    promo_code="WELCOME10",
                    discount_type="percent",
                    discount_value=10.0,
                    min_order_amount=500.0,
                    is_personalized=False,
                    ends_at=t0 + timedelta(days=60),
                ),
                ProductOffer(
                    category_id=cat_elec.id,
                    title="Electronics TechFest Flat ₹1,000 Off",
                    promo_code="TECH1000",
                    discount_type="flat",
                    discount_value=1000.0,
                    min_order_amount=8000.0,
                    is_personalized=True,
                    ends_at=t0 + timedelta(days=30),
                ),
                ProductOffer(
                    product_id=products["ELEC-SONY-XM5"].id,
                    title="Personalized Audio Upgrade 5% Extra",
                    promo_code="AUDIO5",
                    discount_type="percent",
                    discount_value=5.0,
                    min_order_amount=10000.0,
                    is_personalized=True,
                    ends_at=t0 + timedelta(days=15),
                ),
            ]
        )

        # Reviews
        db.add_all(
            [
                ProductReview(
                    product_id=products["ELEC-SONY-XM5"].id,
                    user_id=sagnik.id,
                    rating=5,
                    title="Best ANC for coding and travel",
                    comment="Blocks out metro noise effortlessly and battery easily lasts a whole week.",
                    is_verified_purchase=True,
                ),
                ProductReview(
                    product_id=products["ELEC-BOAT-550"].id,
                    user_id=rahul.id,
                    rating=4,
                    title="Great value under ₹2,000",
                    comment="Solid build and comfortable ear cushions for the price.",
                    is_verified_purchase=True,
                ),
                ProductReview(
                    product_id=products["FASH-SAREE-TANT"].id,
                    user_id=ananya.id,
                    rating=5,
                    title="Authentic Santipur weave",
                    comment="Crisp cotton fabric and gorgeous border exactly as pictured.",
                    is_verified_purchase=True,
                ),
                ProductReview(
                    product_id=products["GROC-TEA-DARJ"].id,
                    user_id=ananya.id,
                    rating=5,
                    title="Fresh spring aroma",
                    comment="Very fragrant first flush tea, packaged cleanly in a tin.",
                    is_verified_purchase=True,
                ),
                ProductReview(
                    product_id=products["BOOK-PRESSMAN-SE"].id,
                    user_id=sagnik.id,
                    rating=5,
                    title="Essential for Software Engineering Lab",
                    comment="Clear DFD and SRS chapters with practical case studies.",
                    is_verified_purchase=True,
                ),
            ]
        )

        # ------------------------------------------------------------------
        # D4, D5, D6: Carts, Wishlists, Orders, Payments, Tracking, Returns
        # ------------------------------------------------------------------
        cart_sagnik = Cart(user_id=sagnik.id)
        cart_ananya = Cart(user_id=ananya.id)
        db.add_all([cart_sagnik, cart_ananya])
        db.flush()

        db.add_all(
            [
                CartItem(cart_id=cart_sagnik.id, product_id=products["ELEC-LOGI-MX3S"].id, quantity=1),
                CartItem(cart_id=cart_sagnik.id, product_id=products["STAT-NOTEBOOK-DOT"].id, quantity=2),
                CartItem(cart_id=cart_ananya.id, product_id=products["GROC-HONEY-SUND"].id, quantity=1),
            ]
        )

        db.add_all(
            [
                WishlistItem(user_id=sagnik.id, product_id=products["BOOK-DESIGN-ML"].id),
                WishlistItem(user_id=sagnik.id, product_id=products["ELEC-WATCH-FIT3"].id),
                WishlistItem(user_id=ananya.id, product_id=products["FASH-BAG-LAP"].id),
            ]
        )

        # Order 1: Delivered order for Sagnik (eligible for return demo)
        order1 = Order(
            order_number="ORD-2026-1001",
            user_id=sagnik.id,
            shipping_address_json={
                "recipient_name": "Sagnik Basak",
                "phone": "+919830011223",
                "line1": "Sector V, Salt Lake",
                "city": "Kolkata",
                "state": "West Bengal",
                "postal_code": "700091",
            },
            subtotal=27770.0,
            discount_amount=1000.0,
            tax_amount=4678.20,
            shipping_fee=0.0,
            total_amount=31448.20,
            applied_promo_code="TECH1000",
            payment_method="upi",
            payment_status="paid",
            order_status="delivered",
            expected_delivery_date=t0 - timedelta(days=2),
            created_at=t0 - timedelta(days=6),
        )
        db.add(order1)
        db.flush()

        oi1_a = OrderItem(
            order_id=order1.id,
            product_id=products["ELEC-SONY-XM5"].id,
            seller_id=seller_tech.id,
            product_title_snapshot=products["ELEC-SONY-XM5"].title,
            unit_price=26990.0,
            tax_rate_percent=18.0,
            quantity=1,
            line_total=26990.0,
        )
        oi1_b = OrderItem(
            order_id=order1.id,
            product_id=products["BOOK-PRESSMAN-SE"].id,
            seller_id=seller_lifestyle.id,
            product_title_snapshot=products["BOOK-PRESSMAN-SE"].title,
            unit_price=780.0,
            tax_rate_percent=0.0,
            quantity=1,
            line_total=780.0,
        )
        db.add_all([oi1_a, oi1_b])
        db.flush()

        db.add(
            PaymentTransaction(
                order_id=order1.id,
                user_id=sagnik.id,
                gateway_ref="PAYGW-UPI-20261001",
                method="upi",
                amount=31448.20,
                status="captured",
                masked_instrument="sagnik@okaxis",
                gateway_response_json={"rrn": "633419082211", "vpa": "sagnik@okaxis", "bank": "Axis Bank"},
            )
        )

        ship1 = DeliveryShipment(
            order_id=order1.id,
            partner_name="SwiftShip Express",
            tracking_number="SSE-KOL-990101",
            current_status="delivered",
            current_hub="Salt Lake Sector V Hub",
            estimated_delivery=t0 - timedelta(days=2),
        )
        db.add(ship1)
        db.flush()
        db.add_all(
            [
                DeliveryTrackingEvent(
                    shipment_id=ship1.id,
                    status="label_created",
                    location="Kolkata Fulfillment Center",
                    description="Shipment label generated and items packed.",
                    event_time=t0 - timedelta(days=5),
                ),
                DeliveryTrackingEvent(
                    shipment_id=ship1.id,
                    status="in_transit",
                    location="Kolkata Central Sort Hub",
                    description="Package departed sortation facility.",
                    event_time=t0 - timedelta(days=4),
                ),
                DeliveryTrackingEvent(
                    shipment_id=ship1.id,
                    status="delivered",
                    location="Sector V, Salt Lake, Kolkata",
                    description="Delivered to recipient Sagnik Basak.",
                    event_time=t0 - timedelta(days=2),
                ),
            ]
        )

        # Order 2: Out for delivery for Ananya (with return request on an older/completed scenario or active tracking)
        order2 = Order(
            order_number="ORD-2026-1002",
            user_id=ananya.id,
            shipping_address_json={
                "recipient_name": "Ananya Chatterjee",
                "phone": "+919830044556",
                "line1": "42B Ballygunge Circular Road",
                "city": "Kolkata",
                "state": "West Bengal",
                "postal_code": "700019",
            },
            subtotal=2870.0,
            discount_amount=287.0,
            tax_amount=129.15,
            shipping_fee=0.0,
            total_amount=2712.15,
            applied_promo_code="WELCOME10",
            payment_method="card",
            payment_status="paid",
            order_status="out_for_delivery",
            expected_delivery_date=t0 + timedelta(hours=6),
            created_at=t0 - timedelta(days=2),
        )
        db.add(order2)
        db.flush()
        db.add_all(
            [
                OrderItem(
                    order_id=order2.id,
                    product_id=products["FASH-SAREE-TANT"].id,
                    seller_id=seller_lifestyle.id,
                    product_title_snapshot=products["FASH-SAREE-TANT"].title,
                    unit_price=2350.0,
                    tax_rate_percent=5.0,
                    quantity=1,
                    line_total=2350.0,
                ),
                OrderItem(
                    order_id=order2.id,
                    product_id=products["GROC-TEA-DARJ"].id,
                    seller_id=seller_lifestyle.id,
                    product_title_snapshot=products["GROC-TEA-DARJ"].title,
                    unit_price=520.0,
                    tax_rate_percent=5.0,
                    quantity=1,
                    line_total=520.0,
                ),
            ]
        )
        db.add(
            PaymentTransaction(
                order_id=order2.id,
                user_id=ananya.id,
                gateway_ref="PAYGW-CARD-20261002",
                method="card",
                amount=2712.15,
                status="captured",
                masked_instrument="VISA **** 4242",
                gateway_response_json={"auth_code": "884120", "network": "VISA"},
            )
        )
        ship2 = DeliveryShipment(
            order_id=order2.id,
            partner_name="BharatParcel",
            tracking_number="BP-KOL-774502",
            current_status="out_for_delivery",
            current_hub="Ballygunge Local Delivery Hub",
            estimated_delivery=t0 + timedelta(hours=6),
        )
        db.add(ship2)
        db.flush()
        db.add_all(
            [
                DeliveryTrackingEvent(
                    shipment_id=ship2.id,
                    status="label_created",
                    location="Howrah Seller Warehouse",
                    description="Order packed and ready for dispatch.",
                    event_time=t0 - timedelta(days=2),
                ),
                DeliveryTrackingEvent(
                    shipment_id=ship2.id,
                    status="out_for_delivery",
                    location="Ballygunge Local Delivery Hub",
                    description="Delivery partner is on the way to your address.",
                    event_time=t0 - timedelta(hours=2),
                ),
            ]
        )

        # Order 3: Delivered COD order for Rahul with an open return request
        order3 = Order(
            order_number="ORD-2026-1003",
            user_id=rahul.id,
            shipping_address_json={
                "recipient_name": "Rahul Verma",
                "phone": "+919811122334",
                "line1": "18 Connaught Place",
                "city": "New Delhi",
                "state": "Delhi",
                "postal_code": "110001",
            },
            subtotal=1999.0,
            discount_amount=0.0,
            tax_amount=359.82,
            shipping_fee=49.0,
            total_amount=2407.82,
            payment_method="cod",
            payment_status="paid",
            order_status="return_requested",
            expected_delivery_date=t0 - timedelta(days=1),
            created_at=t0 - timedelta(days=4),
        )
        db.add(order3)
        db.flush()
        oi3 = OrderItem(
            order_id=order3.id,
            product_id=products["ELEC-BOAT-550"].id,
            seller_id=seller_tech.id,
            product_title_snapshot=products["ELEC-BOAT-550"].title,
            unit_price=1999.0,
            tax_rate_percent=18.0,
            quantity=1,
            line_total=1999.0,
        )
        db.add(oi3)
        db.flush()
        db.add(
            PaymentTransaction(
                order_id=order3.id,
                user_id=rahul.id,
                gateway_ref="PAYGW-COD-20261003",
                method="cod",
                amount=2407.82,
                status="captured",
                masked_instrument="Cash on Delivery",
                gateway_response_json={"collected_by": "SwiftShip Agent #41"},
            )
        )
        ship3 = DeliveryShipment(
            order_id=order3.id,
            partner_name="SwiftShip Express",
            tracking_number="SSE-DEL-552103",
            current_status="return_pickup",
            current_hub="Connaught Place Hub",
            estimated_delivery=t0 - timedelta(days=1),
        )
        db.add(ship3)
        db.flush()
        db.add(
            DeliveryTrackingEvent(
                shipment_id=ship3.id,
                status="delivered",
                location="Connaught Place, New Delhi",
                description="Cash collected & parcel delivered.",
                event_time=t0 - timedelta(days=1),
            )
        )
        db.add(
            ReturnRequest(
                order_id=order3.id,
                order_item_id=oi3.id,
                user_id=rahul.id,
                reason="Want upgrade to active noise cancellation model",
                comments="Product works fine, requesting return within 7-day window.",
                status="approved",
                refund_amount=2358.82,
                refund_status="initiated",
            )
        )

        # Notification logs (D1)
        db.add_all(
            [
                NotificationLog(
                    user_id=sagnik.id,
                    channel="email",
                    event_type="order_placed",
                    title="Order ORD-2026-1001 Delivered",
                    message="Your order ORD-2026-1001 has been delivered.",
                ),
                NotificationLog(
                    user_id=ananya.id,
                    channel="sms",
                    event_type="delivery_update",
                    title="Out for Delivery",
                    message="Order ORD-2026-1002 is out for delivery via BharatParcel.",
                ),
                NotificationLog(
                    user_id=seller_lifestyle.id,
                    channel="push",
                    event_type="low_stock_alert",
                    title="Low Stock Alert: Dotted Hardcover Journal",
                    message="Only 4 units left for STAT-NOTEBOOK-DOT (threshold 10).",
                ),
            ]
        )

        # ------------------------------------------------------------------
        # D2: User Interactions, Recommendations, Chat, Demand Forecasts, Audit
        # ------------------------------------------------------------------
        db.add_all(
            [
                UserInteraction(
                    user_id=sagnik.id,
                    product_id=products["ELEC-SONY-XM5"].id,
                    event_type="purchase",
                    weight=5.0,
                ),
                UserInteraction(
                    user_id=sagnik.id,
                    product_id=products["ELEC-LOGI-MX3S"].id,
                    event_type="add_to_cart",
                    weight=3.0,
                ),
                UserInteraction(
                    user_id=sagnik.id,
                    product_id=products["BOOK-DESIGN-ML"].id,
                    event_type="wishlist",
                    weight=2.5,
                ),
                UserInteraction(
                    user_id=sagnik.id,
                    event_type="search",
                    search_query="ergonomic wireless mouse for coding under 10000",
                    weight=1.5,
                ),
                UserInteraction(
                    user_id=ananya.id,
                    product_id=products["FASH-SAREE-TANT"].id,
                    event_type="purchase",
                    weight=5.0,
                ),
                UserInteraction(
                    user_id=ananya.id,
                    event_type="voice_search",
                    search_query="darjeeling organic leaf tea",
                    weight=1.5,
                    metadata_json={"language": "bn"},
                ),
            ]
        )

        db.add_all(
            [
                RecommendationLog(
                    user_id=sagnik.id,
                    product_id=products["BOOK-DESIGN-ML"].id,
                    strategy="hybrid",
                    score=0.94,
                    reason="Matches your interest in Software Engineering & Books & Stationery",
                    context="home",
                ),
                RecommendationLog(
                    user_id=sagnik.id,
                    product_id=products["ELEC-WATCH-FIT3"].id,
                    strategy="content_based",
                    score=0.87,
                    reason="Similar Electronics category to your recent Sony WH-1000XM5 purchase",
                    context="home",
                ),
                RecommendationLog(
                    user_id=rahul.id,
                    product_id=products["ELEC-SONY-XM5"].id,
                    strategy="popular_fallback",
                    score=0.82,
                    reason="Top-rated trending item (personalization opted out)",
                    context="home",
                ),
            ]
        )

        chat1 = ChatSession(
            user_id=sagnik.id,
            title="Wireless headphones comparison",
            language="en",
            escalated_to_human=False,
        )
        db.add(chat1)
        db.flush()
        db.add_all(
            [
                ChatMessage(
                    session_id=chat1.id,
                    sender="user",
                    content="Can you suggest wireless headphones under ₹5,000?",
                    intent="budget_search",
                ),
                ChatMessage(
                    session_id=chat1.id,
                    sender="assistant",
                    content="Based on your ₹5,000 budget, I recommend the boAt Rockerz 550 ANC Budget Headphones at ₹1,999 (20-hour battery, 4.2★). If you ever want flagship active noise cancellation, the Sony WH-1000XM5 is ₹26,990.",
                    intent="product_recommendation",
                    suggested_product_ids_json=[
                        products["ELEC-BOAT-550"].id,
                        products["ELEC-SONY-XM5"].id,
                    ],
                ),
            ]
        )

        db.add_all(
            [
                DemandForecast(
                    product_id=products["ELEC-BOAT-550"].id,
                    seller_id=seller_tech.id,
                    forecast_period="Next 30 Days",
                    predicted_units=28,
                    confidence_score=0.86,
                    restock_recommended=True,
                    alert_level="low_stock",
                    explanation="Stock (6) is below threshold (10) with rising budget audio search velocity.",
                ),
                DemandForecast(
                    product_id=products["STAT-NOTEBOOK-DOT"].id,
                    seller_id=seller_lifestyle.id,
                    forecast_period="Next 30 Days",
                    predicted_units=45,
                    confidence_score=0.91,
                    restock_recommended=True,
                    alert_level="stockout_risk",
                    explanation="Only 4 units left against projected semester demand of 45 units.",
                ),
                DemandForecast(
                    product_id=products["FASH-SAREE-TANT"].id,
                    seller_id=seller_lifestyle.id,
                    forecast_period="Next 30 Days",
                    predicted_units=22,
                    confidence_score=0.83,
                    restock_recommended=True,
                    alert_level="surge_expected",
                    explanation="Seasonal festive demand spike expected in Fashion category.",
                ),
            ]
        )

        db.add_all(
            [
                FraudAndAuditLog(
                    user_id=sagnik.id,
                    actor_role="customer",
                    action="ORDER_PLACED",
                    resource_type="order",
                    resource_id="ORD-2026-1001",
                    severity="info",
                    details_json={"total_amount": 31448.20, "payment_method": "upi"},
                    is_resolved=True,
                ),
                FraudAndAuditLog(
                    user_id=rahul.id,
                    actor_role="customer",
                    action="HIGH_RETURN_VELOCITY_CHECK",
                    resource_type="return_request",
                    resource_id="ORD-2026-1003",
                    severity="warning",
                    details_json={"reason": "COD order returned within 24h of delivery"},
                    is_resolved=False,
                ),
            ]
        )

        db.commit()
        print("Seed completed successfully across D1–D6 data stores.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
