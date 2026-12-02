# Database Schema & D1–D6 Mapping — AI-Based Shopping System

All tables live in a single relational SQLite database (`backend/data/shopping_system.db`) managed via SQLAlchemy ORM, cleanly partitioned into logical Data Stores matching the Level 1 & Level 2 DFDs.

---

## Entity-Relationship Summary

```text
[D1] users ──< user_profiles (1:1)
       ├──< user_addresses (1:N)
       ├──< otp_verifications (1:N)
       └──< notification_logs (1:N)

[D3] categories ──< products (1:N) >── users (seller_id)
                      ├──< product_offers (1:N)
                      └──< product_reviews (1:N) >── users

[D4] users ──< carts (1:1) ──< cart_items >── products
       ├──< wishlist_items >── products
       └──< orders (1:N) ──< order_items >── products
              ├──< return_requests (1:N)
              ├──< [D5] payment_transactions (1:N)
              └──< [D6] delivery_shipments (1:1) ──< delivery_tracking_events (1:N)

[D2] user_interactions (users, products)
     recommendation_logs (users, products)
     chat_sessions ──< chat_messages
     demand_forecasts (products, seller)
     fraud_and_audit_logs (users)
```

---

## D1 — User Database (`app/models/d1_users.py`)

| Table | Purpose (SRS / DFD 1.0, 3.1) | Key Columns |
| :--- | :--- | :--- |
| `users` | Accounts, roles (`customer`, `seller`, `admin`), password hashes, EN/HI/BN preference, personalization consent toggle (`SRS 3.3.8`) | `id`, `full_name`, `email`, `phone`, `password_hash`, `role`, `preferred_language`, `personalization_consent`, `is_verified`, `is_active`, `created_at`, `updated_at` |
| `user_profiles` | Extended customer preferences, budget range, seller store metadata | `id`, `user_id` (FK unique), `avatar_url`, `store_name`, `gst_number`, `preferred_categories` (JSON), `budget_min`, `budget_max`, `preferred_payment_method`, `updated_at` |
| `user_addresses` | Saved delivery addresses used at checkout (`SRS 3.2.8`) | `id`, `user_id` (FK), `label`, `recipient_name`, `phone`, `line1`, `line2`, `city`, `state`, `postal_code`, `country`, `is_default`, `created_at` |
| `otp_verifications` | Simulated OTP codes for registration/login verification (`SRS 3.2.2`) | `id`, `user_id` (FK nullable), `identifier`, `otp_code`, `purpose`, `is_used`, `expires_at`, `created_at` |
| `notification_logs` | Simulated Email / SMS / Push notification log (`SRS 4.4`) | `id`, `user_id` (FK), `channel`, `event_type`, `title`, `message`, `status`, `metadata_json`, `created_at` |

---

## D2 — Recommendation / AI Data Store (`app/models/d2_ai.py`)

| Table | Purpose (SRS / DFD 3.0, 3.2, Analytics) | Key Columns |
| :--- | :--- | :--- |
| `user_interactions` | Browsing, search (text/voice/image), cart, wishlist, compare & purchase events feeding hybrid recommendations | `id`, `user_id` (FK nullable), `product_id` (FK nullable), `event_type`, `search_query`, `weight`, `metadata_json`, `created_at` |
| `recommendation_logs` | Explainable AI output log (`reason`, `strategy`, `score`) including cold-start/popular fallback (`SRS 3.2.4`) | `id`, `user_id` (FK nullable), `product_id` (FK), `strategy`, `score`, `reason`, `context`, `created_at` |
| `chat_sessions` | AI Shopping Assistant conversation threads with language & human escalation flag (`SRS 3.2.5`) | `id`, `user_id` (FK nullable), `title`, `language`, `escalated_to_human`, `created_at`, `updated_at` |
| `chat_messages` | Messages inside a chat session with detected intent and recommended product IDs | `id`, `session_id` (FK), `sender`, `content`, `intent`, `suggested_product_ids_json`, `created_at` |
| `demand_forecasts` | Seller AI demand prediction & low-stock / stockout alerts (`Level 0 DFD Seller outputs`) | `id`, `product_id` (FK), `seller_id` (FK), `forecast_period`, `predicted_units`, `confidence_score`, `restock_recommended`, `alert_level`, `explanation`, `generated_at` |
| `fraud_and_audit_logs` | Admin user activity monitoring & fraud/anomaly alerts (`SRS 3.1`, `Level 0 DFD Admin`) | `id`, `user_id` (FK nullable), `actor_role`, `action`, `resource_type`, `resource_id`, `severity`, `details_json`, `is_resolved`, `created_at` |

---

## D3 — Product Database (`app/models/d3_catalog.py`)

| Table | Purpose (SRS / DFD 2.0, 3.3, 4.2) | Key Columns |
| :--- | :--- | :--- |
| `categories` | Product taxonomy (`Electronics`, `Fashion`, `Groceries`, `Books & Stationery`) | `id`, `name`, `slug`, `description`, `icon_name`, `display_order` |
| `products` | Core catalogue items, pricing, GST/tax rate, stock, specs JSON (for comparison), tags JSON (for search) | `id`, `seller_id` (FK), `category_id` (FK), `sku`, `title`, `slug`, `brand`, `short_description`, `description`, `mrp`, `price`, `tax_rate_percent`, `stock_quantity`, `low_stock_threshold`, `is_returnable`, `return_window_days`, `specifications_json`, `tags_json`, `image_url`, `gallery_urls_json`, `avg_rating`, `review_count`, `is_active`, `created_at`, `updated_at` |
| `product_offers` | Promo codes, category/product discounts & personalized offers (`SRS Survey Q6`, `Level 0 Seller`) | `id`, `product_id` (FK nullable), `category_id` (FK nullable), `title`, `promo_code`, `discount_type`, `discount_value`, `min_order_amount`, `is_personalized`, `is_active`, `starts_at`, `ends_at`, `created_at` |
| `product_reviews` | Customer ratings & text reviews (`SRS 3.2.6`) | `id`, `product_id` (FK), `user_id` (FK), `rating`, `title`, `comment`, `is_verified_purchase`, `created_at` |

---

## D4 — Order Database (`app/models/d4_orders.py`)

| Table | Purpose (SRS / DFD 4.0, 4.1, 4.2) | Key Columns |
| :--- | :--- | :--- |
| `carts` | Persistent shopping cart per customer (`SRS 3.2.7`) | `id`, `user_id` (FK unique), `updated_at` |
| `cart_items` | Line items in a customer's cart | `id`, `cart_id` (FK), `product_id` (FK), `quantity`, `added_at` |
| `wishlist_items` | Saved wishlist products per customer (`SRS 3.2.7`) | `id`, `user_id` (FK), `product_id` (FK), `created_at` |
| `orders` | Validated orders with pricing breakdown, tax, shipping, payment & fulfillment state (`SRS 3.2.8`) | `id`, `order_number`, `user_id` (FK), `shipping_address_json`, `subtotal`, `discount_amount`, `tax_amount`, `shipping_fee`, `total_amount`, `applied_promo_code`, `payment_method`, `payment_status`, `order_status`, `expected_delivery_date`, `created_at`, `updated_at` |
| `order_items` | Immutable price/tax snapshots for purchased line items | `id`, `order_id` (FK), `product_id` (FK), `seller_id` (FK), `product_title_snapshot`, `unit_price`, `tax_rate_percent`, `quantity`, `line_total` |
| `return_requests` | Return eligibility & refund lifecycle (`SRS 3.2.10`) | `id`, `order_id` (FK), `order_item_id` (FK nullable), `user_id` (FK), `reason`, `comments`, `status`, `refund_amount`, `refund_status`, `requested_at`, `resolved_at` |

---

## D5 & D6 — Simulated External Systems (`app/models/d5_d6_external.py`)

| Table | Purpose (SRS / DFD 5.0, 6.0) | Key Columns |
| :--- | :--- | :--- |
| `payment_transactions` (**D5**) | Simulated Payment Gateway state for UPI, Card, Net Banking, COD, Wallet (`SRS Survey Q10`) | `id`, `order_id` (FK), `user_id` (FK), `gateway_ref`, `method`, `amount`, `currency`, `status`, `masked_instrument`, `gateway_response_json`, `created_at`, `updated_at` |
| `delivery_shipments` (**D6**) | Simulated Delivery Partner assignment & tracking ID (`SRS 3.2.9`) | `id`, `order_id` (FK unique), `partner_name`, `tracking_number`, `current_status`, `current_hub`, `estimated_delivery`, `updated_at` |
| `delivery_tracking_events` (**D6**) | Chronological delivery milestone timeline | `id`, `shipment_id` (FK), `status`, `location`, `description`, `event_time` |
