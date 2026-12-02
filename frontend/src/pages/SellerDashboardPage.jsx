import React, { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  BarChart3,
  Box,
  Edit3,
  Package,
  Plus,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Store,
  Tag,
  Trash2,
  Truck,
  X,
} from "lucide-react";
import { api } from "../api/client";
import { useApp } from "../context/AppContext";

const EMPTY_PRODUCT_FORM = {
  category_id: 1,
  sku: "",
  title: "",
  brand: "",
  short_description: "",
  description: "",
  mrp: "",
  price: "",
  tax_rate_percent: 18,
  stock_quantity: 15,
  low_stock_threshold: 10,
  is_returnable: true,
  return_window_days: 7,
  image_url: "https://placehold.co/600x400/1e293b/f8fafc?text=ShopAI+Product",
  tags_text: "",
};

function alertBadge(level) {
  if (level === "stockout_risk" || level === "out_of_stock") return "bg-rose-100 text-rose-800";
  if (level === "low_stock") return "bg-amber-100 text-amber-800";
  if (level === "surge_expected") return "bg-indigo-100 text-indigo-800";
  return "bg-emerald-100 text-emerald-800";
}

export function SellerDashboardPage() {
  const { user, setAuthModalOpen, navigate, showToast, t } = useApp();
  const [tab, setTab] = useState("demand"); // demand | products | offers | orders
  const [dashboard, setDashboard] = useState(null);
  const [products, setProducts] = useState([]);
  const [orders, setOrders] = useState([]);
  const [categories, setCategories] = useState([]);
  const [offers, setOffers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Product modal
  const [productModalOpen, setProductModalOpen] = useState(false);
  const [editingProduct, setEditingProduct] = useState(null);
  const [prodForm, setProdForm] = useState(EMPTY_PRODUCT_FORM);
  const [savingProd, setSavingProd] = useState(false);

  // Quick stock edit map
  const [stockDrafts, setStockDrafts] = useState({});

  // Offer form
  const [offerForm, setOfferForm] = useState({
    product_id: "",
    category_id: "",
    title: "",
    promo_code: "",
    discount_type: "percent",
    discount_value: 10,
    min_order_amount: 500,
    is_personalized: false,
  });
  const [savingOffer, setSavingOffer] = useState(false);

  // Advance tracking state
  const [advancingOrderId, setAdvancingOrderId] = useState(null);

  const isAuthorized = user && (user.role === "seller" || user.role === "admin");

  const loadAll = useCallback(async () => {
    if (!isAuthorized) return;
    setLoading(true);
    setError("");
    try {
      const [dash, prods, ords, cats, offs] = await Promise.all([
        api.getSellerDashboard(),
        api.getSellerProducts(),
        api.getSellerOrders(),
        api.getCategories(),
        api.getOffers(),
      ]);
      setDashboard(dash);
      setProducts(prods);
      setOrders(ords);
      setCategories(cats);
      setOffers(offs);
      const drafts = {};
      prods.forEach((p) => {
        drafts[p.id] = p.stock_quantity;
      });
      setStockDrafts(drafts);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [isAuthorized]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  if (!user) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center space-y-4">
        <Store className="w-12 h-12 text-emerald-600 mx-auto" />
        <h1 className="text-xl font-bold text-slate-900">{t.sellerPortal}</h1>
        <p className="text-sm text-slate-600">
          Sign in with a Seller account (e.g. <span className="font-mono">seller.tech@example.com</span>) to manage
          products, offers, orders, and AI demand forecasts.
        </p>
        <button
          type="button"
          onClick={() => setAuthModalOpen(true)}
          className="px-5 py-2.5 rounded-xl bg-emerald-600 text-white text-xs font-semibold hover:bg-emerald-700"
        >
          {t.signIn}
        </button>
      </div>
    );
  }

  if (!isAuthorized) {
    return (
      <div className="bg-white rounded-2xl border border-rose-200 p-10 text-center space-y-3">
        <ShieldAlert className="w-12 h-12 text-rose-500 mx-auto" />
        <h1 className="text-xl font-bold text-slate-900">Seller Access Required</h1>
        <p className="text-sm text-slate-600">
          Your current account ({user.email}) has role <strong>{user.role}</strong>. Sign in as a Seller or Admin to
          open this portal.
        </p>
        <button
          type="button"
          onClick={() => navigate("/")}
          className="px-4 py-2 rounded-xl bg-indigo-600 text-white text-xs font-semibold"
        >
          {t.backToHome}
        </button>
      </div>
    );
  }

  const openAddProduct = () => {
    setEditingProduct(null);
    setProdForm({
      ...EMPTY_PRODUCT_FORM,
      category_id: categories[0]?.id || 1,
    });
    setProductModalOpen(true);
  };

  const openEditProduct = (prod) => {
    setEditingProduct(prod);
    setProdForm({
      category_id: prod.category_id,
      sku: prod.sku,
      title: prod.title,
      brand: prod.brand,
      short_description: prod.short_description,
      description: prod.description,
      mrp: prod.mrp,
      price: prod.price,
      tax_rate_percent: prod.tax_rate_percent,
      stock_quantity: prod.stock_quantity,
      low_stock_threshold: prod.low_stock_threshold,
      is_returnable: prod.is_returnable,
      return_window_days: prod.return_window_days,
      image_url: prod.image_url,
      tags_text: (prod.tags_json || []).join(", "),
    });
    setProductModalOpen(true);
  };

  const handleSaveProduct = async (e) => {
    e.preventDefault();
    const mrp = Number(prodForm.mrp);
    const price = Number(prodForm.price);
    if (price > mrp) {
      showToast("Selling price cannot exceed MRP.", "error");
      return;
    }
    setSavingProd(true);
    try {
      const tags = prodForm.tags_text
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      const basePayload = {
        category_id: Number(prodForm.category_id),
        title: prodForm.title,
        brand: prodForm.brand,
        short_description: prodForm.short_description,
        description: prodForm.description,
        mrp,
        price,
        tax_rate_percent: Number(prodForm.tax_rate_percent),
        stock_quantity: Number(prodForm.stock_quantity),
        low_stock_threshold: Number(prodForm.low_stock_threshold),
        is_returnable: Boolean(prodForm.is_returnable),
        return_window_days: Number(prodForm.return_window_days),
        image_url: prodForm.image_url,
        tags_json: tags,
      };
      if (editingProduct) {
        await api.updateSellerProduct(editingProduct.id, basePayload);
        showToast("Product updated successfully!", "success");
      } else {
        await api.createSellerProduct({ ...basePayload, sku: prodForm.sku });
        showToast("Product created successfully!", "success");
      }
      setProductModalOpen(false);
      await loadAll();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setSavingProd(false);
    }
  };

  const handleQuickStockUpdate = async (productId, newQty) => {
    const qty = Number(newQty);
    if (Number.isNaN(qty) || qty < 0) {
      showToast("Stock quantity cannot be negative.", "error");
      return;
    }
    try {
      await api.updateSellerProduct(productId, { stock_quantity: qty });
      showToast("Stock updated!", "success");
      await loadAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleToggleActive = async (prod) => {
    try {
      await api.updateSellerProduct(prod.id, { is_active: !prod.is_active });
      showToast(prod.is_active ? "Product deactivated" : "Product reactivated", "info");
      await loadAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleDeleteProduct = async (prod) => {
    if (!window.confirm(`Delete or deactivate "${prod.title}"?`)) return;
    try {
      const res = await api.deleteSellerProduct(prod.id);
      showToast(res.message, "info");
      await loadAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleCreateOffer = async (e) => {
    e.preventDefault();
    setSavingOffer(true);
    try {
      await api.createSellerOffer({
        product_id: offerForm.product_id ? Number(offerForm.product_id) : null,
        category_id: offerForm.category_id ? Number(offerForm.category_id) : null,
        title: offerForm.title,
        promo_code: offerForm.promo_code.trim() || null,
        discount_type: offerForm.discount_type,
        discount_value: Number(offerForm.discount_value),
        min_order_amount: Number(offerForm.min_order_amount),
        is_personalized: Boolean(offerForm.is_personalized),
      });
      showToast("Offer published!", "success");
      setOfferForm({
        product_id: "",
        category_id: "",
        title: "",
        promo_code: "",
        discount_type: "percent",
        discount_value: 10,
        min_order_amount: 500,
        is_personalized: false,
      });
      await loadAll();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setSavingOffer(false);
    }
  };

  const handleAdvanceTracking = async (orderId) => {
    setAdvancingOrderId(orderId);
    try {
      const res = await api.advanceTracking(orderId, {});
      showToast(`Shipment advanced to: ${res.current_status.replace(/_/g, " ")}`, "success");
      await loadAll();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setAdvancingOrderId(null);
    }
  };

  // Aggregate sales report by product
  const salesByProduct = orders.reduce((acc, item) => {
    if (item.order_status === "cancelled") return acc;
    if (!acc[item.product_id]) {
      acc[item.product_id] = { title: item.product_title, units: 0, revenue: 0 };
    }
    acc[item.product_id].units += item.quantity;
    acc[item.product_id].revenue += item.line_total;
    return acc;
  }, {});

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-700">
            Seller Portal · {dashboard?.store_name || user.full_name}
          </span>
          <h1 className="text-2xl font-bold text-slate-900">Seller Dashboard &amp; AI Demand Insights</h1>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={loadAll}
            className="px-3 py-2 rounded-xl border border-slate-200 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50 inline-flex items-center gap-1.5"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
          <button
            type="button"
            onClick={openAddProduct}
            className="px-4 py-2 rounded-xl bg-emerald-600 text-white text-xs font-semibold hover:bg-emerald-700 inline-flex items-center gap-1.5"
          >
            <Plus className="w-4 h-4" />
            Add Product
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700">{error}</div>
      )}

      {loading && !dashboard ? (
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
          {[1, 2, 3, 4, 5].map((n) => (
            <div key={n} className="h-24 rounded-2xl bg-slate-200 animate-pulse" />
          ))}
        </div>
      ) : (
        dashboard && (
          <>
            {/* KPIs */}
            <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
              <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm">
                <p className="text-xs text-slate-500">Active Products</p>
                <p className="text-2xl font-bold text-slate-900 mt-1">{dashboard.kpis.active_products}</p>
              </div>
              <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm">
                <p className="text-xs text-slate-500">Total Orders</p>
                <p className="text-2xl font-bold text-slate-900 mt-1">{dashboard.kpis.total_orders}</p>
              </div>
              <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm">
                <p className="text-xs text-slate-500">Units Sold</p>
                <p className="text-2xl font-bold text-slate-900 mt-1">{dashboard.kpis.total_units_sold}</p>
              </div>
              <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm">
                <p className="text-xs text-slate-500">Total Revenue</p>
                <p className="text-2xl font-bold text-emerald-700 mt-1">
                  ₹{dashboard.kpis.total_revenue.toLocaleString("en-IN")}
                </p>
              </div>
              <div className="bg-white p-4 rounded-2xl border border-amber-200 bg-amber-50/40 shadow-sm">
                <p className="text-xs text-amber-800">Low-Stock Alerts</p>
                <p className="text-2xl font-bold text-amber-700 mt-1">{dashboard.kpis.low_stock_count}</p>
              </div>
            </div>

            {/* Sub-navigation tabs */}
            <div className="flex flex-wrap gap-2 bg-slate-100 p-1 rounded-xl w-fit">
              {[
                { id: "demand", label: "AI Demand & Alerts", icon: Sparkles },
                { id: "products", label: `Products & Stock (${products.length})`, icon: Box },
                { id: "offers", label: "Offers & Promos", icon: Tag },
                { id: "orders", label: `Orders & Sales Report (${orders.length})`, icon: BarChart3 },
              ].map((item) => {
                const Icon = item.icon;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setTab(item.id)}
                    className={`px-3.5 py-2 rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 transition ${
                      tab === item.id ? "bg-white text-emerald-700 shadow-sm" : "text-slate-600 hover:text-slate-900"
                    }`}
                  >
                    <Icon className="w-3.5 h-3.5" />
                    {item.label}
                  </button>
                );
              })}
            </div>

            {/* Tab 1: AI Demand & Low-Inventory Alerts */}
            {tab === "demand" && (
              <div className="space-y-6">
                {dashboard.low_stock_alerts.length > 0 && (
                  <div className="bg-amber-50 border border-amber-200 rounded-2xl p-5 space-y-3">
                    <h2 className="text-sm font-bold text-amber-900 flex items-center gap-2">
                      <AlertTriangle className="w-4 h-4 text-amber-600" />
                      Low-Inventory Alerts ({dashboard.low_stock_alerts.length})
                    </h2>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                      {dashboard.low_stock_alerts.map((al) => (
                        <div
                          key={al.product_id}
                          className="bg-white p-3.5 rounded-xl border border-amber-200 flex items-center justify-between gap-3 text-xs"
                        >
                          <div>
                            <p className="font-bold text-slate-900">{al.title}</p>
                            <p className="text-slate-500">
                              SKU: {al.sku} · Stock: <strong className="text-rose-600">{al.stock_quantity}</strong> /
                              Threshold: {al.low_stock_threshold}
                            </p>
                          </div>
                          <button
                            type="button"
                            onClick={() => handleQuickStockUpdate(al.product_id, al.stock_quantity + 20)}
                            className="px-3 py-1.5 rounded-lg bg-emerald-600 text-white font-semibold hover:bg-emerald-700 shrink-0"
                          >
                            +20 Restock
                          </button>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-4">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-base font-bold text-slate-900">AI 30-Day Demand Predictions</h2>
                      <p className="text-xs text-slate-500">
                        Projected units combine historical orders, search/cart/view velocity, and product ratings.
                      </p>
                    </div>
                  </div>

                  {dashboard.demand_forecasts.length === 0 ? (
                    <p className="text-xs text-slate-500 py-6 text-center">No active products to forecast.</p>
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs text-left border-collapse">
                        <thead>
                          <tr className="border-b border-slate-200 text-slate-500 uppercase">
                            <th className="py-2.5 px-3">Product</th>
                            <th className="py-2.5 px-3">Stock</th>
                            <th className="py-2.5 px-3">30d Forecast</th>
                            <th className="py-2.5 px-3">Confidence</th>
                            <th className="py-2.5 px-3">Alert Level</th>
                            <th className="py-2.5 px-3">AI Explanation</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {dashboard.demand_forecasts.map((f) => (
                            <tr key={f.product_id} className="hover:bg-slate-50">
                              <td className="py-3 px-3">
                                <p className="font-bold text-slate-900">{f.title}</p>
                                <p className="font-mono text-[11px] text-slate-400">{f.sku}</p>
                              </td>
                              <td className="py-3 px-3 font-semibold">
                                {f.current_stock}{" "}
                                <span className="text-slate-400 font-normal">(min {f.low_stock_threshold})</span>
                              </td>
                              <td className="py-3 px-3 font-bold text-indigo-700">{f.predicted_units} units</td>
                              <td className="py-3 px-3">{Math.round(f.confidence_score * 100)}%</td>
                              <td className="py-3 px-3">
                                <span
                                  className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${alertBadge(
                                    f.alert_level
                                  )}`}
                                >
                                  {f.alert_level.replace(/_/g, " ")}
                                </span>
                              </td>
                              <td className="py-3 px-3 text-slate-600 max-w-xs">{f.explanation}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Tab 2: Products & Stock Management */}
            {tab === "products" && (
              <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm overflow-x-auto">
                {products.length === 0 ? (
                  <div className="text-center py-8 text-sm text-slate-500">
                    You have no products yet. Click &ldquo;Add Product&rdquo; to publish your first item.
                  </div>
                ) : (
                  <table className="w-full text-xs text-left border-collapse">
                    <thead>
                      <tr className="border-b border-slate-200 text-slate-500 uppercase">
                        <th className="py-2.5 px-3">Product</th>
                        <th className="py-2.5 px-3">Price / MRP</th>
                        <th className="py-2.5 px-3">Stock Control</th>
                        <th className="py-2.5 px-3">Status</th>
                        <th className="py-2.5 px-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {products.map((p) => (
                        <tr key={p.id} className="hover:bg-slate-50">
                          <td className="py-3 px-3">
                            <div className="flex items-center gap-3">
                              <img
                                src={p.image_url}
                                alt={p.title}
                                className="w-10 h-10 rounded-lg object-cover bg-slate-100"
                              />
                              <div>
                                <p className="font-bold text-slate-900">{p.title}</p>
                                <p className="text-[11px] text-slate-500">
                                  {p.category_name} · <span className="font-mono">{p.sku}</span>
                                </p>
                              </div>
                            </div>
                          </td>
                          <td className="py-3 px-3">
                            <span className="font-bold text-slate-900">₹{p.price.toLocaleString("en-IN")}</span>
                            <span className="block text-[11px] text-slate-400 line-through">
                              ₹{p.mrp.toLocaleString("en-IN")}
                            </span>
                          </td>
                          <td className="py-3 px-3">
                            <div className="flex items-center gap-1.5">
                              <input
                                type="number"
                                min={0}
                                value={stockDrafts[p.id] ?? p.stock_quantity}
                                onChange={(e) =>
                                  setStockDrafts((prev) => ({ ...prev, [p.id]: e.target.value }))
                                }
                                className="w-16 px-2 py-1 border border-slate-300 rounded-lg text-center"
                              />
                              <button
                                type="button"
                                onClick={() => handleQuickStockUpdate(p.id, stockDrafts[p.id])}
                                className="px-2 py-1 rounded-lg bg-slate-100 hover:bg-emerald-100 text-slate-700 hover:text-emerald-800 font-semibold"
                              >
                                Save
                              </button>
                            </div>
                          </td>
                          <td className="py-3 px-3">
                            <button
                              type="button"
                              onClick={() => handleToggleActive(p)}
                              className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                                p.is_active ? "bg-emerald-100 text-emerald-800" : "bg-slate-200 text-slate-600"
                              }`}
                            >
                              {p.is_active ? "Active" : "Inactive"}
                            </button>
                          </td>
                          <td className="py-3 px-3 text-right space-x-2">
                            <button
                              type="button"
                              onClick={() => openEditProduct(p)}
                              className="p-1.5 rounded-lg border border-slate-200 text-slate-600 hover:text-indigo-600"
                              title="Edit product"
                            >
                              <Edit3 className="w-3.5 h-3.5" />
                            </button>
                            <button
                              type="button"
                              onClick={() => handleDeleteProduct(p)}
                              className="p-1.5 rounded-lg border border-slate-200 text-slate-600 hover:text-rose-600"
                              title="Delete or deactivate"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            )}

            {/* Tab 3: Offers & Promo Codes */}
            {tab === "offers" && (
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <form
                  onSubmit={handleCreateOffer}
                  className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3 text-xs"
                >
                  <h2 className="text-base font-bold text-slate-900">Create Offer / Promo Code</h2>
                  <input
                    type="text"
                    required
                    value={offerForm.title}
                    onChange={(e) => setOfferForm({ ...offerForm, title: e.target.value })}
                    placeholder="Offer title (e.g. Festive 15% Off Audio)"
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl"
                  />
                  <input
                    type="text"
                    value={offerForm.promo_code}
                    onChange={(e) => setOfferForm({ ...offerForm, promo_code: e.target.value })}
                    placeholder="Promo code (e.g. AUDIO15)"
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl font-mono uppercase"
                  />
                  <div className="grid grid-cols-2 gap-2">
                    <select
                      value={offerForm.discount_type}
                      onChange={(e) => setOfferForm({ ...offerForm, discount_type: e.target.value })}
                      className="px-3 py-2 border border-slate-300 rounded-xl bg-white"
                    >
                      <option value="percent">Percent (%)</option>
                      <option value="flat">Flat (₹)</option>
                    </select>
                    <input
                      type="number"
                      required
                      min={1}
                      value={offerForm.discount_value}
                      onChange={(e) => setOfferForm({ ...offerForm, discount_value: e.target.value })}
                      placeholder="Value"
                      className="px-3 py-2 border border-slate-300 rounded-xl"
                    />
                  </div>
                  <select
                    value={offerForm.product_id}
                    onChange={(e) => setOfferForm({ ...offerForm, product_id: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl bg-white"
                  >
                    <option value="">All My Products (or pick specific product)</option>
                    {products.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.title}
                      </option>
                    ))}
                  </select>
                  <select
                    value={offerForm.category_id}
                    onChange={(e) => setOfferForm({ ...offerForm, category_id: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl bg-white"
                  >
                    <option value="">All Categories (optional scope)</option>
                    {categories.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                  <input
                    type="number"
                    min={0}
                    value={offerForm.min_order_amount}
                    onChange={(e) => setOfferForm({ ...offerForm, min_order_amount: e.target.value })}
                    placeholder="Min Order Amount (₹)"
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl"
                  />
                  <label className="flex items-center gap-2 cursor-pointer text-slate-700">
                    <input
                      type="checkbox"
                      checked={offerForm.is_personalized}
                      onChange={(e) => setOfferForm({ ...offerForm, is_personalized: e.target.checked })}
                    />
                    Mark as personalized offer
                  </label>
                  <button
                    type="submit"
                    disabled={savingOffer}
                    className="w-full py-2.5 rounded-xl bg-emerald-600 text-white font-semibold hover:bg-emerald-700"
                  >
                    {savingOffer ? "Publishing..." : "Publish Offer"}
                  </button>
                </form>

                <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
                  <h2 className="text-base font-bold text-slate-900">Active Platform Offers ({offers.length})</h2>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                    {offers.map((o) => (
                      <div key={o.id} className="p-3.5 rounded-xl border border-slate-200 bg-slate-50 space-y-1">
                        <div className="flex items-center justify-between">
                          <span className="font-bold text-slate-900">{o.title}</span>
                          {o.promo_code && (
                            <span className="font-mono px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 font-bold">
                              {o.promo_code}
                            </span>
                          )}
                        </div>
                        <p className="text-slate-600">
                          Discount:{" "}
                          <strong>
                            {o.discount_type === "percent" ? `${o.discount_value}%` : `₹${o.discount_value}`}
                          </strong>{" "}
                          · Min Order: ₹{o.min_order_amount}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* Tab 4: Orders & Sales Report */}
            {tab === "orders" && (
              <div className="space-y-6">
                {/* Product Sales Summary */}
                <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
                  <h2 className="text-base font-bold text-slate-900">Sales Report by Product</h2>
                  {Object.keys(salesByProduct).length === 0 ? (
                    <p className="text-xs text-slate-500">No completed sales yet.</p>
                  ) : (
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
                      {Object.entries(salesByProduct).map(([pid, stats]) => (
                        <div key={pid} className="p-3.5 rounded-xl border border-slate-200 bg-slate-50">
                          <p className="font-bold text-slate-900 truncate">{stats.title}</p>
                          <div className="flex justify-between mt-1.5 text-slate-600">
                            <span>Units Sold: {stats.units}</span>
                            <span className="font-bold text-emerald-700">
                              ₹{stats.revenue.toLocaleString("en-IN")}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Order Line Items + Advance Shipment */}
                <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm overflow-x-auto">
                  <h2 className="text-base font-bold text-slate-900 mb-3">Seller Order Items &amp; Fulfillment</h2>
                  {orders.length === 0 ? (
                    <p className="text-xs text-slate-500 py-4 text-center">No orders received yet.</p>
                  ) : (
                    <table className="w-full text-xs text-left border-collapse">
                      <thead>
                        <tr className="border-b border-slate-200 text-slate-500 uppercase">
                          <th className="py-2.5 px-3">Order</th>
                          <th className="py-2.5 px-3">Product</th>
                          <th className="py-2.5 px-3">Qty</th>
                          <th className="py-2.5 px-3">Line Total</th>
                          <th className="py-2.5 px-3">Status</th>
                          <th className="py-2.5 px-3 text-right">Fulfillment</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {orders.map((o, idx) => (
                          <tr key={`${o.order_id}-${o.product_id}-${idx}`} className="hover:bg-slate-50">
                            <td className="py-3 px-3">
                              <p className="font-mono font-bold text-slate-900">{o.order_number}</p>
                              <p className="text-[11px] text-slate-400">
                                {new Date(o.created_at).toLocaleDateString()}
                              </p>
                            </td>
                            <td className="py-3 px-3 font-medium text-slate-800">{o.product_title}</td>
                            <td className="py-3 px-3">{o.quantity}</td>
                            <td className="py-3 px-3 font-bold">₹{o.line_total.toLocaleString("en-IN")}</td>
                            <td className="py-3 px-3">
                              <span className="px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-700 font-semibold uppercase text-[10px]">
                                {o.order_status.replace(/_/g, " ")}
                              </span>
                            </td>
                            <td className="py-3 px-3 text-right">
                              {["placed", "confirmed", "packed", "shipped", "in_transit", "out_for_delivery"].includes(
                                o.order_status
                              ) && (
                                <button
                                  type="button"
                                  disabled={advancingOrderId === o.order_id}
                                  onClick={() => handleAdvanceTracking(o.order_id)}
                                  className="px-2.5 py-1 rounded-lg bg-indigo-600 text-white font-semibold hover:bg-indigo-700 inline-flex items-center gap-1"
                                >
                                  <Truck className="w-3 h-3" />
                                  Advance Shipment
                                </button>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </div>
              </div>
            )}
          </>
        )
      )}

      {/* Add / Edit Product Modal */}
      {productModalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-xl w-full shadow-2xl border border-slate-200 overflow-hidden">
            <div className="px-5 py-4 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
              <h3 className="font-bold text-slate-900 flex items-center gap-2">
                <Package className="w-4 h-4 text-emerald-600" />
                {editingProduct ? `Edit Product (${editingProduct.sku})` : "Add New Product"}
              </h3>
              <button
                type="button"
                onClick={() => setProductModalOpen(false)}
                className="p-1 text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSaveProduct} className="p-5 space-y-3 text-xs max-h-[78vh] overflow-y-auto">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Category</label>
                  <select
                    value={prodForm.category_id}
                    onChange={(e) => setProdForm({ ...prodForm, category_id: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl bg-white"
                  >
                    {categories.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </div>
                {!editingProduct && (
                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">SKU</label>
                    <input
                      type="text"
                      required
                      minLength={3}
                      value={prodForm.sku}
                      onChange={(e) => setProdForm({ ...prodForm, sku: e.target.value })}
                      placeholder="e.g. ELEC-KEY-PRO"
                      className="w-full px-3 py-2 border border-slate-300 rounded-xl font-mono"
                    />
                  </div>
                )}
                <div className={editingProduct ? "" : "sm:col-span-2"}>
                  <label className="block font-semibold text-slate-700 mb-1">Title</label>
                  <input
                    type="text"
                    required
                    minLength={3}
                    value={prodForm.title}
                    onChange={(e) => setProdForm({ ...prodForm, title: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Brand</label>
                  <input
                    type="text"
                    required
                    value={prodForm.brand}
                    onChange={(e) => setProdForm({ ...prodForm, brand: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">MRP (₹)</label>
                  <input
                    type="number"
                    required
                    min={1}
                    step="0.01"
                    value={prodForm.mrp}
                    onChange={(e) => setProdForm({ ...prodForm, mrp: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Selling Price (₹)</label>
                  <input
                    type="number"
                    required
                    min={1}
                    step="0.01"
                    value={prodForm.price}
                    onChange={(e) => setProdForm({ ...prodForm, price: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Stock Quantity</label>
                  <input
                    type="number"
                    required
                    min={0}
                    value={prodForm.stock_quantity}
                    onChange={(e) => setProdForm({ ...prodForm, stock_quantity: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Low-Stock Threshold</label>
                  <input
                    type="number"
                    required
                    min={0}
                    value={prodForm.low_stock_threshold}
                    onChange={(e) => setProdForm({ ...prodForm, low_stock_threshold: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">GST (%)</label>
                  <input
                    type="number"
                    min={0}
                    max={50}
                    value={prodForm.tax_rate_percent}
                    onChange={(e) => setProdForm({ ...prodForm, tax_rate_percent: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Return Window (days)</label>
                  <input
                    type="number"
                    min={0}
                    max={90}
                    value={prodForm.return_window_days}
                    onChange={(e) => setProdForm({ ...prodForm, return_window_days: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block font-semibold text-slate-700 mb-1">Short Description</label>
                  <input
                    type="text"
                    required
                    minLength={5}
                    value={prodForm.short_description}
                    onChange={(e) => setProdForm({ ...prodForm, short_description: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block font-semibold text-slate-700 mb-1">Full Description</label>
                  <textarea
                    required
                    minLength={5}
                    rows={2}
                    value={prodForm.description}
                    onChange={(e) => setProdForm({ ...prodForm, description: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block font-semibold text-slate-700 mb-1">Image URL</label>
                  <input
                    type="text"
                    value={prodForm.image_url}
                    onChange={(e) => setProdForm({ ...prodForm, image_url: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block font-semibold text-slate-700 mb-1">Tags (comma-separated)</label>
                  <input
                    type="text"
                    value={prodForm.tags_text}
                    onChange={(e) => setProdForm({ ...prodForm, tags_text: e.target.value })}
                    placeholder="wireless, budget, ergonomic"
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl"
                  />
                </div>
                <label className="flex items-center gap-2 cursor-pointer sm:col-span-2">
                  <input
                    type="checkbox"
                    checked={prodForm.is_returnable}
                    onChange={(e) => setProdForm({ ...prodForm, is_returnable: e.target.checked })}
                  />
                  Item is returnable within return window
                </label>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setProductModalOpen(false)}
                  className="px-4 py-2 rounded-xl border border-slate-300 text-slate-600 font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={savingProd}
                  className="px-5 py-2 rounded-xl bg-emerald-600 text-white font-semibold hover:bg-emerald-700"
                >
                  {savingProd ? "Saving..." : editingProduct ? "Update Product" : "Create Product"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
