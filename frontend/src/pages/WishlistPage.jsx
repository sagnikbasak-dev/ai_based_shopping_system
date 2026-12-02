import React, { useEffect, useState } from "react";
import { Heart, ShoppingCart, Star, Trash2 } from "lucide-react";
import { api } from "../api/client";
import { useApp } from "../context/AppContext";

export function WishlistPage() {
  const { user, wishlist, refreshCartAndWishlist, addToCart, toggleWishlist, navigate, setAuthModalOpen, t } =
    useApp();
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (user?.role === "customer") {
      setLoading(true);
      refreshCartAndWishlist(user).finally(() => setLoading(false));
    }
  }, [user, refreshCartAndWishlist]);

  if (!user) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center space-y-4">
        <Heart className="w-12 h-12 text-rose-500 mx-auto" />
        <h1 className="text-xl font-bold text-slate-900">{t.wishlist}</h1>
        <p className="text-sm text-slate-600">Sign in as a customer to view your saved wishlist items.</p>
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
        <p className="text-sm text-slate-600">Wishlist is only available for customer accounts.</p>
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

  const moveToCart = async (productId) => {
    const ok = await addToCart(productId, 1);
    if (ok) {
      await api.removeFromWishlist(productId).catch(() => {});
      await refreshCartAndWishlist(user);
    }
  };

  if (loading && wishlist.length === 0) {
    return <div className="p-8 text-center text-sm text-slate-500">Loading wishlist...</div>;
  }

  if (wishlist.length === 0) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center space-y-4">
        <Heart className="w-12 h-12 text-slate-300 mx-auto" />
        <h1 className="text-xl font-bold text-slate-900">{t.emptyWishlist}</h1>
        <p className="text-sm text-slate-500">Save your favorite products to track prices and move them to cart later.</p>
        <button
          type="button"
          onClick={() => navigate("/")}
          className="px-5 py-2.5 rounded-xl bg-indigo-600 text-white text-xs font-semibold hover:bg-indigo-700"
        >
          Explore Products
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-900">
          {t.wishlist} ({wishlist.length})
        </h1>
        <button
          type="button"
          onClick={() => navigate("/cart")}
          className="text-xs font-semibold text-indigo-600 hover:underline"
        >
          Go to {t.cart}
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        {wishlist.map((item) => (
          <div
            key={item.id}
            className="bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm flex flex-col"
          >
            <button
              type="button"
              onClick={() => navigate(`/products/${item.product_id}`)}
              className="relative h-44 bg-slate-100 block w-full overflow-hidden"
            >
              <img src={item.image_url} alt={item.title} className="w-full h-full object-cover" />
              {item.stock_quantity <= 0 && (
                <span className="absolute top-2.5 left-2.5 px-2.5 py-0.5 rounded-full bg-rose-600 text-white text-[11px] font-bold">
                  {t.outOfStock}
                </span>
              )}
            </button>

            <div className="p-4 flex-1 flex flex-col justify-between gap-3">
              <div>
                <div className="flex items-center justify-between text-[11px] text-slate-500 mb-1">
                  <span className="font-semibold text-indigo-600">{item.brand}</span>
                  <span className="inline-flex items-center gap-0.5 text-amber-600 font-semibold">
                    <Star className="w-3.5 h-3.5 fill-amber-400 text-amber-400" />
                    {item.avg_rating.toFixed(1)}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => navigate(`/products/${item.product_id}`)}
                  className="text-sm font-bold text-slate-900 hover:text-indigo-600 text-left line-clamp-2"
                >
                  {item.title}
                </button>
                <div className="flex items-baseline gap-2 mt-2">
                  <span className="text-base font-bold text-slate-900">
                    ₹{item.price.toLocaleString("en-IN")}
                  </span>
                  {item.mrp > item.price && (
                    <span className="text-xs text-slate-400 line-through">
                      ₹{item.mrp.toLocaleString("en-IN")}
                    </span>
                  )}
                </div>
              </div>

              <div className="flex items-center gap-2 pt-2 border-t border-slate-100">
                <button
                  type="button"
                  disabled={item.stock_quantity <= 0}
                  onClick={() => moveToCart(item.product_id)}
                  className="flex-1 py-2 px-3 rounded-xl bg-indigo-600 text-white text-xs font-semibold hover:bg-indigo-700 inline-flex items-center justify-center gap-1.5 disabled:bg-slate-200 disabled:text-slate-400"
                >
                  <ShoppingCart className="w-3.5 h-3.5" />
                  {item.stock_quantity > 0 ? "Move to Cart" : t.outOfStock}
                </button>
                <button
                  type="button"
                  onClick={() => toggleWishlist(item.product_id)}
                  title="Remove from wishlist"
                  className="p-2 rounded-xl border border-slate-200 text-slate-500 hover:text-rose-600 hover:bg-rose-50"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
