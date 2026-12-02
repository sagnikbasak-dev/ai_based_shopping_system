import React, { useEffect, useState } from "react";
import { ArrowLeft, GitCompare, Heart, ShieldCheck, ShoppingCart, Star, Tag } from "lucide-react";
import { api } from "../api/client";
import { ProductCard } from "../components/ProductCard";
import { useApp } from "../context/AppContext";

export function ProductDetailPage({ productId }) {
  const { navigate, addToCart, toggleWishlist, wishlist, compareIds, toggleCompare, user, showToast, t } = useApp();
  const [product, setProduct] = useState(null);
  const [alternatives, setAlternatives] = useState([]);
  const [qty, setQty] = useState(1);
  const [loading, setLoading] = useState(true);

  const [rating, setRating] = useState(5);
  const [revTitle, setRevTitle] = useState("");
  const [revComment, setRevComment] = useState("");
  const [submittingRev, setSubmittingRev] = useState(false);

  const loadProduct = async () => {
    setLoading(true);
    try {
      const [detail, alts] = await Promise.all([
        api.getProduct(productId),
        api.getBudgetAlternatives(productId).catch(() => ({ items: [] })),
      ]);
      setProduct(detail);
      setAlternatives(alts.items || []);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProduct();
  }, [productId]);

  const handleReviewSubmit = async (e) => {
    e.preventDefault();
    setSubmittingRev(true);
    try {
      await api.submitReview(productId, { rating, title: revTitle, comment: revComment });
      setRevTitle("");
      setRevComment("");
      showToast("Review submitted!", "success");
      await loadProduct();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setSubmittingRev(false);
    }
  };

  if (loading) {
    return <div className="p-8 text-center text-sm text-slate-500">Loading product details...</div>;
  }
  if (!product) {
    return (
      <div className="p-8 text-center space-y-3">
        <p className="text-slate-600">Product not found.</p>
        <button type="button" onClick={() => navigate("/")} className="text-indigo-600 text-sm font-semibold">
          Back to Home
        </button>
      </div>
    );
  }

  const isWishlisted = wishlist.some((w) => w.product_id === product.id);
  const isCompared = compareIds.includes(product.id);

  return (
    <div className="space-y-8">
      <button
        type="button"
        onClick={() => navigate("/")}
        className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-indigo-600"
      >
        <ArrowLeft className="w-4 h-4" />
        Back to Catalogue
      </button>

      {/* Main Product Card */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 grid grid-cols-1 md:grid-cols-2 gap-8 shadow-sm">
        <div className="bg-slate-100 rounded-2xl overflow-hidden flex items-center justify-center min-h-[280px]">
          <img src={product.image_url} alt={product.title} className="w-full h-full object-cover" />
        </div>

        <div className="space-y-4">
          <div>
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span className="font-semibold text-indigo-600">
                {product.category_name} · {product.brand}
              </span>
              <span className="font-mono">SKU: {product.sku}</span>
            </div>
            <h1 className="text-2xl font-bold text-slate-900 mt-1">{product.title}</h1>
            <div className="flex items-center gap-2 mt-2">
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 text-xs font-bold">
                <Star className="w-3.5 h-3.5 fill-amber-400 text-amber-400" />
                {product.avg_rating.toFixed(1)}
              </span>
              <span className="text-xs text-slate-500">({product.review_count} reviews)</span>
              <span
                className={`text-xs font-semibold px-2 py-0.5 rounded-full ${
                  product.stock_quantity > 0 ? "bg-emerald-50 text-emerald-700" : "bg-rose-50 text-rose-700"
                }`}
              >
                {product.stock_quantity > 0 ? `${t.inStock} (${product.stock_quantity} left)` : t.outOfStock}
              </span>
            </div>
          </div>

          <div className="flex items-baseline gap-3">
            <span className="text-3xl font-bold text-slate-900">₹{product.price.toLocaleString("en-IN")}</span>
            {product.mrp > product.price && (
              <span className="text-sm text-slate-400 line-through">
                ₹{product.mrp.toLocaleString("en-IN")}
              </span>
            )}
            <span className="text-xs text-slate-500">+ {product.tax_rate_percent}% GST</span>
          </div>

          <p className="text-sm text-slate-700 leading-relaxed">{product.description}</p>

          {product.offers?.length > 0 && (
            <div className="space-y-1.5">
              {product.offers.map((off) => (
                <div
                  key={off.id}
                  className="p-2.5 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 flex items-center gap-2"
                >
                  <Tag className="w-4 h-4 shrink-0" />
                  <span>
                    {off.title} {off.promo_code && <strong className="font-mono">[{off.promo_code}]</strong>}
                  </span>
                </div>
              ))}
            </div>
          )}

          <div className="flex items-center gap-2 text-xs text-slate-600">
            <ShieldCheck className="w-4 h-4 text-indigo-600" />
            <span>
              {product.is_returnable
                ? `Eligible for ${product.return_window_days}-day easy return`
                : "Non-returnable item (fresh/perishable)"}
            </span>
          </div>

          {/* Quantity & Actions */}
          <div className="flex flex-wrap items-center gap-3 pt-2">
            <input
              type="number"
              min={1}
              max={Math.max(1, product.stock_quantity)}
              value={qty}
              onChange={(e) => {
                const val = Number(e.target.value);
                if (Number.isNaN(val)) {
                  setQty(1);
                } else {
                  setQty(val);
                }
              }}
              className="w-20 px-3 py-2 text-sm border border-slate-300 rounded-xl text-center"
            />
            <button
              type="button"
              disabled={product.stock_quantity <= 0}
              onClick={() => {
                if (!Number.isInteger(qty) || qty < 1) {
                  showToast("Please enter a valid quantity of at least 1.", "error");
                  setQty(1);
                  return;
                }
                if (qty > product.stock_quantity) {
                  showToast(`Requested quantity (${qty}) exceeds available stock (${product.stock_quantity}).`, "error");
                  setQty(product.stock_quantity);
                  return;
                }
                addToCart(product.id, qty);
              }}
              className="flex-1 min-w-[160px] py-2.5 px-4 rounded-xl bg-indigo-600 text-white text-sm font-semibold hover:bg-indigo-700 flex items-center justify-center gap-2 disabled:bg-slate-200 disabled:text-slate-400"
            >
              <ShoppingCart className="w-4 h-4" />
              {t.addToCart}
            </button>
            <button
              type="button"
              onClick={() => toggleWishlist(product.id)}
              className={`p-2.5 rounded-xl border ${
                isWishlisted ? "bg-rose-500 text-white border-rose-500" : "border-slate-300 text-slate-600"
              }`}
            >
              <Heart className="w-5 h-5" />
            </button>
            <button
              type="button"
              onClick={() => toggleCompare(product.id)}
              className={`p-2.5 rounded-xl border ${
                isCompared ? "bg-indigo-600 text-white border-indigo-600" : "border-slate-300 text-slate-600"
              }`}
              title={t.compare}
            >
              <GitCompare className="w-5 h-5" />
            </button>
          </div>
        </div>
      </div>

      {/* Specifications Table */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
        <h2 className="text-lg font-bold text-slate-900 mb-3">Specifications</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {Object.entries(product.specifications_json || {}).map(([k, v]) => (
            <div key={k} className="flex justify-between p-3 rounded-xl bg-slate-50 border border-slate-100 text-sm">
              <span className="font-medium text-slate-600">{k}</span>
              <span className="font-semibold text-slate-900">{String(v)}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Budget-Aware Alternatives */}
      {alternatives.length > 0 && (
        <div className="space-y-3">
          <h2 className="text-lg font-bold text-slate-900">Budget-Friendly & Similar Alternatives</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {alternatives.map((item) => (
              <ProductCard
                key={item.product.id}
                product={item.product}
                reason={item.reason}
                strategy={item.strategy}
              />
            ))}
          </div>
        </div>
      )}

      {/* Customer Reviews */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5">
        <h2 className="text-lg font-bold text-slate-900">Customer Reviews ({product.reviews?.length || 0})</h2>

        {user?.role === "customer" && (
          <form onSubmit={handleReviewSubmit} className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
            <div className="flex items-center gap-3">
              <label className="text-xs font-semibold text-slate-700">Your Rating:</label>
              <select
                value={rating}
                onChange={(e) => setRating(Number(e.target.value))}
                className="text-xs border border-slate-300 rounded-lg px-2 py-1 bg-white"
              >
                {[5, 4, 3, 2, 1].map((r) => (
                  <option key={r} value={r}>
                    {r} Star{r > 1 ? "s" : ""}
                  </option>
                ))}
              </select>
            </div>
            <input
              type="text"
              required
              value={revTitle}
              onChange={(e) => setRevTitle(e.target.value)}
              placeholder="Review headline"
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl bg-white"
            />
            <textarea
              required
              rows={2}
              value={revComment}
              onChange={(e) => setRevComment(e.target.value)}
              placeholder="Share your experience..."
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl bg-white"
            />
            <button
              type="submit"
              disabled={submittingRev}
              className="px-4 py-2 rounded-xl bg-indigo-600 text-white text-xs font-semibold hover:bg-indigo-700"
            >
              Submit Review
            </button>
          </form>
        )}

        <div className="space-y-3">
          {(product.reviews || []).map((r) => (
            <div key={r.id} className="p-4 rounded-xl border border-slate-100 bg-slate-50/60">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 text-xs font-bold">
                    {r.rating} ★
                  </span>
                  <span className="font-semibold text-sm text-slate-900">{r.title}</span>
                </div>
                {r.is_verified_purchase && (
                  <span className="text-[11px] font-semibold text-emerald-700">Verified Purchase</span>
                )}
              </div>
              <p className="text-xs text-slate-600 mt-1.5">{r.comment}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
