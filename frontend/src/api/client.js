const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

export class ApiError extends Error {
  constructor(message, status, payload = null) {
    super(message);
    this.status = status;
    this.payload = payload;
  }
}

export async function apiRequest(path, options = {}) {
  const token = localStorage.getItem("shopai_token");
  const isFormData = options.body instanceof FormData;
  const headers = {
    ...(isFormData ? {} : { "Content-Type": "application/json" }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 204) {
    return null;
  }

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = data?.detail;
    const message =
      typeof detail === "string"
        ? detail
        : detail?.message || `Request failed (${response.status})`;
    throw new ApiError(message, response.status, data);
  }

  return data;
}

export const api = {
  // Auth & Profile (D1)
  register: (body) => apiRequest("/api/v1/auth/register", { method: "POST", body: JSON.stringify(body) }),
  requestOtp: (body) => apiRequest("/api/v1/auth/request-otp", { method: "POST", body: JSON.stringify(body) }),
  verifyOtp: (body) => apiRequest("/api/v1/auth/verify-otp", { method: "POST", body: JSON.stringify(body) }),
  login: (body) => apiRequest("/api/v1/auth/login", { method: "POST", body: JSON.stringify(body) }),
  getMe: () => apiRequest("/api/v1/users/me"),
  updateMe: (body) => apiRequest("/api/v1/users/me", { method: "PATCH", body: JSON.stringify(body) }),
  deletePersonalData: () => apiRequest("/api/v1/users/me/personal-data", { method: "DELETE" }),
  getAddresses: () => apiRequest("/api/v1/users/me/addresses"),
  addAddress: (body) => apiRequest("/api/v1/users/me/addresses", { method: "POST", body: JSON.stringify(body) }),
  deleteAddress: (id) => apiRequest(`/api/v1/users/me/addresses/${id}`, { method: "DELETE" }),
  getNotifications: () => apiRequest("/api/v1/notifications"),

  // Catalog & Search (D3 / D2)
  getCategories: () => apiRequest("/api/v1/categories"),
  getOffers: () => apiRequest("/api/v1/offers"),
  getProducts: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "" && v !== false) {
        qs.set(k, String(v));
      }
    });
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiRequest(`/api/v1/products${suffix}`);
  },
  getProduct: (id) => apiRequest(`/api/v1/products/${id}`),
  compareProducts: (ids) => apiRequest(`/api/v1/products/compare?ids=${ids.join(",")}`),
  submitReview: (productId, body) =>
    apiRequest(`/api/v1/products/${productId}/reviews`, { method: "POST", body: JSON.stringify(body) }),

  smartSearch: (q) => apiRequest(`/api/v1/search?q=${encodeURIComponent(q)}`),
  voiceSearch: (transcript, language = "en") =>
    apiRequest("/api/v1/search/voice", {
      method: "POST",
      body: JSON.stringify({ transcript, language }),
    }),
  imageSearch: (file, hintTags = "") => {
    const formData = new FormData();
    formData.append("file", file);
    if (hintTags) formData.append("hint_tags", hintTags);
    return apiRequest("/api/v1/search/image", { method: "POST", body: formData });
  },

  // Recommendations & Chatbot (D2)
  getRecommendations: (limit = 6, simulateAiError = false) =>
    apiRequest(`/api/v1/recommendations?limit=${limit}&simulate_ai_error=${simulateAiError}`),
  getBudgetAlternatives: (productId, maxBudget = null) => {
    const q = maxBudget ? `?max_budget=${maxBudget}` : "";
    return apiRequest(`/api/v1/recommendations/alternatives/${productId}${q}`);
  },
  recordInteraction: (body) => apiRequest("/api/v1/interactions", { method: "POST", body: JSON.stringify(body) }),
  createChatSession: (body) => apiRequest("/api/v1/chat/sessions", { method: "POST", body: JSON.stringify(body) }),
  getChatSession: (id) => apiRequest(`/api/v1/chat/sessions/${id}`),
  sendChatMessage: (sessionId, body) =>
    apiRequest(`/api/v1/chat/sessions/${sessionId}/messages`, { method: "POST", body: JSON.stringify(body) }),

  // Cart & Wishlist (D4)
  getCart: () => apiRequest("/api/v1/cart"),
  addToCart: (productId, quantity = 1) =>
    apiRequest("/api/v1/cart/items", { method: "POST", body: JSON.stringify({ product_id: productId, quantity }) }),
  updateCartItem: (itemId, quantity) =>
    apiRequest(`/api/v1/cart/items/${itemId}`, { method: "PATCH", body: JSON.stringify({ quantity }) }),
  removeCartItem: (itemId) => apiRequest(`/api/v1/cart/items/${itemId}`, { method: "DELETE" }),
  getWishlist: () => apiRequest("/api/v1/wishlist"),
  addToWishlist: (productId) => apiRequest(`/api/v1/wishlist/${productId}`, { method: "POST" }),
  removeFromWishlist: (productId) => apiRequest(`/api/v1/wishlist/${productId}`, { method: "DELETE" }),

  // Checkout, Payments, Tracking & Returns (D4, D5, D6)
  checkout: (body) => apiRequest("/api/v1/orders/checkout", { method: "POST", body: JSON.stringify(body) }),
  simulatePayment: (body) => apiRequest("/api/v1/payments/simulate", { method: "POST", body: JSON.stringify(body) }),
  getPayment: (orderId) => apiRequest(`/api/v1/payments/${orderId}`),
  getOrders: () => apiRequest("/api/v1/orders"),
  getOrder: (orderId) => apiRequest(`/api/v1/orders/${orderId}`),
  getTracking: (orderId) => apiRequest(`/api/v1/tracking/${orderId}`),
  advanceTracking: (orderId, body) =>
    apiRequest(`/api/v1/tracking/${orderId}/advance`, { method: "POST", body: JSON.stringify(body) }),
  requestReturn: (orderId, body) =>
    apiRequest(`/api/v1/orders/${orderId}/returns`, { method: "POST", body: JSON.stringify(body) }),
  getReturns: () => apiRequest("/api/v1/returns"),

  // Seller Dashboard & Inventory (Phase 5)
  getSellerDashboard: () => apiRequest("/api/v1/seller/dashboard"),
  getSellerProducts: () => apiRequest("/api/v1/seller/products"),
  createSellerProduct: (body) =>
    apiRequest("/api/v1/seller/products", { method: "POST", body: JSON.stringify(body) }),
  updateSellerProduct: (id, body) =>
    apiRequest(`/api/v1/seller/products/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  deleteSellerProduct: (id) =>
    apiRequest(`/api/v1/seller/products/${id}`, { method: "DELETE" }),
  createSellerOffer: (body) =>
    apiRequest("/api/v1/seller/offers", { method: "POST", body: JSON.stringify(body) }),
  getSellerOrders: () => apiRequest("/api/v1/seller/orders"),

  // Admin Portal (Phase 5)
  getAdminOverview: () => apiRequest("/api/v1/admin/overview"),
  getAdminUsers: () => apiRequest("/api/v1/admin/users"),
  updateAdminUser: (id, body) =>
    apiRequest(`/api/v1/admin/users/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  getAdminReturns: () => apiRequest("/api/v1/admin/returns"),
  processAdminReturn: (id, body) =>
    apiRequest(`/api/v1/admin/returns/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  getAdminAuditLogs: () => apiRequest("/api/v1/admin/audit-logs"),
  resolveAdminAuditLog: (id) =>
    apiRequest(`/api/v1/admin/audit-logs/${id}/resolve`, { method: "PATCH" }),

  // System Health
  getHealth: () => apiRequest("/health"),
  getSchemaSummary: () => apiRequest("/api/v1/system/schema-summary"),
};
