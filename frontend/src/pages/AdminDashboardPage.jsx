import React, { useCallback, useEffect, useState } from "react";
import {
  AlertOctagon,
  BarChart3,
  Boxes,
  CheckCircle2,
  Package,
  RefreshCw,
  RotateCcw,
  ShieldAlert,
  Truck,
  Users,
} from "lucide-react";
import { api } from "../api/client";
import { useApp } from "../context/AppContext";

export function AdminDashboardPage() {
  const { user, setAuthModalOpen, navigate, showToast, t } = useApp();
  const [tab, setTab] = useState("analytics"); // analytics | users | catalog | orders | alerts
  const [overview, setOverview] = useState(null);
  const [usersList, setUsersList] = useState([]);
  const [catalog, setCatalog] = useState([]);
  const [orders, setOrders] = useState([]);
  const [returns, setReturns] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [sellerInsights, setSellerInsights] = useState(null);

  const [roleFilter, setRoleFilter] = useState("all");
  const [alertFilter, setAlertFilter] = useState("unresolved"); // unresolved | all
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const isAuthorized = user?.role === "admin";

  const loadAll = useCallback(async () => {
    if (!isAuthorized) return;
    setLoading(true);
    setError("");
    try {
      const [ov, us, prods, ords, rets, logs, dash] = await Promise.all([
        api.getAdminOverview(),
        api.getAdminUsers(),
        api.getSellerProducts(),
        api.getOrders(),
        api.getAdminReturns(),
        api.getAdminAuditLogs(),
        api.getSellerDashboard(),
      ]);
      setOverview(ov);
      setUsersList(us);
      setCatalog(prods);
      setOrders(ords);
      setReturns(rets);
      setAuditLogs(logs);
      setSellerInsights(dash);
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
        <ShieldAlert className="w-12 h-12 text-violet-600 mx-auto" />
        <h1 className="text-xl font-bold text-slate-900">{t.adminPortal}</h1>
        <p className="text-sm text-slate-600">
          Sign in with the Admin account (<span className="font-mono">admin@example.com</span>) to oversee users,
          catalog, fulfillment, analytics, and fraud alerts.
        </p>
        <button
          type="button"
          onClick={() => setAuthModalOpen(true)}
          className="px-5 py-2.5 rounded-xl bg-violet-600 text-white text-xs font-semibold hover:bg-violet-700"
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
        <h1 className="text-xl font-bold text-slate-900">Administrator Access Required</h1>
        <p className="text-sm text-slate-600">
          Your current account ({user.email}) has role <strong>{user.role}</strong>.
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

  const handleUpdateUser = async (targetUser, updates) => {
    try {
      await api.updateAdminUser(targetUser.id, updates);
      showToast(`Updated ${targetUser.full_name}`, "success");
      await loadAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleToggleProductActive = async (prod) => {
    try {
      await api.updateSellerProduct(prod.id, { is_active: !prod.is_active });
      showToast(`${prod.title} ${prod.is_active ? "deactivated" : "activated"}`, "info");
      await loadAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleAdvanceShipment = async (orderId) => {
    try {
      const res = await api.advanceTracking(orderId, {});
      showToast(`Shipment moved to ${res.current_status.replace(/_/g, " ")}`, "success");
      await loadAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleReturnDecision = async (retId, status) => {
    try {
      await api.processAdminReturn(retId, { status });
      showToast(`Return #${retId} updated to ${status}`, "success");
      await loadAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleResolveAlert = async (logId) => {
    try {
      await api.resolveAdminAuditLog(logId);
      showToast(`Alert #${logId} marked resolved`, "success");
      await loadAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const filteredUsers = usersList.filter((u) => (roleFilter === "all" ? true : u.role === roleFilter));
  const filteredAlerts = auditLogs.filter((l) =>
    alertFilter === "unresolved" ? !l.is_resolved && (l.severity === "warning" || l.severity === "alert") : true
  );

  const categoryEntries = Object.entries(overview?.category_sales || {});
  const maxCatSale = Math.max(1, ...categoryEntries.map(([, v]) => v));

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <span className="text-[11px] font-bold uppercase tracking-wider text-violet-700">
            Admin Portal · RBAC Control Plane
          </span>
          <h1 className="text-2xl font-bold text-slate-900">Platform Oversight, Analytics &amp; Fraud Alerts</h1>
        </div>
        <button
          type="button"
          onClick={loadAll}
          className="px-3.5 py-2 rounded-xl border border-slate-200 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50 inline-flex items-center gap-1.5"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh Data
        </button>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700">{error}</div>
      )}

      {loading && !overview ? (
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
          {[1, 2, 3, 4, 5].map((n) => (
            <div key={n} className="h-24 rounded-2xl bg-slate-200 animate-pulse" />
          ))}
        </div>
      ) : (
        overview && (
          <>
            {/* Top KPIs */}
            <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
              <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm">
                <p className="text-xs text-slate-500">Total Users</p>
                <p className="text-2xl font-bold text-slate-900 mt-1">{overview.users.total}</p>
                <p className="text-[11px] text-slate-400">
                  {overview.users.customers}C · {overview.users.sellers}S · {overview.users.admins}A
                </p>
              </div>
              <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm">
                <p className="text-xs text-slate-500">Active Catalog</p>
                <p className="text-2xl font-bold text-slate-900 mt-1">
                  {overview.catalog.active_products} / {overview.catalog.total_products}
                </p>
                <p className="text-[11px] text-amber-600">{overview.catalog.low_stock_products} low stock</p>
              </div>
              <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm">
                <p className="text-xs text-slate-500">Platform GMV</p>
                <p className="text-2xl font-bold text-emerald-700 mt-1">
                  ₹{overview.orders.total_gmv.toLocaleString("en-IN")}
                </p>
                <p className="text-[11px] text-slate-400">
                  {overview.orders.active_or_completed_orders} valid orders
                </p>
              </div>
              <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm">
                <p className="text-xs text-slate-500">Open Returns</p>
                <p className="text-2xl font-bold text-indigo-700 mt-1">{overview.orders.open_returns}</p>
              </div>
              <div className="bg-white p-4 rounded-2xl border border-rose-200 bg-rose-50/40 shadow-sm">
                <p className="text-xs text-rose-800">Unresolved Alerts</p>
                <p className="text-2xl font-bold text-rose-700 mt-1">{overview.unresolved_alerts}</p>
              </div>
            </div>

            {/* Tabs */}
            <div className="flex flex-wrap gap-2 bg-slate-100 p-1 rounded-xl w-fit">
              {[
                { id: "analytics", label: "Sales & Trends", icon: BarChart3 },
                { id: "users", label: `Users (${usersList.length})`, icon: Users },
                { id: "catalog", label: `Catalog (${catalog.length})`, icon: Boxes },
                { id: "orders", label: `Fulfillment & Returns (${returns.length})`, icon: Package },
                { id: "alerts", label: `Fraud & Audit (${overview.unresolved_alerts})`, icon: AlertOctagon },
              ].map((item) => {
                const Icon = item.icon;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setTab(item.id)}
                    className={`px-3.5 py-2 rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 transition ${
                      tab === item.id ? "bg-white text-violet-700 shadow-sm" : "text-slate-600 hover:text-slate-900"
                    }`}
                  >
                    <Icon className="w-3.5 h-3.5" />
                    {item.label}
                  </button>
                );
              })}
            </div>

            {/* Tab 1: Sales & Trend Analytics */}
            {tab === "analytics" && (
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-4">
                  <h2 className="text-base font-bold text-slate-900">Category Sales Distribution</h2>
                  {categoryEntries.length === 0 ? (
                    <p className="text-xs text-slate-500">No category sales recorded yet.</p>
                  ) : (
                    <div className="space-y-3">
                      {categoryEntries.map(([cat, amount]) => {
                        const pct = Math.round((amount / maxCatSale) * 100);
                        return (
                          <div key={cat} className="space-y-1 text-xs">
                            <div className="flex justify-between font-semibold text-slate-700">
                              <span>{cat}</span>
                              <span className="text-slate-900">₹{amount.toLocaleString("en-IN")}</span>
                            </div>
                            <div className="h-2.5 bg-slate-100 rounded-full overflow-hidden">
                              <div className="h-full bg-violet-600 rounded-full" style={{ width: `${pct}%` }} />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>

                <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
                  <h2 className="text-base font-bold text-slate-900">Platform AI Demand Signals (Top Risks)</h2>
                  <div className="space-y-2 max-h-72 overflow-y-auto pr-1 text-xs">
                    {(sellerInsights?.demand_forecasts || []).slice(0, 6).map((f) => (
                      <div key={f.product_id} className="p-3 rounded-xl bg-slate-50 border border-slate-200 space-y-1">
                        <div className="flex justify-between items-center">
                          <span className="font-bold text-slate-900">{f.title}</span>
                          <span className="px-2 py-0.5 rounded-full bg-indigo-100 text-indigo-800 font-bold text-[10px] uppercase">
                            {f.alert_level.replace(/_/g, " ")}
                          </span>
                        </div>
                        <p className="text-slate-600">
                          Stock: <strong>{f.current_stock}</strong> · 30d Forecast:{" "}
                          <strong>{f.predicted_units} units</strong>
                        </p>
                        <p className="text-slate-500 text-[11px]">{f.explanation}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* Tab 2: User Management */}
            {tab === "users" && (
              <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-base font-bold text-slate-900">User Management (RBAC)</h2>
                  <div className="flex gap-1.5 text-xs">
                    {["all", "customer", "seller", "admin"].map((r) => (
                      <button
                        key={r}
                        type="button"
                        onClick={() => setRoleFilter(r)}
                        className={`px-3 py-1 rounded-lg font-semibold capitalize ${
                          roleFilter === r ? "bg-violet-600 text-white" : "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {r}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-xs text-left border-collapse">
                    <thead>
                      <tr className="border-b border-slate-200 text-slate-500 uppercase">
                        <th className="py-2.5 px-3">User</th>
                        <th className="py-2.5 px-3">Role</th>
                        <th className="py-2.5 px-3">Language / Consent</th>
                        <th className="py-2.5 px-3">Status</th>
                        <th className="py-2.5 px-3 text-right">Controls</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {filteredUsers.map((u) => (
                        <tr key={u.id} className="hover:bg-slate-50">
                          <td className="py-3 px-3">
                            <p className="font-bold text-slate-900">{u.full_name}</p>
                            <p className="text-slate-500">{u.email}</p>
                          </td>
                          <td className="py-3 px-3">
                            <select
                              value={u.role}
                              disabled={u.id === user.id}
                              onChange={(e) => handleUpdateUser(u, { role: e.target.value })}
                              className="px-2 py-1 border border-slate-300 rounded-lg bg-white font-semibold"
                            >
                              <option value="customer">customer</option>
                              <option value="seller">seller</option>
                              <option value="admin">admin</option>
                            </select>
                          </td>
                          <td className="py-3 px-3">
                            <span className="uppercase font-semibold">{u.preferred_language}</span> ·{" "}
                            <span className={u.personalization_consent ? "text-emerald-700" : "text-slate-400"}>
                              {u.personalization_consent ? "AI ON" : "AI OFF"}
                            </span>
                          </td>
                          <td className="py-3 px-3 space-x-1">
                            <span
                              className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                                u.is_active ? "bg-emerald-100 text-emerald-800" : "bg-rose-100 text-rose-800"
                              }`}
                            >
                              {u.is_active ? "Active" : "Suspended"}
                            </span>
                            <span
                              className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                                u.is_verified ? "bg-indigo-100 text-indigo-800" : "bg-amber-100 text-amber-800"
                              }`}
                            >
                              {u.is_verified ? "Verified" : "Unverified"}
                            </span>
                          </td>
                          <td className="py-3 px-3 text-right space-x-2">
                            {!u.is_verified && (
                              <button
                                type="button"
                                onClick={() => handleUpdateUser(u, { is_verified: true })}
                                className="px-2.5 py-1 rounded-lg bg-indigo-50 text-indigo-700 font-semibold hover:bg-indigo-100"
                              >
                                Verify
                              </button>
                            )}
                            <button
                              type="button"
                              disabled={u.id === user.id}
                              onClick={() => handleUpdateUser(u, { is_active: !u.is_active })}
                              className="px-2.5 py-1 rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-100 disabled:opacity-40"
                            >
                              {u.is_active ? "Deactivate" : "Reactivate"}
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* Tab 3: Catalog & Inventory Oversight */}
            {tab === "catalog" && (
              <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm overflow-x-auto">
                <h2 className="text-base font-bold text-slate-900 mb-3">Catalog &amp; Inventory Oversight</h2>
                <table className="w-full text-xs text-left border-collapse">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500 uppercase">
                      <th className="py-2.5 px-3">Product</th>
                      <th className="py-2.5 px-3">Category / Seller</th>
                      <th className="py-2.5 px-3">Price</th>
                      <th className="py-2.5 px-3">Stock</th>
                      <th className="py-2.5 px-3">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {catalog.map((p) => (
                      <tr key={p.id} className="hover:bg-slate-50">
                        <td className="py-3 px-3">
                          <button
                            type="button"
                            onClick={() => navigate(`/products/${p.id}`)}
                            className="font-bold text-slate-900 hover:text-indigo-600 text-left"
                          >
                            {p.title}
                          </button>
                          <p className="font-mono text-[11px] text-slate-400">{p.sku}</p>
                        </td>
                        <td className="py-3 px-3 text-slate-600">
                          {p.category_name} · Seller #{p.seller_id}
                        </td>
                        <td className="py-3 px-3 font-bold">₹{p.price.toLocaleString("en-IN")}</td>
                        <td className="py-3 px-3">
                          <span
                            className={`font-bold ${
                              p.stock_quantity <= p.low_stock_threshold ? "text-rose-600" : "text-emerald-700"
                            }`}
                          >
                            {p.stock_quantity}
                          </span>{" "}
                          <span className="text-slate-400">(min {p.low_stock_threshold})</span>
                        </td>
                        <td className="py-3 px-3">
                          <button
                            type="button"
                            onClick={() => handleToggleProductActive(p)}
                            className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                              p.is_active ? "bg-emerald-100 text-emerald-800" : "bg-slate-200 text-slate-600"
                            }`}
                          >
                            {p.is_active ? "Active" : "Inactive"}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {/* Tab 4: Fulfillment & Return Processing */}
            {tab === "orders" && (
              <div className="space-y-6">
                {/* Return Requests Queue */}
                <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
                  <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                    <RotateCcw className="w-4 h-4 text-violet-600" />
                    Return &amp; Refund Approvals ({returns.length})
                  </h2>
                  {returns.length === 0 ? (
                    <p className="text-xs text-slate-500">No return requests submitted.</p>
                  ) : (
                    <div className="space-y-2.5 text-xs">
                      {returns.map((ret) => (
                        <div
                          key={ret.id}
                          className="p-3.5 rounded-xl border border-slate-200 bg-slate-50 flex flex-wrap items-center justify-between gap-3"
                        >
                          <div>
                            <p className="font-bold text-slate-900">
                              Return #{ret.id} · Order #{ret.order_id} · ₹{ret.refund_amount.toLocaleString("en-IN")}
                            </p>
                            <p className="text-slate-600">{ret.reason}</p>
                            <p className="text-[11px] text-slate-500">
                              Status: <strong className="uppercase">{ret.status}</strong> · Refund:{" "}
                              <strong>{ret.refund_status}</strong>
                            </p>
                          </div>
                          <div className="flex flex-wrap gap-1.5">
                            {["approved", "pickup_scheduled", "refunded", "rejected"].map((decision) => (
                              <button
                                key={decision}
                                type="button"
                                disabled={ret.status === decision}
                                onClick={() => handleReturnDecision(ret.id, decision)}
                                className={`px-2.5 py-1 rounded-lg font-semibold capitalize ${
                                  decision === "rejected"
                                    ? "bg-rose-50 text-rose-700 hover:bg-rose-100"
                                    : "bg-indigo-50 text-indigo-700 hover:bg-indigo-100"
                                } disabled:opacity-40`}
                              >
                                {decision.replace(/_/g, " ")}
                              </button>
                            ))}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* All Platform Orders */}
                <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm overflow-x-auto">
                  <h2 className="text-base font-bold text-slate-900 mb-3">Order Fulfillment Tracking ({orders.length})</h2>
                  <table className="w-full text-xs text-left border-collapse">
                    <thead>
                      <tr className="border-b border-slate-200 text-slate-500 uppercase">
                        <th className="py-2.5 px-3">Order</th>
                        <th className="py-2.5 px-3">Amount</th>
                        <th className="py-2.5 px-3">Payment</th>
                        <th className="py-2.5 px-3">Order Status</th>
                        <th className="py-2.5 px-3 text-right">Shipment</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {orders.map((o) => (
                        <tr key={o.id} className="hover:bg-slate-50">
                          <td className="py-3 px-3">
                            <p className="font-mono font-bold text-slate-900">{o.order_number}</p>
                            <p className="text-[11px] text-slate-400">User #{o.user_id}</p>
                          </td>
                          <td className="py-3 px-3 font-bold">₹{o.total_amount.toLocaleString("en-IN")}</td>
                          <td className="py-3 px-3 uppercase">
                            {o.payment_method} · {o.payment_status}
                          </td>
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
                                onClick={() => handleAdvanceShipment(o.id)}
                                className="px-2.5 py-1 rounded-lg bg-violet-600 text-white font-semibold hover:bg-violet-700 inline-flex items-center gap-1"
                              >
                                <Truck className="w-3 h-3" />
                                Advance Tracking
                              </button>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* Tab 5: Fraud & Audit Alerts */}
            {tab === "alerts" && (
              <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-base font-bold text-slate-900">Management &amp; Fraud Review Alerts</h2>
                  <div className="flex gap-1.5 text-xs">
                    <button
                      type="button"
                      onClick={() => setAlertFilter("unresolved")}
                      className={`px-3 py-1 rounded-lg font-semibold ${
                        alertFilter === "unresolved" ? "bg-rose-600 text-white" : "bg-slate-100 text-slate-700"
                      }`}
                    >
                      Unresolved Alerts
                    </button>
                    <button
                      type="button"
                      onClick={() => setAlertFilter("all")}
                      className={`px-3 py-1 rounded-lg font-semibold ${
                        alertFilter === "all" ? "bg-violet-600 text-white" : "bg-slate-100 text-slate-700"
                      }`}
                    >
                      All Audit Logs ({auditLogs.length})
                    </button>
                  </div>
                </div>

                {filteredAlerts.length === 0 ? (
                  <div className="p-8 text-center text-xs text-slate-500">
                    No matching alerts or audit logs.
                  </div>
                ) : (
                  <div className="space-y-2.5 text-xs">
                    {filteredAlerts.map((log) => (
                      <div
                        key={log.id}
                        className={`p-3.5 rounded-xl border flex flex-wrap items-center justify-between gap-3 ${
                          !log.is_resolved && (log.severity === "warning" || log.severity === "alert")
                            ? "border-rose-200 bg-rose-50/40"
                            : "border-slate-200 bg-slate-50"
                        }`}
                      >
                        <div className="space-y-1">
                          <div className="flex items-center gap-2">
                            <span
                              className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                                log.severity === "alert"
                                  ? "bg-rose-600 text-white"
                                  : log.severity === "warning"
                                  ? "bg-amber-100 text-amber-800"
                                  : "bg-slate-200 text-slate-700"
                              }`}
                            >
                              {log.severity}
                            </span>
                            <span className="font-mono font-bold text-slate-900">{log.action}</span>
                            <span className="text-slate-500">
                              ({log.actor_role} · {log.resource_type} #{log.resource_id})
                            </span>
                          </div>
                          <p className="text-[11px] font-mono text-slate-600">
                            {JSON.stringify(log.details_json || {})}
                          </p>
                          <p className="text-[10px] text-slate-400">{new Date(log.created_at).toLocaleString()}</p>
                        </div>

                        {log.is_resolved ? (
                          <span className="inline-flex items-center gap-1 text-emerald-700 font-semibold">
                            <CheckCircle2 className="w-4 h-4" />
                            Resolved
                          </span>
                        ) : (
                          <button
                            type="button"
                            onClick={() => handleResolveAlert(log.id)}
                            className="px-3 py-1.5 rounded-lg bg-emerald-600 text-white font-semibold hover:bg-emerald-700"
                          >
                            Mark Resolved
                          </button>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </>
        )
      )}
    </div>
  );
}
