# ShopAI — AI-Based Shopping System (Full-Stack Prototype)

A full-stack, role-based e-commerce prototype aligned with the **Software Requirements Specification (v1.0)** and **Level 0 / Level 1 / Level 2 Data Flow Diagrams**, featuring explainable AI recommendations, natural-language / voice / image search, a floating multilingual AI Shopping Assistant, simulated Payment Gateway & Delivery Tracking, and dedicated Seller & Admin portals.

---

## 1. Architecture Overview

```text
┌──────────────────────────────┐        REST + JWT         ┌──────────────────────────────────┐
│   Frontend (React + Vite)    │  ◄──────────────────────► │      Backend (FastAPI API)       │
│  Tailwind CSS · Lucide Icons │   Vite proxy (/api → :8000)│  SQLAlchemy ORM · Pydantic v2   │
│                              │                           │                                  │
│  • Customer Storefront       │                           │  • Auth & OTP (DFD 1.0)          │
│  • Smart/Voice/Image Search  │                           │  • Catalog & Compare (DFD 2.0)   │
│  • Compare, Cart & Wishlist  │                           │  • AI Search/Rec/Chat (DFD 3.0)  │
│  • Checkout, Tracking, Return│                           │  • Cart, Orders, Returns (DFD 4) │
│  • Seller & Admin Portals    │                           │  • Simulated Gateway (D5)        │
│  • Floating AI Chat Drawer   │                           │  • Delivery Partner (D6)         │
└──────────────────────────────┘                           └────────────────┬─────────────────┘
                                                                            │
                                                                            ▼
                                                           ┌──────────────────────────────────┐
                                                           │  SQLite (shopping_system.db)     │
                                                           │  D1 Users · D2 AI/Logs · D3 Prod │
                                                           │  D4 Orders · D5 Pay · D6 Track   │
                                                           └──────────────────────────────────┘
```

### Logical Data Stores (D1–D6)
| Store | Tables | Responsibility |
| :--- | :--- | :--- |
| **D1** | `users`, `user_profiles`, `user_addresses`, `otp_verifications`, `notification_logs` | Accounts, RBAC (`customer`, `seller`, `admin`), EN/HI/BN language, AI personalization consent, simulated OTP & notification logs |
| **D2** | `user_interactions`, `recommendation_logs`, `chat_sessions`, `chat_messages`, `demand_forecasts`, `fraud_and_audit_logs` | Interaction signals, explainable AI recommendations, chatbot threads, 30-day seller demand forecasts, admin audit/fraud alerts |
| **D3** | `categories`, `products`, `product_offers`, `product_reviews` | Product catalog, specs for side-by-side comparison, promo codes, verified purchase reviews |
| **D4** | `carts`, `cart_items`, `wishlist_items`, `orders`, `order_items`, `return_requests` | Cart stock validation, wishlist, orders, return window & refund lifecycle |
| **D5** | `payment_transactions` | Simulated Payment Gateway supporting `upi`, `card`, `net_banking`, `wallet`, and `cod` (including decline & retry) |
| **D6** | `delivery_shipments`, `delivery_tracking_events` | Simulated courier tracking (`label_created` → `picked_up` → `in_transit` → `out_for_delivery` → `delivered`) |

Further design docs:
- [Architecture & Folder Structure](docs/ARCHITECTURE.md)
- [Database Schema (D1–D6 Mapping)](docs/DATABASE_SCHEMA.md)
- [REST API Contract](docs/API_CONTRACT.md)

---

## 2. Setup Instructions

### Prerequisites
- **Python 3.12+**
- **Node.js 18+** and **npm** (required to install and run the Vite frontend)

### Backend Setup (FastAPI + SQLite)
Open **Terminal 1** in the project root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python seed.py
uvicorn app.main:app --reload --port 8000
```

> **macOS / Linux:** replace `.\.venv\Scripts\Activate.ps1` with `source .venv/bin/activate` and `Copy-Item` with `cp`.

Verify the backend:
- Swagger UI: `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/health`
- Schema Summary: `http://127.0.0.1:8000/api/v1/system/schema-summary`

### Frontend Setup (React + Vite + Tailwind)
Open **Terminal 2** in the project root:

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Open **`http://localhost:5173`** in your browser. Vite proxies `/api` and `/health` requests to `http://127.0.0.1:8000` (configured in `frontend/vite.config.js`).

### Running Automated Backend Tests
From `backend/` with `.venv` activated:

```powershell
pytest -v
```

### Single-Origin Production Mode & Cloud Deployment
FastAPI automatically serves the built React SPA (`frontend/dist`) and auto-seeds SQLite on first boot (`AUTO_SEED=true`):

```powershell
cd frontend
npm run build
cd ..\backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000
```
Open **`http://127.0.0.1:8000`** for the full-stack app (and `/docs` for Swagger UI).

Cloud deployment files included:
- **Render / Docker (Full-Stack Single Service)**: `Dockerfile` + `render.yaml`
- **Procfile**: `backend/Procfile`
- **Vercel (Optional Split Frontend)**: `frontend/vercel.json` (set `VITE_API_BASE_URL` to your backend URL)

---

## 3. Seeded Demo Accounts

All seeded accounts share the password **`Demo@1234`** and are available as one-click **Quick Demo Sign-In** buttons inside the Sign In modal:

| Role | Name | Email | Language | Demo Scenario |
| :--- | :--- | :--- | :--- | :--- |
| **Customer** | Sagnik Basak | `sagnik@example.com` | `EN` | AI Personalization **ON**, pre-filled cart & wishlist, delivered order `ORD-2026-1001` (eligible for return) |
| **Customer** | Ananya Chatterjee | `ananya@example.com` | `BN` | Bengali greeting & localization, active `out_for_delivery` order `ORD-2026-1002` for live tracking |
| **Customer** | Rahul Verma | `rahul@example.com` | `HI` | Hindi greeting, AI Personalization **opted out** (triggers popular fallback), approved return on `ORD-2026-1003` |
| **Seller** | Arjun Mehta | `seller.tech@example.com` | `EN` | *TechNova Retail* — electronics catalog, low-stock alerts, AI demand forecasts |
| **Seller** | Priya Nair | `seller.lifestyle@example.com` | `EN` | *BazaarFresh & Styles* — fashion/groceries/books, critical stockout alert on `STAT-NOTEBOOK-DOT` |
| **Admin** | System Administrator | `admin@example.com` | `EN` | Full platform oversight, user RBAC, category sales analytics, return refunds, unresolved fraud alerts |

---

## 4. Step-by-Step Prototype Walkthrough

### Journey A — Customer Discovery, Comparison & AI Assistant
1. **Guest Mode & Multilingual Toggle**: Open `http://localhost:5173`. Switch the navbar language dropdown between **EN / HI / BN** to see localized UI labels.
2. **Sign In / OTP**: Click **Sign In**, pick **Sagnik Basak** (or register a new account and verify the simulated 6-digit OTP displayed in the modal). Observe the personalized greeting banner.
3. **Smart, Voice & Image Search**:
   - Type `wireless headphones under 5000` in the search bar to see intent & budget extraction.
   - Click the **Mic** icon for Voice Search (supports browser Speech API or one-click EN/HI/BN sample transcripts).
   - Click the **Camera** icon for Visual Image Search (upload an image or test a quick visual preset).
4. **Explainable Recommendations**: Inspect the **Recommended for You** cards, each showing its AI reason and strategy badge (`hybrid`, `content_based`, `collaborative`, or `popular_fallback`).
5. **Product Detail & Side-by-Side Comparison**:
   - Click any product to inspect specifications, GST rate, return window, budget-friendly alternatives, and customer reviews.
   - Click the **Compare** icon on 2–4 products, then click **Compare Now** in the bottom-left dock (or visit `/compare?ids=1,2`) to view differences-only highlighting and *Lowest Price / Top Rated / Best Value* badges.
6. **Floating AI Shopping Assistant**: Click **AI Shopping Assistant** (bottom-right) from any page to ask budget questions, compare items, or test human-support escalation.

### Journey B — Cart, Checkout, Simulated Payment & Post-Order Tracking/Returns
1. **Cart & Wishlist**: Visit **Wishlist** to move saved items to **Cart**, or open **Cart** to adjust quantities and inspect tax/shipping breakdown (free shipping ≥ ₹999).
2. **Checkout & Payment Failure Retry**:
   - Proceed to **Checkout**, pick a saved address (or enter a new one), and optionally apply a promo code (`WELCOME10`, `TECH1000`).
   - Check **Simulate payment failure** (or enter `fail@upi` / card ending `0000`) and submit to observe the `402 Payment Required` fallback banner. Uncheck simulation and click **Retry Payment** to complete the order and view the **Order Confirmation & Receipt**.
3. **Live Tracking & Returns**: Open **Orders** → click **Live Tracking** on any order to see the 5-stage progress stepper and courier timeline. On a `delivered` order (e.g., `ORD-2026-1001`), click **Request Return** to submit a return request.

### Journey C — Seller Portal (`/seller`)
1. Sign in as **Arjun Mehta (`seller.tech@example.com`)** or **Priya Nair (`seller.lifestyle@example.com`)**.
2. **AI Demand & Alerts**: Inspect 30-day demand predictions, confidence scores, and click **+20 Restock** on low-stock alerts.
3. **Products & Offers**: Add/edit/delete products, update stock inline, and publish new promo codes.
4. **Orders & Fulfillment**: Review product-wise sales reports and click **Advance Shipment** to move customer orders toward `delivered` (reflected live in Customer tracking).

### Journey D — Admin Portal (`/admin`)
1. Sign in as **System Administrator (`admin@example.com`)**.
2. **Sales & Trends**: View platform GMV, category sales distribution bars, and top AI demand risks.
3. **Users & Catalog**: Filter users by role, verify/activate/deactivate accounts, and oversee all seller products.
4. **Returns & Fraud Alerts**: Approve/refund/reject customer return requests and inspect/resolve flagged items in **Fraud & Audit** (e.g., `HIGH_RETURN_VELOCITY_CHECK`).

### Edge-Case & Fallback Verification
- **Out-of-Stock & Invalid Quantities**: Out-of-stock items disable *Add to Cart* in UI and return `400` in API; quantities `<= 0` or exceeding stock are blocked cleanly.
- **Cold-Start / Opt-Out User**: Newly registered users or **Rahul Verma** (`personalization_consent=false`) automatically receive non-personalized popular picks.
- **AI Service Fallback**: Toggle **Simulate AI Fallback** on the Home page or **Simulate AI timeout fallback** in the AI Chat Drawer to verify graceful degradation and human-support escalation.
- **Return Eligibility & Expired Window**: Non-returnable items, undelivered orders, and orders past their `return_window_days` display exact rejection reasons.
