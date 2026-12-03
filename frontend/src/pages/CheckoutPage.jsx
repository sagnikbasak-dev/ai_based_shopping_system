import React, { useEffect, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  CreditCard,
  MapPin,
  Package,
  RefreshCw,
  ShieldCheck,
  Tag,
  Truck,
} from "lucide-react";
import { api } from "../api/client";
import { useApp } from "../context/AppContext";

const PAYMENT_METHODS = [
  { id: "upi", label: "UPI (GPay / PhonePe / BHIM)" },
  { id: "card", label: "Credit / Debit Card" },
  { id: "net_banking", label: "Net Banking" },
  { id: "wallet", label: "ShopPay Wallet" },
  { id: "cod", label: "Cash on Delivery (COD)" },
];

export function CheckoutPage() {
  const { user, cart, setCart, refreshCartAndWishlist, navigate, setAuthModalOpen, showToast, t } = useApp();

  const [addresses, setAddresses] = useState([]);
  const [offers, setOffers] = useState([]);
  const [addressMode, setAddressMode] = useState("saved"); // saved | inline
  const [selectedAddressId, setSelectedAddressId] = useState(null);
  const [inlineAddr, setInlineAddr] = useState({
    recipient_name: "",
    phone: "",
    line1: "",
    line2: "",
    city: "",
    state: "",
    postal_code: "",
    country: "India",
  });

  const [promoCode, setPromoCode] = useState("");
  const [paymentMethod, setPaymentMethod] = useState("upi");
  const [upiId, setUpiId] = useState("sagnik@okaxis");
  const [cardNumber, setCardNumber] = useState("4532 1100 8899 4242");
  const [cardNetwork, setCardNetwork] = useState("VISA");
  const [bankName, setBankName] = useState("HDFC NetBanking");
  const [walletProvider, setWalletProvider] = useState("ShopPay Wallet");
  const [simulateFail, setSimulateFail] = useState(false);

  const [submitting, setSubmitting] = useState(false);
  const [failedPayment, setFailedPayment] = useState(null); // { message, order_id, order_number, gateway_ref }
  const [receipt, setReceipt] = useState(null); // CheckoutResponse

  useEffect(() => {
    if (user?.role === "customer") {
      Promise.all([api.getAddresses(), api.getOffers(), api.getCart()])
        .then(([addrs, offs, c]) => {
          setAddresses(addrs);
          if (addrs.length > 0) {
            setSelectedAddressId(addrs[0].id);
            setAddressMode("saved");
          } else {
            setAddressMode("inline");
          }
          setOffers(offs);
          setCart(c);
          if (user.profile?.preferred_payment_method) {
            setPaymentMethod(user.profile.preferred_payment_method);
          }
        })
        .catch(() => {});
    }
  }, [user, setCart]);

  if (!user || user.role !== "customer") {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center space-y-4">
        <CreditCard className="w-12 h-12 text-indigo-600 mx-auto" />
        <h1 className="text-xl font-bold text-slate-900">Checkout</h1>
        <p className="text-sm text-slate-600">Sign in as a customer to complete checkout.</p>
        {!user ? (
          <button
            type="button"
            onClick={() => setAuthModalOpen(true)}
            className="px-5 py-2.5 rounded-xl bg-indigo-600 text-white text-xs font-semibold"
          >
            {t.signIn}
          </button>
        ) : (
          <button
            type="button"
            onClick={() => navigate("/")}
            className="px-5 py-2.5 rounded-xl bg-indigo-600 text-white text-xs font-semibold"
          >
            {t.backToHome}
          </button>
        )}
      </div>
    );
  }

  const buildPaymentDetails = () => {
    if (paymentMethod === "upi") return { upi_id: upiId };
    if (paymentMethod === "card") return { card_number: cardNumber, network: cardNetwork };
    if (paymentMethod === "net_banking") return { bank_name: bankName };
    if (paymentMethod === "wallet") return { wallet_provider: walletProvider };
    return {};
  };

  const handleCheckout = async (e) => {
    e.preventDefault();
    if (addressMode === "inline") {
      if (!inlineAddr.recipient_name.trim() || !inlineAddr.line1.trim() || !inlineAddr.city.trim()) {
        showToast("Please complete all required shipping address fields", "error");
        return;
      }
    } else if (!selectedAddressId) {
      showToast("Please select or enter a shipping address", "error");
      return;
    }

    setSubmitting(true);
    setFailedPayment(null);
    try {
      const payload = {
        address_id: addressMode === "saved" ? selectedAddressId : null,
        shipping_address: addressMode === "inline" ? inlineAddr : null,
        promo_code: promoCode.trim() ? promoCode.trim().toUpperCase() : null,
        payment_method: paymentMethod,
        payment_details: buildPaymentDetails(),
        simulate_fail: simulateFail,
      };
      const res = await api.checkout(payload);
      setReceipt(res);
      await refreshCartAndWishlist(user);
      showToast(`Order ${res.order.order_number} confirmed!`, "success");
    } catch (err) {
      if (err.status === 402 && err.payload?.detail) {
        setFailedPayment(err.payload.detail);
        showToast(err.message || "Payment failed. You can retry below.", "error");
      } else {
        showToast(err.message, "error");
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleRetryPayment = async () => {
    if (!failedPayment?.order_id) return;
    setSubmitting(true);
    try {
      const txn = await api.simulatePayment({
        order_id: failedPayment.order_id,
        payment_method: paymentMethod,
        payment_details: buildPaymentDetails(),
        simulate_fail: simulateFail,
      });
      const [orderDetail, tracking] = await Promise.all([
        api.getOrder(failedPayment.order_id),
        api.getTracking(failedPayment.order_id).catch(() => null),
      ]);
      setFailedPayment(null);
      setReceipt({
        message: "Payment retry succeeded!",
        order: orderDetail,
        payment: txn,
        shipment: tracking,
      });
      await refreshCartAndWishlist(user);
      showToast("Payment completed and order confirmed!", "success");
    } catch (err) {
      if (err.status === 402 && err.payload?.detail) {
        setFailedPayment({ ...failedPayment, ...err.payload.detail });
      }
      showToast(err.message, "error");
    } finally {
      setSubmitting(false);
    }
  };

  // Order Confirmation & Receipt Screen
  if (receipt) {
    const { order, payment, shipment } = receipt;
    return (
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="bg-white rounded-2xl border border-emerald-200 p-6 shadow-sm space-y-4">
          <div className="flex items-start gap-3">
            <div className="p-2.5 rounded-xl bg-emerald-100 text-emerald-700">
              <CheckCircle2 className="w-7 h-7" />
            </div>
            <div>
              <span className="text-xs font-bold uppercase tracking-wider text-emerald-700">
                Order Confirmation &amp; Receipt
              </span>
              <h1 className="text-2xl font-bold text-slate-900">Thank you! Order {order.order_number}</h1>
              <p className="text-xs text-slate-600 mt-0.5">{receipt.message}</p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2 text-xs">
            <div className="p-3 rounded-xl bg-slate-50 border border-slate-200">
              <p className="text-slate-500">Payment Gateway Ref</p>
              <p className="font-mono font-bold text-slate-900 mt-0.5">{payment.gateway_ref}</p>
              <p className="text-emerald-700 font-semibold mt-0.5">
                {payment.masked_instrument} · {payment.status.toUpperCase()}
              </p>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 border border-slate-200">
              <p className="text-slate-500">Shipment &amp; Tracking</p>
              <p className="font-mono font-bold text-slate-900 mt-0.5">
                {shipment ? shipment.tracking_number : "Pending dispatch"}
              </p>
              <p className="text-indigo-700 font-semibold mt-0.5">
                {shipment ? `${shipment.partner_name} (${shipment.current_status.replace(/_/g, " ")})` : "Confirmed"}
              </p>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 border border-slate-200">
              <p className="text-slate-500">Total Amount</p>
              <p className="text-lg font-bold text-slate-900 mt-0.5">
                ₹{order.total_amount.toLocaleString("en-IN")}
              </p>
              <p className="text-slate-600">Status: {order.payment_status.toUpperCase()}</p>
            </div>
          </div>

          {/* Receipt Line Items */}
          <div className="border-t border-slate-200 pt-4 space-y-2">
            <h2 className="text-xs font-bold uppercase text-slate-500">Items Purchased</h2>
            {order.items.map((it) => (
              <div key={it.id} className="flex justify-between text-xs text-slate-700">
                <span>
                  {it.product_title_snapshot} × {it.quantity}
                </span>
                <span className="font-semibold">₹{it.line_total.toLocaleString("en-IN")}</span>
              </div>
            ))}
            <div className="pt-2 border-t border-slate-100 text-xs text-slate-600 space-y-1">
              <div className="flex justify-between">
                <span>Subtotal</span>
                <span>₹{order.subtotal.toLocaleString("en-IN")}</span>
              </div>
              {order.discount_amount > 0 && (
                <div className="flex justify-between text-emerald-700">
                  <span>Promo Discount ({order.applied_promo_code})</span>
                  <span>-₹{order.discount_amount.toLocaleString("en-IN")}</span>
                </div>
              )}
              <div className="flex justify-between">
                <span>Tax (GST)</span>
                <span>₹{order.tax_amount.toLocaleString("en-IN")}</span>
              </div>
              <div className="flex justify-between">
                <span>Shipping</span>
                <span>{order.shipping_fee === 0 ? "FREE" : `₹${order.shipping_fee}`}</span>
              </div>
              <div className="flex justify-between font-bold text-slate-900 text-sm pt-1">
                <span>Grand Total</span>
                <span>₹{order.total_amount.toLocaleString("en-IN")}</span>
              </div>
            </div>
          </div>

          <div className="flex flex-wrap gap-3 pt-2">
            <button
              type="button"
              onClick={() => navigate(`/orders?track=${order.id}`)}
              className="px-4 py-2.5 rounded-xl bg-indigo-600 text-white text-xs font-semibold hover:bg-indigo-700 inline-flex items-center gap-1.5"
            >
              <Truck className="w-4 h-4" />
              {t.trackOrder}
            </button>
            <button
              type="button"
              onClick={() => navigate("/orders")}
              className="px-4 py-2.5 rounded-xl border border-slate-300 text-slate-700 text-xs font-semibold hover:bg-slate-50 inline-flex items-center gap-1.5"
            >
              <Package className="w-4 h-4" />
              View All Orders
            </button>
            <button
              type="button"
              onClick={() => navigate("/")}
              className="px-4 py-2.5 rounded-xl text-indigo-600 text-xs font-semibold hover:underline"
            >
              Continue Shopping
            </button>
          </div>
        </div>
      </div>
    );
  }

  const items = cart?.items || [];
  if (items.length === 0 && !failedPayment) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center space-y-4">
        <Package className="w-12 h-12 text-slate-400 mx-auto" />
        <h1 className="text-xl font-bold text-slate-900">Nothing to checkout</h1>
        <p className="text-sm text-slate-500">Add products to your cart before proceeding to checkout.</p>
        <button
          type="button"
          onClick={() => navigate("/")}
          className="px-5 py-2.5 rounded-xl bg-indigo-600 text-white text-xs font-semibold"
        >
          Browse Products
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-slate-900">Checkout &amp; Simulated Payment</h1>

      {/* Failed Payment Fallback & Retry Banner */}
      {failedPayment && (
        <div className="p-5 rounded-2xl bg-rose-50 border border-rose-300 space-y-3">
          <div className="flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
            <div className="text-xs text-rose-900 space-y-1">
              <p className="font-bold text-sm">Payment Declined — Order {failedPayment.order_number}</p>
              <p>{failedPayment.message}</p>
              <p className="font-mono text-[11px] text-rose-700">Gateway Ref: {failedPayment.gateway_ref}</p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              disabled={submitting}
              onClick={handleRetryPayment}
              className="px-4 py-2 rounded-xl bg-rose-600 text-white text-xs font-semibold hover:bg-rose-700 inline-flex items-center gap-1.5"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              {submitting ? "Retrying..." : `${t.retryPayment} with Selected Method`}
            </button>
            <span className="text-[11px] text-rose-700">
              Tip: Uncheck &ldquo;Simulate Payment Failure&rdquo; or switch payment method below before retrying.
            </span>
          </div>
        </div>
      )}

      <form onSubmit={handleCheckout} className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          {/* Shipping Address */}
          <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-4 shadow-sm">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <MapPin className="w-4 h-4 text-indigo-600" />
                1. Shipping Address
              </h2>
              {addresses.length > 0 && (
                <div className="flex gap-2 text-xs">
                  <button
                    type="button"
                    onClick={() => setAddressMode("saved")}
                    className={`px-3 py-1 rounded-lg font-semibold ${
                      addressMode === "saved" ? "bg-indigo-600 text-white" : "bg-slate-100 text-slate-700"
                    }`}
                  >
                    Saved ({addresses.length})
                  </button>
                  <button
                    type="button"
                    onClick={() => setAddressMode("inline")}
                    className={`px-3 py-1 rounded-lg font-semibold ${
                      addressMode === "inline" ? "bg-indigo-600 text-white" : "bg-slate-100 text-slate-700"
                    }`}
                  >
                    New Address
                  </button>
                </div>
              )}
            </div>

            {addressMode === "saved" && addresses.length > 0 ? (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {addresses.map((addr) => (
                  <label
                    key={addr.id}
                    className={`p-3.5 rounded-xl border cursor-pointer transition text-xs space-y-1 ${
                      selectedAddressId === addr.id
                        ? "border-indigo-600 bg-indigo-50/50 ring-1 ring-indigo-600"
                        : "border-slate-200 hover:bg-slate-50"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-slate-900">
                        {addr.label} · {addr.recipient_name}
                      </span>
                      <input
                        type="radio"
                        name="savedAddr"
                        checked={selectedAddressId === addr.id}
                        onChange={() => setSelectedAddressId(addr.id)}
                      />
                    </div>
                    <p className="text-slate-600">
                      {addr.line1}
                      {addr.line2 ? `, ${addr.line2}` : ""}
                    </p>
                    <p className="text-slate-600">
                      {addr.city}, {addr.state} - {addr.postal_code}
                    </p>
                    <p className="text-slate-500">Phone: {addr.phone}</p>
                  </label>
                ))}
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                <input
                  type="text"
                  required
                  placeholder="Recipient Full Name"
                  value={inlineAddr.recipient_name}
                  onChange={(e) => setInlineAddr({ ...inlineAddr, recipient_name: e.target.value })}
                  className="px-3 py-2 border border-slate-300 rounded-xl"
                />
                <input
                  type="text"
                  required
                  placeholder="Phone Number"
                  value={inlineAddr.phone}
                  onChange={(e) => setInlineAddr({ ...inlineAddr, phone: e.target.value })}
                  className="px-3 py-2 border border-slate-300 rounded-xl"
                />
                <input
                  type="text"
                  required
                  placeholder="Address Line 1"
                  value={inlineAddr.line1}
                  onChange={(e) => setInlineAddr({ ...inlineAddr, line1: e.target.value })}
                  className="sm:col-span-2 px-3 py-2 border border-slate-300 rounded-xl"
                />
                <input
                  type="text"
                  placeholder="Address Line 2 (Optional)"
                  value={inlineAddr.line2}
                  onChange={(e) => setInlineAddr({ ...inlineAddr, line2: e.target.value })}
                  className="sm:col-span-2 px-3 py-2 border border-slate-300 rounded-xl"
                />
                <input
                  type="text"
                  required
                  placeholder="City"
                  value={inlineAddr.city}
                  onChange={(e) => setInlineAddr({ ...inlineAddr, city: e.target.value })}
                  className="px-3 py-2 border border-slate-300 rounded-xl"
                />
                <input
                  type="text"
                  required
                  placeholder="State"
                  value={inlineAddr.state}
                  onChange={(e) => setInlineAddr({ ...inlineAddr, state: e.target.value })}
                  className="px-3 py-2 border border-slate-300 rounded-xl"
                />
                <input
                  type="text"
                  required
                  placeholder="Postal Code (PIN)"
                  value={inlineAddr.postal_code}
                  onChange={(e) => setInlineAddr({ ...inlineAddr, postal_code: e.target.value })}
                  className="px-3 py-2 border border-slate-300 rounded-xl"
                />
                <input
                  type="text"
                  value={inlineAddr.country}
                  onChange={(e) => setInlineAddr({ ...inlineAddr, country: e.target.value })}
                  className="px-3 py-2 border border-slate-300 rounded-xl"
                />
              </div>
            )}
          </div>

          {/* Promo Code */}
          <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3 shadow-sm">
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Tag className="w-4 h-4 text-emerald-600" />
              2. Promo Code &amp; Offers
            </h2>
            <div className="flex gap-2">
              <input
                type="text"
                value={promoCode}
                onChange={(e) => setPromoCode(e.target.value)}
                placeholder="Enter promo code (e.g. WELCOME10 or TECH1000)"
                className="flex-1 px-3 py-2 text-xs border border-slate-300 rounded-xl font-mono uppercase"
              />
              {promoCode && (
                <button
                  type="button"
                  onClick={() => setPromoCode("")}
                  className="px-3 py-2 text-xs rounded-xl border border-slate-200 text-slate-600"
                >
                  Clear
                </button>
              )}
            </div>
            {offers.length > 0 && (
              <div className="flex flex-wrap gap-2">
                {offers
                  .filter((o) => o.promo_code)
                  .map((o) => (
                    <button
                      key={o.id}
                      type="button"
                      onClick={() => setPromoCode(o.promo_code)}
                      className={`text-[11px] px-2.5 py-1 rounded-full border transition ${
                        promoCode.toUpperCase() === o.promo_code
                          ? "bg-emerald-600 text-white border-emerald-600"
                          : "bg-emerald-50 text-emerald-800 border-emerald-200 hover:bg-emerald-100"
                      }`}
                    >
                      <strong className="font-mono">{o.promo_code}</strong> · {o.title}
                    </button>
                  ))}
              </div>
            )}
          </div>

          {/* Payment Gateway Simulation */}
          <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-4 shadow-sm">
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-indigo-600" />
              3. Payment Method (Simulated D5 Gateway)
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              {PAYMENT_METHODS.map((pm) => (
                <label
                  key={pm.id}
                  className={`flex items-center gap-2.5 p-3 rounded-xl border text-xs font-semibold cursor-pointer ${
                    paymentMethod === pm.id
                      ? "border-indigo-600 bg-indigo-50 text-indigo-800"
                      : "border-slate-200 text-slate-700 hover:bg-slate-50"
                  }`}
                >
                  <input
                    type="radio"
                    name="paymentMethod"
                    checked={paymentMethod === pm.id}
                    onChange={() => setPaymentMethod(pm.id)}
                  />
                  {pm.label}
                </label>
              ))}
            </div>

            {/* Method-specific details */}
            <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 text-xs space-y-2.5">
              {paymentMethod === "upi" && (
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">UPI ID (VPA)</label>
                  <input
                    type="text"
                    value={upiId}
                    onChange={(e) => setUpiId(e.target.value)}
                    placeholder="yourname@okaxis (use fail@upi to simulate decline)"
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl bg-white"
                  />
                </div>
              )}

              {paymentMethod === "card" && (
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                  <div className="sm:col-span-2">
                    <label className="block font-semibold text-slate-700 mb-1">Card Number</label>
                    <input
                      type="text"
                      value={cardNumber}
                      onChange={(e) => setCardNumber(e.target.value)}
                      placeholder="4532 1100 8899 4242 (ending 0000 declines)"
                      className="w-full px-3 py-2 border border-slate-300 rounded-xl bg-white font-mono"
                    />
                  </div>
                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">Network</label>
                    <select
                      value={cardNetwork}
                      onChange={(e) => setCardNetwork(e.target.value)}
                      className="w-full px-3 py-2 border border-slate-300 rounded-xl bg-white"
                    >
                      <option value="VISA">VISA</option>
                      <option value="MASTERCARD">Mastercard</option>
                      <option value="RUPAY">RuPay</option>
                    </select>
                  </div>
                </div>
              )}

              {paymentMethod === "net_banking" && (
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Select Bank</label>
                  <select
                    value={bankName}
                    onChange={(e) => setBankName(e.target.value)}
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl bg-white"
                  >
                    <option value="HDFC NetBanking">HDFC NetBanking</option>
                    <option value="SBI Online">State Bank of India (SBI)</option>
                    <option value="ICICI NetBanking">ICICI Bank</option>
                    <option value="Axis Bank">Axis Bank</option>
                    <option value="failbank">failbank (Simulate Timeout)</option>
                  </select>
                </div>
              )}

              {paymentMethod === "wallet" && (
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Wallet Provider</label>
                  <input
                    type="text"
                    value={walletProvider}
                    onChange={(e) => setWalletProvider(e.target.value)}
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl bg-white"
                  />
                </div>
              )}

              {paymentMethod === "cod" && (
                <p className="text-slate-600">
                  Pay in cash or via UPI at your doorstep upon delivery. Order starts with status{" "}
                  <strong>pending</strong> payment.
                </p>
              )}

              <label className="flex items-center gap-2 pt-1 text-slate-600 cursor-pointer">
                <input
                  type="checkbox"
                  checked={simulateFail}
                  onChange={(e) => setSimulateFail(e.target.checked)}
                />
                <span>Simulate payment failure (test 402 fallback &amp; retry flow)</span>
              </label>
            </div>
          </div>
        </div>

        {/* Summary & Place Order */}
        {(() => {
          const subtotal = cart?.subtotal || 0;
          const tax = cart?.estimated_tax || 0;
          const shipping = cart?.shipping_fee || 0;
          const matchedOffer = offers.find(
            (o) => o.promo_code && o.promo_code.toUpperCase() === promoCode.trim().toUpperCase()
          );
          let estDiscount = 0;
          if (matchedOffer && subtotal >= (matchedOffer.min_order_amount || 0)) {
            estDiscount =
              matchedOffer.discount_type === "percent"
                ? Math.round(subtotal * (matchedOffer.discount_value / 100) * 100) / 100
                : Math.min(matchedOffer.discount_value, subtotal);
          }
          const estTotal = Math.max(0, Math.round((subtotal - estDiscount + tax + shipping) * 100) / 100);
          return (
            <div className="bg-white rounded-2xl border border-slate-200 p-5 h-fit shadow-sm space-y-4">
              <h2 className="text-base font-bold text-slate-900">Order Review</h2>
              <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                {items.map((it) => (
                  <div key={it.id} className="flex justify-between text-xs text-slate-700 gap-2">
                    <span className="truncate">
                      {it.title} × {it.quantity}
                    </span>
                    <span className="font-semibold shrink-0">₹{it.line_subtotal.toLocaleString("en-IN")}</span>
                  </div>
                ))}
              </div>

              <div className="border-t border-slate-200 pt-3 space-y-1.5 text-xs text-slate-600">
                <div className="flex justify-between">
                  <span>Subtotal</span>
                  <span>₹{subtotal.toLocaleString("en-IN")}</span>
                </div>
                {estDiscount > 0 && (
                  <div className="flex justify-between text-emerald-700 font-semibold">
                    <span>Estimated Promo ({matchedOffer.promo_code})</span>
                    <span>-₹{estDiscount.toLocaleString("en-IN")}</span>
                  </div>
                )}
                <div className="flex justify-between">
                  <span>Estimated GST</span>
                  <span>₹{tax.toLocaleString("en-IN")}</span>
                </div>
                <div className="flex justify-between">
                  <span>Shipping</span>
                  <span>{shipping === 0 ? "FREE" : `₹${shipping}`}</span>
                </div>
                <div className="flex justify-between font-bold text-sm text-slate-900 pt-2 border-t border-slate-100">
                  <span>Estimated Total</span>
                  <span>₹{estTotal.toLocaleString("en-IN")}</span>
                </div>
              </div>

              <button
                type="submit"
                disabled={submitting || cart?.has_stock_issues || items.length === 0}
                className="w-full py-3 rounded-xl bg-indigo-600 text-white text-xs font-bold hover:bg-indigo-700 transition disabled:bg-slate-200 disabled:text-slate-400"
              >
                {submitting ? "Processing Payment..." : t.placeOrder}
              </button>
            </div>
          );
        })()}
      </form>
    </div>
  );
}
