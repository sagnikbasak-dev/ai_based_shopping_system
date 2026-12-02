# REST API Contract — AI-Based Shopping System

Base URL: `/api/v1` (plus `/health` at root)  
Authentication: Bearer JWT (`Authorization: Bearer <token>`) with Role-Based Access Control (`customer`, `seller`, `admin`).

---

## 0. System & Health (Phase 1 Active)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Public | Liveness & SQLite DB connectivity check |
| `GET` | `/api/v1/system/schema-summary` | Public | Returns row counts across D1–D6 tables |

---

## 1. DFD Process 1.0 — Auth, Profile, Consent & Notifications (`D1`)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Public | Register user (Customer/Seller), hashes password, generates OTP |
| `POST` | `/api/v1/auth/verify-otp` | Public | Verifies simulated OTP and activates session |
| `POST` | `/api/v1/auth/login` | Public | Login with email/phone + password (or OTP login flow), returns JWT + greeting |
| `POST` | `/api/v1/auth/request-otp` | Public | Generates & logs a fresh simulated OTP in `otp_verifications` & `notification_logs` |
| `GET` | `/api/v1/users/me` | Authenticated | Current user profile, greeting message, language & consent flags |
| `PATCH` | `/api/v1/users/me` | Authenticated | Update name, `preferred_language` (`en`/`hi`/`bn`), `personalization_consent`, preferences |
| `DELETE` | `/api/v1/users/me/personal-data` | Authenticated | Anonymize/clear AI interaction history & opt out of personalization (`SRS 3.3.8`) |
| `GET` | `/api/v1/users/me/addresses` | Authenticated | List saved delivery addresses |
| `POST` | `/api/v1/users/me/addresses` | Authenticated | Add a delivery address |
| `DELETE` | `/api/v1/users/me/addresses/{id}` | Authenticated | Remove a delivery address |
| `GET` | `/api/v1/notifications` | Authenticated | View simulated Email/SMS/Push notification logs for user |

---

## 2. DFD Process 2.0 — Product Catalog, Comparison, Reviews & Offers (`D3`)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/categories` | Public | List all categories |
| `GET` | `/api/v1/products` | Public | Browse/filter products (`category`, `min_price`, `max_price`, `min_rating`, `in_stock`, `sort`) |
| `GET` | `/api/v1/products/{id}` | Public | Full product detail, specs, active offers, reviews summary; logs `view` interaction if consented |
| `GET` | `/api/v1/products/compare?ids=1,2,3` | Public | Side-by-side specification, price, discount & rating comparison (`SRS 3.2.6`) |
| `POST` | `/api/v1/products/{id}/reviews` | Customer | Submit rating & review (checks verified purchase) |
| `GET` | `/api/v1/offers` | Public | List active platform & personalized offers |

---

## 3. DFD Process 3.0 — AI Search, Recommendations & Chatbot (`D2`)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/search` | Public/Auth | Keyword + Natural-Language search (extracts budget, category & attributes) |
| `POST` | `/api/v1/search/voice` | Public/Auth | Accepts voice transcript text + language (`en`/`hi`/`bn`) -> intent-parsed ranked results |
| `POST` | `/api/v1/search/image` | Public/Auth | Accepts uploaded image (`multipart/form-data`) or sample tag -> visual/category similarity search |
| `GET` | `/api/v1/recommendations` | Public/Auth | Personalized hybrid recommendations with `reason` & `strategy`; automatic popular fallback if unauthenticated or `personalization_consent=false` |
| `GET` | `/api/v1/recommendations/alternatives/{product_id}` | Public/Auth | Budget-aware alternative suggestions (`SRS Survey Q9`) |
| `POST` | `/api/v1/interactions` | Authenticated | Log client click/view/compare event (no-op if `personalization_consent=false`) |
| `POST` | `/api/v1/chat/sessions` | Public/Auth | Create AI Shopping Assistant session |
| `GET` | `/api/v1/chat/sessions/{session_id}` | Public/Auth | Get conversation messages |
| `POST` | `/api/v1/chat/sessions/{session_id}/messages` | Public/Auth | Send query to AI Shopping Assistant; returns answer, product suggestions, or human support fallback |

---

## 4. DFD Process 4.0 — Cart, Wishlist, Checkout & Returns (`D4`)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/cart` | Customer | Get cart items, stock warnings, subtotal, estimated tax & total |
| `POST` | `/api/v1/cart/items` | Customer | Add item to cart (validates stock & positive quantity) |
| `PATCH` | `/api/v1/cart/items/{item_id}` | Customer | Update item quantity |
| `DELETE` | `/api/v1/cart/items/{item_id}` | Customer | Remove item from cart |
| `GET` | `/api/v1/wishlist` | Customer | Get wishlist products |
| `POST` | `/api/v1/wishlist/{product_id}` | Customer | Add product to wishlist |
| `DELETE` | `/api/v1/wishlist/{product_id}` | Customer | Remove product from wishlist |
| `POST` | `/api/v1/orders/checkout` | Customer | Validate cart & stock, apply promo code, create Order (`D4`), invoke Payment (`D5`) & Shipment (`D6`) |
| `GET` | `/api/v1/orders` | Customer | List customer's orders |
| `GET` | `/api/v1/orders/{order_id}` | Customer/Admin | Order details, itemized invoice & payment receipt |
| `POST` | `/api/v1/orders/{order_id}/returns` | Customer | Submit return/refund request (checks `is_returnable` and `return_window_days`) |
| `GET` | `/api/v1/returns` | Customer | List user's return requests & refund statuses |

---

## 5. DFD Processes 5.0 & 6.0 — Simulated Payment Gateway & Delivery Tracking (`D5`, `D6`)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/payments/simulate` | Customer | Authorize/capture/fail simulated payment (`upi`, `card`, `net_banking`, `cod`, `wallet`) |
| `GET` | `/api/v1/payments/{order_id}` | Customer/Admin | Fetch payment transaction & receipt details |
| `GET` | `/api/v1/tracking/{order_id}` | Customer/Seller/Admin | Real-time delivery status, partner, ETA & timeline events (`D6`) |
| `POST` | `/api/v1/tracking/{order_id}/advance` | Seller/Admin | Advance simulated delivery milestone (`packed` -> `shipped` -> `out_for_delivery` -> `delivered`) |

---

## 6. Seller & Admin Dashboards (`D1`, `D2`, `D3`, `D4`)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/seller/dashboard` | Seller | Revenue, order counts, low-stock inventory alerts & AI demand forecasts |
| `GET` | `/api/v1/seller/products` | Seller | List seller's own products |
| `POST` | `/api/v1/seller/products` | Seller | Create new product in `D3` |
| `PATCH` | `/api/v1/seller/products/{id}` | Seller | Update price, stock, specs, or active status |
| `POST` | `/api/v1/seller/offers` | Seller | Create product/category offer |
| `GET` | `/api/v1/seller/orders` | Seller | View orders containing seller's items |
| `GET` | `/api/v1/admin/overview` | Admin | Platform KPIs, sales analytics by category, user stats & active fraud alerts |
| `GET` | `/api/v1/admin/users` | Admin | List all users & roles |
| `PATCH` | `/api/v1/admin/users/{id}` | Admin | Activate/deactivate user or update role |
| `GET` | `/api/v1/admin/audit-logs` | Admin | View user activity & fraud alert logs |
| `PATCH` | `/api/v1/admin/audit-logs/{id}/resolve` | Admin | Mark alert as resolved |
| `PATCH` | `/api/v1/admin/returns/{id}` | Admin | Approve/reject/refund a return request |
