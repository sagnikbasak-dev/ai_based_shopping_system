import React from "react";
import { GitCompare, Heart, ShoppingCart, Sparkles, Star } from "lucide-react";
import { useApp } from "../context/AppContext";

const FALLBACK_IMG =
  "data:image/svg+xml;utf8," +
  encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="400"><rect width="100%" height="100%" fill="#e2e8f0"/><text x="50%" y="50%" dominant-baseline="middle" text-anchor="middle" fill="#475569" font-family="sans-serif" font-size="22">ShopAI Product</text></svg>'
  );

export function ProductCard({ product, reason = null, strategy = null }) {
  const { navigate, addToCart, toggleWishlist, wishlist, compareIds, toggleCompare, t } = useApp();

  const isWishlisted = wishlist.some((w) => w.product_id === product.id);
  const isCompared = compareIds.includes(product.id);
  const discountPct =
    product.mrp > product.price ? Math.round(((product.mrp - product.price) / product.mrp) * 100) : 0;

  return (
    <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm hover:shadow-md transition flex flex-col">
      <div className="relative bg-slate-100 h-44 overflow-hidden group">
        <button
          type="button"
          onClick={() => navigate(`/products/${product.id}`)}
          className="w-full h-full block"
        >
          <img
            src={product.image_url}
            alt={product.title}
            onError={(e) => {
              e.currentTarget.onerror = null;
              e.currentTarget.src = FALLBACK_IMG;
            }}
            className="w-full h-full object-cover group-hover:scale-105 transition duration-300"
          />
        </button>

        {discountPct > 0 && (
          <span className="absolute top-2.5 left-2.5 px-2 py-0.5 text-[11px] font-bold bg-emerald-600 text-white rounded-full">
            {discountPct}% OFF
          </span>
        )}

        <button
          type="button"
          onClick={() => toggleWishlist(product.id)}
          title={t.wishlist}
          className={`absolute top-2.5 right-2.5 p-1.5 rounded-full shadow-sm transition ${
            isWishlisted ? "bg-rose-500 text-white" : "bg-white/90 text-slate-600 hover:text-rose-500"
          }`}
        >
          <Heart className="w-4 h-4" />
        </button>

        {product.stock_quantity <= 0 && (
          <div className="absolute inset-0 bg-slate-900/50 flex items-center justify-center">
            <span className="px-3 py-1 bg-rose-600 text-white text-xs font-bold rounded-full">
              {t.outOfStock}
            </span>
          </div>
        )}
      </div>

      <div className="p-4 flex-1 flex flex-col justify-between gap-3">
        <div>
          <div className="flex items-center justify-between text-[11px] text-slate-500 mb-1">
            <span className="font-medium text-indigo-600">{product.category_name || product.brand}</span>
            <span className="inline-flex items-center gap-0.5 font-semibold text-amber-600">
              <Star className="w-3.5 h-3.5 fill-amber-400 text-amber-400" />
              {product.avg_rating.toFixed(1)}
            </span>
          </div>

          <button
            type="button"
            onClick={() => navigate(`/products/${product.id}`)}
            className="text-left font-semibold text-sm text-slate-900 hover:text-indigo-600 line-clamp-2"
          >
            {product.title}
          </button>

          <p className="text-xs text-slate-500 mt-1 line-clamp-2">{product.short_description}</p>

          {reason && (
            <div className="mt-2 p-2 rounded-xl bg-indigo-50 border border-indigo-100 text-[11px] text-indigo-800 flex items-start gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-indigo-600 shrink-0 mt-0.5" />
              <span>
                {reason}
                {strategy && (
                  <span className="ml-1 text-[10px] uppercase tracking-wide text-indigo-500 font-semibold">
                    ({strategy.replace("_", " ")})
                  </span>
                )}
              </span>
            </div>
          )}
        </div>

        <div className="space-y-2 pt-1 border-t border-slate-100">
          <div className="flex items-baseline gap-2">
            <span className="text-base font-bold text-slate-900">₹{product.price.toLocaleString("en-IN")}</span>
            {product.mrp > product.price && (
              <span className="text-xs text-slate-400 line-through">
                ₹{product.mrp.toLocaleString("en-IN")}
              </span>
            )}
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={product.stock_quantity <= 0}
              onClick={() => addToCart(product.id, 1)}
              className="flex-1 flex items-center justify-center gap-1.5 py-2 px-3 rounded-xl bg-indigo-600 text-white text-xs font-semibold hover:bg-indigo-700 transition disabled:bg-slate-200 disabled:text-slate-400"
            >
              <ShoppingCart className="w-3.5 h-3.5" />
              {product.stock_quantity > 0 ? t.addToCart : t.outOfStock}
            </button>

            <button
              type="button"
              onClick={() => toggleCompare(product.id)}
              title={t.compare}
              className={`p-2 rounded-xl border text-xs transition ${
                isCompared
                  ? "bg-indigo-600 border-indigo-600 text-white"
                  : "border-slate-200 text-slate-600 hover:bg-slate-100"
              }`}
            >
              <GitCompare className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
