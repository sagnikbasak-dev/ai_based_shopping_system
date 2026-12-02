import React, { useEffect, useState } from "react";
import { AlertTriangle, ArrowRight, Minus, Plus, ShoppingBag, ShoppingCart, Trash2 } from "lucide-react";
import { api } from "../api/client";
import { useApp } from "../context/AppContext";

export function CartPage() {
  const { user, cart, setCart, navigate, setAuthModalOpen, showToast, t } = useApp();
  const [loading, setLoading] = useState(false);
  const [updatingId, setUpdatingId] = useState(null);

  useEffect(() => {
    if (user?.role === "customer") {
      setLoading(true);
      api
        .getCart()
        .then(setCart)
        .catch((err) => showToast(err.message, "error"))
        .finally(() => setLoading(false));
    }
  }, [user, setCart, showToast]);

  if (!user) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center space-y-4">
        <ShoppingCart className="w-12 h-12 text-indigo-600 mx-auto" />
        <h1 className="text-xl font-bold text-slate-900">Your Shopping Cart</h1>
        <p className="text-sm text-slate-600">Sign in as a customer to view and manage your cart.</p>
        <button
          type="button"
          onClick={() => setAuthModalOpen(true)}
          className="px-5 py-2.5 rounded-xl bg-indigo-600 text-white text-xs font-semibold hover:bg-indigo-700"
        >
          {t.signIn}
        </button>
      </div>
    );
  }

  if (user.role !== "customer") {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center space-y-3">
        <p className="text-sm text-slate-600">Shopping cart is only available for customer accounts.</p>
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

  const handleQtyChange = async (item, nextQty) => {
    if (!Number.isInteger(nextQty) || nextQty < 1) {
      showToast("Quantity must be at least 1. Use Remove to delete the item.", "error");
      return;
    }
    if (item.stock_quantity <= 0) {
      showToast("This item is currently out of stock.", "error");
      return;
    }
    if (nextQty > item.stock_quantity) {
      showToast(`Only ${item.stock_quantity} unit(s) available for ${item.title}.`, "error");
      return;
    }
    setUpdatingId(item.id);
    try {
      const updated = await api.updateCartItem(item.id, nextQty);
      setCart(updated);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setUpdatingId(null);
    }
  };

  const handleRemove = async (itemId) => {
    setUpdatingId(itemId);
    try {
      const updated = await api.removeCartItem(itemId);
      setCart(updated);
      showToast("Item removed from cart", "info");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setUpdatingId(null);
    }
  };

  if (loading && !cart) {
    return <div className="p-8 text-center text-sm text-slate-500">Loading your cart...</div>;
  }

  const items = cart?.items || [];

  if (items.length === 0) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center space-y-4">
        <ShoppingBag className="w-12 h-12 text-slate-400 mx-auto" />
        <h1 className="text-xl font-bold text-slate-900">{t.emptyCart}</h1>
        <p className="text-sm text-slate-500">Discover AI-curated products and great offers on the storefront.</p>
        <button
          type="button"
          onClick={() => navigate("/")}
          className="px-5 py-2.5 rounded-xl bg-indigo-600 text-white text-xs font-semibold hover:bg-indigo-700"
        >
          Browse Storefront
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-900">
          {t.cart} ({cart.item_count} {cart.item_count === 1 ? "item" : "items"})
        </h1>
        <button
          type="button"
          onClick={() => navigate("/")}
          className="text-xs font-semibold text-indigo-600 hover:underline"
        >
          Continue Shopping
        </button>
      </div>

      {cart.has_stock_issues && (
        <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200 text-xs text-amber-900 flex items-center gap-2.5">
          <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0" />
          <span>
            Some items in your cart have stock or availability issues. Please adjust quantities or remove unavailable
            items before checking out.
          </span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Items List */}
        <div className="lg:col-span-2 space-y-4">
          {items.map((item) => (
            <div
              key={item.id}
              className={`bg-white rounded-2xl border p-4 flex flex-col sm:flex-row gap-4 shadow-sm ${
                item.is_available ? "border-slate-200" : "border-rose-300 bg-rose-50/30"
              }`}
            >
              <button
                type="button"
                onClick={() => navigate(`/products/${item.product_id}`)}
                className="w-full sm:w-28 h-28 rounded-xl overflow-hidden bg-slate-100 shrink-0"
              >
                <img src={item.image_url} alt={item.title} className="w-full h-full object-cover" />
              </button>

              <div className="flex-1 flex flex-col justify-between gap-2">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="text-[11px] font-semibold text-indigo-600">
                      {item.brand} · SKU: {item.sku}
                    </p>
                    <button
                      type="button"
                      onClick={() => navigate(`/products/${item.product_id}`)}
                      className="text-sm font-bold text-slate-900 hover:text-indigo-600 text-left"
                    >
                      {item.title}
                    </button>
                    <p className="text-xs text-slate-500 mt-0.5">
                      ₹{item.unit_price.toLocaleString("en-IN")} + {item.tax_rate_percent}% GST
                    </p>
                  </div>
                  <p className="text-sm font-bold text-slate-900 shrink-0">
                    ₹{item.line_subtotal.toLocaleString("en-IN")}
                  </p>
                </div>

                {item.stock_warning && (
                  <p className="text-xs font-semibold text-rose-600 flex items-center gap-1">
                    <AlertTriangle className="w-3.5 h-3.5" />
                    {item.stock_warning}
                  </p>
                )}

                <div className="flex items-center justify-between pt-2 border-t border-slate-100">
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      disabled={updatingId === item.id || item.quantity <= 1}
                      onClick={() => handleQtyChange(item, item.quantity - 1)}
                      className="p-1.5 rounded-lg border border-slate-200 hover:bg-slate-100 disabled:opacity-40"
                    >
                      <Minus className="w-3.5 h-3.5" />
                    </button>
                    <span className="w-8 text-center text-xs font-bold">{item.quantity}</span>
                    <button
                      type="button"
                      disabled={updatingId === item.id || item.quantity >= item.stock_quantity}
                      onClick={() => handleQtyChange(item, item.quantity + 1)}
                      className="p-1.5 rounded-lg border border-slate-200 hover:bg-slate-100 disabled:opacity-40"
                    >
                      <Plus className="w-3.5 h-3.5" />
                    </button>
                    <span className="text-[11px] text-slate-500 ml-1">({item.stock_quantity} available)</span>
                  </div>

                  <button
                    type="button"
                    disabled={updatingId === item.id}
                    onClick={() => handleRemove(item.id)}
                    className="inline-flex items-center gap-1 text-xs font-semibold text-rose-600 hover:text-rose-700"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                    Remove
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Summary Card */}
        <div className="bg-white rounded-2xl border border-slate-200 p-5 h-fit shadow-sm space-y-4">
          <h2 className="text-base font-bold text-slate-900">Order Summary</h2>
          <div className="space-y-2 text-xs text-slate-600">
            <div className="flex justify-between">
              <span>Subtotal</span>
              <span className="font-semibold text-slate-900">₹{cart.subtotal.toLocaleString("en-IN")}</span>
            </div>
            <div className="flex justify-between">
              <span>Estimated GST</span>
              <span className="font-semibold text-slate-900">₹{cart.estimated_tax.toLocaleString("en-IN")}</span>
            </div>
            <div className="flex justify-between">
              <span>Shipping Fee</span>
              <span className="font-semibold text-slate-900">
                {cart.shipping_fee === 0 ? (
                  <span className="text-emerald-600">FREE</span>
                ) : (
                  `₹${cart.shipping_fee.toLocaleString("en-IN")}`
                )}
              </span>
            </div>
            <p className="text-[11px] text-slate-400">Free shipping on orders ₹999 and above.</p>
            <div className="pt-3 border-t border-slate-200 flex justify-between text-sm font-bold text-slate-900">
              <span>Estimated Total</span>
              <span>₹{cart.estimated_total.toLocaleString("en-IN")}</span>
            </div>
          </div>

          <button
            type="button"
            disabled={cart.has_stock_issues}
            onClick={() => navigate("/checkout")}
            className="w-full py-3 rounded-xl bg-indigo-600 text-white text-xs font-bold hover:bg-indigo-700 transition flex items-center justify-center gap-2 disabled:bg-slate-200 disabled:text-slate-400"
          >
            {t.checkout}
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
