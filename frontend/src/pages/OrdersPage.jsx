import React, { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  MapPin,
  Package,
  RefreshCw,
  RotateCcw,
  Truck,
  X,
} from "lucide-react";
import { api } from "../api/client";
import { useApp } from "../context/AppContext";

const TRACKING_STEPS = ["label_created", "picked_up", "in_transit", "out_for_delivery", "delivered"];

function statusBadge(status) {
  const map = {
    delivered: "bg-emerald-100 text-emerald-800",
    confirmed: "bg-indigo-100 text-indigo-800",
    out_for_delivery: "bg-amber-100 text-amber-800",
    in_transit: "bg-sky-100 text-sky-800",
    return_requested: "bg-orange-100 text-orange-800",
    returned: "bg-slate-200 text-slate-800",
    cancelled: "bg-rose-100 text-rose-800",
    refunded: "bg-emerald-100 text-emerald-800",
    approved: "bg-indigo-100 text-indigo-800",
    rejected: "bg-rose-100 text-rose-800",
    requested: "bg-amber-100 text-amber-800",
    paid: "bg-emerald-100 text-emerald-800",
    failed: "bg-rose-100 text-rose-800",
    pending: "bg-amber-100 text-amber-800",
  };
  return map[status] || "bg-slate-100 text-slate-700";
}

export function OrdersPage({ searchQuery = "" }) {
  const { user, navigate, setAuthModalOpen, showToast, t } = useApp();
  const [tab, setTab] = useState("orders"); // orders | returns
  const [orders, setOrders] = useState([]);
  const [returns, setReturns] = useState([]);
  const [loading, setLoading] = useState(false);

  // Tracking modal state
  const [trackingOrder, setTrackingOrder] = useState(null);
  const [shipment, setShipment] = useState(null);
  const [trackingError, setTrackingError] = useState("");
  const [loadingTrack, setLoadingTrack] = useState(false);

  // Return modal state
  const [returnModalOrder, setReturnModalOrder] = useState(null);
  const [returnItemId, setReturnItemId] = useState("");
  const [returnReason, setReturnReason] = useState("Item did not meet expectations");
  const [returnComments, setReturnComments] = useState("");
  const [submittingReturn, setSubmittingReturn] = useState(false);
  const [returnError, setReturnError] = useState("");

  // Payment retry state
  const [retryingOrderId, setRetryingOrderId] = useState(null);

  const loadData = useCallback(async () => {
    if (!user) return;
    setLoading(true);
    try {
      const [ords, rets] = await Promise.all([api.getOrders(), api.getReturns()]);
      setOrders(ords);
      setReturns(rets);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  }, [user, showToast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const openTracking = useCallback(async (order) => {
    setTrackingOrder(order);
    setShipment(null);
    setTrackingError("");
    setLoadingTrack(true);
    try {
      const res = await api.getTracking(order.id);
      setShipment(res);
    } catch (err) {
      setTrackingError(err.message);
    } finally {
      setLoadingTrack(false);
    }
  }, []);

  useEffect(() => {
    const params = new URLSearchParams(searchQuery || "");
    const trackId = Number(params.get("track"));
    if (trackId && orders.length > 0) {
      const found = orders.find((o) => o.id === trackId);
      if (found) openTracking(found);
    }
  }, [searchQuery, orders, openTracking]);

  if (!user) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center space-y-4">
        <Package className="w-12 h-12 text-indigo-600 mx-auto" />
        <h1 className="text-xl font-bold text-slate-900">Orders, Tracking &amp; Returns</h1>
        <p className="text-sm text-slate-600">Sign in to view your orders, track deliveries live, or request returns.</p>
        <button
          type="button"
          onClick={() => setAuthModalOpen(true)}
          className="px-5 py-2.5 rounded-xl bg-indigo-600 text-white text-xs font-semibold"
        >
          {t.signIn}
        </button>
      </div>
    );
  }

  const handleRetryPayment = async (order) => {
    setRetryingOrderId(order.id);
    try {
      await api.simulatePayment({
        order_id: order.id,
        payment_method: order.payment_method === "cod" ? "upi" : order.payment_method,
        payment_details: { upi_id: "customer@okaxis", card_number: "4532110088994242" },
        simulate_fail: false,
      });
      showToast(`Payment completed for ${order.order_number}!`, "success");
      await loadData();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setRetryingOrderId(null);
    }
  };

  const handleSubmitReturn = async (e) => {
    e.preventDefault();
    if (!returnModalOrder) return;
    setSubmittingReturn(true);
    setReturnError("");
    try {
      await api.requestReturn(returnModalOrder.id, {
        order_item_id: returnItemId ? Number(returnItemId) : null,
        reason: returnReason,
        comments: returnComments || null,
      });
      showToast("Return request submitted!", "success");
      setReturnModalOrder(null);
      setReturnItemId("");
      setReturnComments("");
      await loadData();
      setTab("returns");
    } catch (err) {
      setReturnError(err.message);
    } finally {
      setSubmittingReturn(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Orders, Live Tracking &amp; Returns</h1>
          <p className="text-xs text-slate-500">Track shipments in real time or submit return/refund requests.</p>
        </div>

        <div className="flex gap-2 bg-slate-100 p-1 rounded-xl">
          <button
            type="button"
            onClick={() => setTab("orders")}
            className={`px-4 py-1.5 rounded-lg text-xs font-semibold transition ${
              tab === "orders" ? "bg-white text-indigo-700 shadow-sm" : "text-slate-600"
            }`}
          >
            Orders ({orders.length})
          </button>
          <button
            type="button"
            onClick={() => setTab("returns")}
            className={`px-4 py-1.5 rounded-lg text-xs font-semibold transition ${
              tab === "returns" ? "bg-white text-indigo-700 shadow-sm" : "text-slate-600"
            }`}
          >
            Returns &amp; Refunds ({returns.length})
          </button>
        </div>
      </div>

      {loading ? (
        <div className="p-8 text-center text-sm text-slate-500">Loading your order history...</div>
      ) : tab === "orders" ? (
        orders.length === 0 ? (
          <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center space-y-3">
            <Package className="w-10 h-10 text-slate-300 mx-auto" />
            <p className="text-sm text-slate-600">{t.emptyOrders}</p>
            <button
              type="button"
              onClick={() => navigate("/")}
              className="px-4 py-2 rounded-xl bg-indigo-600 text-white text-xs font-semibold"
            >
              Start Shopping
            </button>
          </div>
        ) : (
          <div className="space-y-4">
            {orders.map((order) => (
              <div key={order.id} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
                  <div>
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-mono font-bold text-sm text-slate-900">{order.order_number}</span>
                      <span
                        className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase ${statusBadge(
                          order.order_status
                        )}`}
                      >
                        {order.order_status.replace(/_/g, " ")}
                      </span>
                      <span
                        className={`px-2.5 py-0.5 rounded-full text-[11px] font-semibold uppercase ${statusBadge(
                          order.payment_status
                        )}`}
                      >
                        Payment: {order.payment_status} ({order.payment_method.toUpperCase()})
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-500 mt-1">
                      Placed on {new Date(order.created_at).toLocaleString()}
                      {order.applied_promo_code && ` · Promo: ${order.applied_promo_code}`}
                    </p>
                  </div>

                  <div className="text-right">
                    <p className="text-base font-bold text-slate-900">
                      ₹{order.total_amount.toLocaleString("en-IN")}
                    </p>
                    {order.discount_amount > 0 && (
                      <p className="text-[11px] text-emerald-600">
                        Saved ₹{order.discount_amount.toLocaleString("en-IN")}
                      </p>
                    )}
                  </div>
                </div>

                {/* Items */}
                <div className="space-y-1.5">
                  {order.items.map((item) => (
                    <div key={item.id} className="flex justify-between text-xs text-slate-700">
                      <button
                        type="button"
                        onClick={() => navigate(`/products/${item.product_id}`)}
                        className="hover:text-indigo-600 text-left font-medium"
                      >
                        {item.product_title_snapshot} × {item.quantity}
                      </button>
                      <span className="font-semibold">₹{item.line_total.toLocaleString("en-IN")}</span>
                    </div>
                  ))}
                </div>

                {/* Actions */}
                <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100">
                  <div className="text-[11px] text-slate-500 flex items-center gap-1">
                    <MapPin className="w-3.5 h-3.5" />
                    <span>
                      {order.shipping_address_json?.recipient_name}, {order.shipping_address_json?.city}
                    </span>
                  </div>

                  <div className="flex flex-wrap gap-2">
                    {order.payment_status === "failed" && (
                      <button
                        type="button"
                        disabled={retryingOrderId === order.id}
                        onClick={() => handleRetryPayment(order)}
                        className="px-3 py-1.5 rounded-xl bg-rose-600 text-white text-xs font-semibold hover:bg-rose-700 inline-flex items-center gap-1"
                      >
                        <RefreshCw className="w-3.5 h-3.5" />
                        {retryingOrderId === order.id ? "Retrying..." : t.retryPayment}
                      </button>
                    )}

                    <button
                      type="button"
                      onClick={() => openTracking(order)}
                      className="px-3 py-1.5 rounded-xl bg-indigo-50 text-indigo-700 hover:bg-indigo-100 text-xs font-semibold inline-flex items-center gap-1"
                    >
                      <Truck className="w-3.5 h-3.5" />
                      {t.trackOrder}
                    </button>

                    {order.order_status === "delivered" && (
                      <button
                        type="button"
                        onClick={() => {
                          setReturnModalOrder(order);
                          setReturnItemId("");
                          setReturnError("");
                        }}
                        className="px-3 py-1.5 rounded-xl border border-slate-300 text-slate-700 hover:bg-slate-50 text-xs font-semibold inline-flex items-center gap-1"
                      >
                        <RotateCcw className="w-3.5 h-3.5" />
                        {t.requestReturn}
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )
      ) : returns.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center text-sm text-slate-500">
          No return or refund requests found. Delivered orders within their return window can be returned from the Orders
          tab.
        </div>
      ) : (
        <div className="space-y-3">
          {returns.map((ret) => (
            <div key={ret.id} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="font-mono font-bold text-sm text-slate-900">Return #{ret.id}</span>
                  <span className="text-xs text-slate-500">(Order ID #{ret.order_id})</span>
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase ${statusBadge(ret.status)}`}
                  >
                    {ret.status.replace(/_/g, " ")}
                  </span>
                </div>
                <div className="text-right text-xs">
                  <span className="font-bold text-slate-900">
                    Refund: ₹{ret.refund_amount.toLocaleString("en-IN")}
                  </span>
                  <span className="ml-2 text-slate-500">({ret.refund_status.replace(/_/g, " ")})</span>
                </div>
              </div>
              <p className="text-xs text-slate-700">
                <strong>Reason:</strong> {ret.reason}
              </p>
              {ret.comments && <p className="text-xs text-slate-500">{ret.comments}</p>}
              <p className="text-[11px] text-slate-400">
                Requested: {new Date(ret.requested_at).toLocaleString()}
                {ret.resolved_at && ` · Resolved: ${new Date(ret.resolved_at).toLocaleString()}`}
              </p>
            </div>
          ))}
        </div>
      )}

      {/* Live Tracking Modal */}
      {trackingOrder && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full shadow-2xl border border-slate-200 overflow-hidden">
            <div className="px-5 py-4 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Truck className="w-5 h-5 text-indigo-600" />
                <h3 className="font-bold text-slate-900">Live Tracking · {trackingOrder.order_number}</h3>
              </div>
              <button
                type="button"
                onClick={() => setTrackingOrder(null)}
                className="p-1 text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-5 space-y-4 max-h-[75vh] overflow-y-auto">
              {loadingTrack ? (
                <p className="text-xs text-slate-500 text-center py-6">Fetching live courier tracking...</p>
              ) : trackingError ? (
                <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-800 flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{trackingError}</span>
                </div>
              ) : shipment ? (
                <>
                  <div className="grid grid-cols-2 gap-3 text-xs bg-slate-50 p-3.5 rounded-xl border border-slate-200">
                    <div>
                      <p className="text-slate-500">Delivery Partner</p>
                      <p className="font-bold text-slate-900">{shipment.partner_name}</p>
                    </div>
                    <div>
                      <p className="text-slate-500">Tracking Number</p>
                      <p className="font-mono font-bold text-indigo-700">{shipment.tracking_number}</p>
                    </div>
                    <div>
                      <p className="text-slate-500">Current Hub</p>
                      <p className="font-semibold text-slate-800">{shipment.current_hub}</p>
                    </div>
                    <div>
                      <p className="text-slate-500">Status</p>
                      <p className="font-bold text-emerald-700 uppercase">
                        {shipment.current_status.replace(/_/g, " ")}
                      </p>
                    </div>
                  </div>

                  {/* Visual Progress Stepper */}
                  <div className="flex items-center justify-between gap-1 pt-1">
                    {TRACKING_STEPS.map((step) => {
                      const activeIdx = TRACKING_STEPS.indexOf(shipment.current_status);
                      const stepIdx = TRACKING_STEPS.indexOf(step);
                      const done = activeIdx >= stepIdx || shipment.current_status === "return_pickup";
                      return (
                        <div key={step} className="flex-1 text-center">
                          <div
                            className={`h-2 rounded-full mb-1 ${done ? "bg-indigo-600" : "bg-slate-200"}`}
                          />
                          <span className="text-[9px] font-semibold text-slate-600 block capitalize">
                            {step.replace(/_/g, " ")}
                          </span>
                        </div>
                      );
                    })}
                  </div>

                  {/* Timeline Events */}
                  <div className="space-y-3 pt-2">
                    <h4 className="text-xs font-bold uppercase text-slate-500">Shipment Timeline</h4>
                    {[...(shipment.events || [])].reverse().map((ev) => (
                      <div key={ev.id} className="flex gap-3 text-xs">
                        <CheckCircle2 className="w-4 h-4 text-indigo-600 shrink-0 mt-0.5" />
                        <div className="flex-1 pb-2 border-b border-slate-100">
                          <div className="flex justify-between font-semibold text-slate-900">
                            <span className="capitalize">{ev.status.replace(/_/g, " ")}</span>
                            <span className="text-[11px] text-slate-400">
                              {new Date(ev.event_time).toLocaleString()}
                            </span>
                          </div>
                          <p className="text-slate-600">{ev.description}</p>
                          <p className="text-[11px] text-slate-400">{ev.location}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </>
              ) : null}
            </div>
          </div>
        </div>
      )}

      {/* Return Request Modal */}
      {returnModalOrder && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full shadow-2xl border border-slate-200 overflow-hidden">
            <div className="px-5 py-4 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <RotateCcw className="w-5 h-5 text-indigo-600" />
                <h3 className="font-bold text-slate-900">Return Request · {returnModalOrder.order_number}</h3>
              </div>
              <button
                type="button"
                onClick={() => setReturnModalOrder(null)}
                className="p-1 text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSubmitReturn} className="p-5 space-y-4 text-xs">
              {returnError && (
                <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 flex items-start gap-2">
                  <Clock className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>{returnError}</span>
                </div>
              )}

              <div>
                <label className="block font-semibold text-slate-700 mb-1">Item to Return</label>
                <select
                  value={returnItemId}
                  onChange={(e) => setReturnItemId(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-xl bg-white"
                >
                  <option value="">All eligible items in this order</option>
                  {returnModalOrder.items.map((it) => (
                    <option key={it.id} value={it.id}>
                      {it.product_title_snapshot} (₹{it.line_total.toLocaleString("en-IN")})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block font-semibold text-slate-700 mb-1">Reason for Return</label>
                <select
                  value={returnReason}
                  onChange={(e) => setReturnReason(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-xl bg-white"
                >
                  <option value="Item did not meet expectations">Item did not meet expectations</option>
                  <option value="Damaged or defective product received">Damaged or defective product received</option>
                  <option value="Wrong item or size delivered">Wrong item or size delivered</option>
                  <option value="Found a better alternative on ShopAI">Found a better alternative on ShopAI</option>
                </select>
              </div>

              <div>
                <label className="block font-semibold text-slate-700 mb-1">Additional Comments (Optional)</label>
                <textarea
                  rows={2}
                  value={returnComments}
                  onChange={(e) => setReturnComments(e.target.value)}
                  placeholder="Describe the issue..."
                  className="w-full px-3 py-2 border border-slate-300 rounded-xl"
                />
              </div>

              <button
                type="submit"
                disabled={submittingReturn}
                className="w-full py-2.5 rounded-xl bg-indigo-600 text-white font-semibold hover:bg-indigo-700 disabled:opacity-50"
              >
                {submittingReturn ? "Submitting..." : "Submit Return Request"}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
