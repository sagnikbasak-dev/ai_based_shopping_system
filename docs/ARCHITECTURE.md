# System Architecture — AI-Based Shopping System (Phase 1)

## 1. Overview & Alignment with SRS and DFDs

This prototype implements the **AI-Based Shopping System** specified in the SRS (Version 1.0) and Level 0 / Level 1 / Level 2 Data Flow Diagrams. All external integrations (Payment Gateway, Delivery Partner, Notification Dispatcher, and AI/ML services) are modular and run locally out of the box with SQLite persistence.

### Technology Stack
- **Frontend**: React 18 (Vite) + Tailwind CSS + Lucide Icons (`frontend/`)
- **Backend**: Python 3.12 + FastAPI + SQLAlchemy 2.x ORM + Pydantic v2 (`backend/`)
- **Database**: SQLite (`backend/data/shopping_system.db`) organized logically into D1–D6 data stores
- **AI / Search Modules (Modular Local Services)**:
  - Hybrid Recommender (Content-based TF-IDF/attribute similarity + Collaborative interaction matrix + Cold-start Popularity fallback)
  - Multi-modal Search (Keyword, Natural-Language intent/budget extraction, Voice transcript hook, Image feature/tag similarity)
  - Conversational AI Shopping Assistant (Context-aware Q&A, product comparison, budget alternatives, human-support escalation)
  - Demand Forecasting & Anomaly/Fraud Alert Generator for Seller & Admin dashboards

---

## 2. DFD Process-to-Module Mapping

| DFD Level / Process | Description | Backend Module(s) | Data Store(s) |
| :--- | :--- | :--- | :--- |
| **0.0** | Context System (Customer, Seller, Admin, Payment Gateway) | `app/main.py`, `app/routers/*` | D1–D6 |
| **1.0** | User Registration, Login, OTP, Profile & Consent | `app/routers/auth.py`, `app/routers/users.py` | **D1** |
| **2.0** | Product Management, Stock, Offers, Seller Listings | `app/routers/products.py`, `app/routers/seller.py` | **D3** |
| **3.0** | AI Recommendation, Search (Keyword/NL/Voice/Image) & Chatbot | `app/routers/search.py`, `app/routers/recommendations.py`, `app/routers/chat.py`, `app/services/ai/*` | **D2**, reads **D1**, **D3** |
| **4.0** | Cart, Wishlist, Order Validation, Checkout & Returns | `app/routers/cart.py`, `app/routers/wishlist.py`, `app/routers/orders.py`, `app/routers/returns.py` | **D4**, reads **D3** |
| **5.0** | Payment Management & Simulated Payment Gateway | `app/routers/payments.py`, `app/services/payment_gateway.py` | **D5**, updates **D4** |
| **6.0** | Delivery Management & Real-time Tracking | `app/routers/tracking.py`, `app/services/delivery_partner.py` | **D6**, updates **D4** |
| **Admin / Analytics** | User Management, Sales Analytics, Demand Prediction, Audit/Fraud Logs | `app/routers/admin.py`, `app/routers/seller.py` | **D1**, **D2**, **D3**, **D4** |

---

## 3. Project Folder Structure

```text
PBL/
├── .env.example                      # Root environment overview
├── .gitignore                        # Python, Node, SQLite, IDE ignores
├── README.md                         # Project overview & quickstart
├── docs/
│   ├── ARCHITECTURE.md               # System & DFD-to-code architecture
│   ├── DATABASE_SCHEMA.md            # D1-D6 tables, columns & relationships
│   └── API_CONTRACT.md               # REST API endpoints, roles & payloads
├── backend/
│   ├── .env.example                  # Backend env template
│   ├── requirements.txt              # Python dependencies
│   ├── seed.py                       # Idempotent realistic database seeder
│   ├── data/                         # Local SQLite database directory
│   └── app/
│       ├── __init__.py
│       ├── main.py                   # FastAPI entrypoint, CORS & router wiring
│       ├── core/
│       │   ├── __init__.py
│       │   ├── config.py             # Pydantic settings & env vars
│       │   └── database.py           # SQLAlchemy engine, SessionLocal, Base
│       ├── models/                   # D1–D6 SQLAlchemy ORM models
│       │   ├── __init__.py
│       │   ├── d1_users.py           # users, user_profiles, addresses, otp, notifications
│       │   ├── d2_ai.py              # interactions, recommendation_logs, chat, forecasts, audit
│       │   ├── d3_catalog.py         # categories, products, product_offers, product_reviews
│       │   ├── d4_orders.py          # carts, cart_items, wishlist, orders, order_items, returns
│       │   └── d5_d6_external.py     # payment_transactions (D5), shipments & tracking (D6)
│       ├── schemas/                  # Pydantic request/response DTOs
│       │   ├── __init__.py
│       │   └── common.py             # Health, pagination, status schemas
│       ├── routers/                  # FastAPI route handlers (Phase 1 health + stubs)
│       │   ├── __init__.py
│       │   └── health.py             # /health & /api/v1/system/schema-summary
│       └── services/                 # Modular domain & AI/mock services (Phase 2+)
│           └── __init__.py
└── frontend/
    ├── .env.example                  # Frontend Vite API URL template
    ├── index.html
    ├── package.json
    ├── postcss.config.js
    ├── tailwind.config.js
    ├── vite.config.js
    └── src/
        ├── App.jsx                   # Root app & phase 1 status view
        ├── index.css                 # Tailwind directives
        ├── main.jsx
        ├── api/                      # Axios/fetch API client
        │   └── client.js
        ├── components/               # Reusable UI components (Navbar, ProductCard, ChatWidget)
        │   └── LayoutShell.jsx
        ├── context/                  # AuthContext, CartContext, LanguageContext
        │   └── AppContext.jsx
        ├── i18n/                     # EN / HI / BN localization bundles
        │   └── translations.js
        └── pages/                    # Customer, Seller & Admin pages
            └── HomePlaceholder.jsx
```
