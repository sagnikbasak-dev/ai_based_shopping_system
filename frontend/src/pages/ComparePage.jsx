import React, { useEffect, useState } from "react";
import { Award, GitCompare, ShoppingCart, Star, Trash2 } from "lucide-react";
import { api } from "../api/client";
import { useApp } from "../context/AppContext";

export function ComparePage({ searchQuery }) {
  const { compareIds, toggleCompare, clearCompare, addToCart, navigate, t } = useApp();
  const [data, setData] = useState(null);
  const [diffsOnly, setDiffsOnly] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const params = new URLSearchParams(searchQuery || "");
  const queryIds = params.get("ids")
    ? params
        .get("ids")
        .split(",")
        .map((x) => Number(x.trim()))
        .filter((n) => !Number.isNaN(n))
    : [];

  const activeIds = queryIds.length >= 2 ? queryIds : compareIds;

  useEffect(() => {
    if (activeIds.length < 2) {
      setData(null);
      return;
    }
    setLoading(true);
    setError("");
    api
      .compareProducts(activeIds)
      .then(setData)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [activeIds.join(",")]);

  if (activeIds.length < 2) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center space-y-4">
        <GitCompare className="w-10 h-10 text-indigo-600 mx-auto" />
        <h1 className="text-xl font-bold text-slate-900">Side-by-Side Product Comparison</h1>
        <p className="text-sm text-slate-600">{t.compareHint}</p>
        <div className="flex justify-center gap-3">
          <button
            type="button"
            onClick={() => navigate("/")}
            className="px-4 py-2 rounded-xl bg-indigo-600 text-white text-xs font-semibold"
          >
            Browse Products
          </button>
          <button
            type="button"
            onClick={() => navigate("/compare?ids=1,2")}
            className="px-4 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-slate-700"
          >
            Demo: Compare Headphones (1 vs 2)
          </button>
        </div>
      </div>
    );
  }

  if (loading) return <div className="p-8 text-center text-sm text-slate-500">Comparing products...</div>;
  if (error) return <div className="p-6 bg-rose-50 text-rose-700 rounded-xl text-sm">{error}</div>;
  if (!data) return null;

  const keysToShow = diffsOnly ? data.differences_only_keys : data.spec_keys;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Product Comparison</h1>
          <p className="text-xs text-slate-600 mt-1">{data.summary}</p>
        </div>

        <div className="flex items-center gap-3">
          <label className="flex items-center gap-1.5 text-xs text-slate-700 bg-white px-3 py-1.5 rounded-xl border border-slate-200 cursor-pointer">
            <input type="checkbox" checked={diffsOnly} onChange={(e) => setDiffsOnly(e.target.checked)} />
            Show differences only
          </label>
          {compareIds.length > 0 && (
            <button
              type="button"
              onClick={clearCompare}
              className="px-3 py-1.5 rounded-xl border border-slate-300 text-xs font-semibold text-slate-600 hover:bg-slate-100"
            >
              Clear Selection
            </button>
          )}
        </div>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 overflow-x-auto shadow-sm">
        <table className="w-full text-sm text-left border-collapse">
          <thead>
            <tr className="border-b border-slate-200 bg-slate-50">
              <th className="p-4 w-44 text-xs font-bold text-slate-500 uppercase">Attribute</th>
              {data.products.map((p) => (
                <th key={p.id} className="p-4 min-w-[220px] align-top">
                  <div className="space-y-2">
                    <img src={p.image_url} alt={p.title} className="w-full h-32 object-cover rounded-xl" />
                    <div className="flex flex-wrap gap-1">
                      {data.best_price_product_id === p.id && (
                        <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold">
                          Lowest Price
                        </span>
                      )}
                      {data.highest_rated_product_id === p.id && (
                        <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 text-[10px] font-bold inline-flex items-center gap-0.5">
                          <Award className="w-3 h-3" /> Top Rated
                        </span>
                      )}
                      {data.best_value_product_id === p.id && (
                        <span className="px-2 py-0.5 rounded-full bg-indigo-100 text-indigo-800 text-[10px] font-bold">
                          Best Value
                        </span>
                      )}
                    </div>
                    <button
                      type="button"
                      onClick={() => navigate(`/products/${p.id}`)}
                      className="font-bold text-slate-900 hover:text-indigo-600 text-left block"
                    >
                      {p.title}
                    </button>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        disabled={p.stock_quantity <= 0}
                        onClick={() => addToCart(p.id, 1)}
                        className="flex-1 py-1.5 px-2.5 rounded-lg bg-indigo-600 text-white text-xs font-semibold hover:bg-indigo-700 inline-flex items-center justify-center gap-1 disabled:bg-slate-200"
                      >
                        <ShoppingCart className="w-3.5 h-3.5" /> Add
                      </button>
                      {compareIds.includes(p.id) && (
                        <button
                          type="button"
                          onClick={() => toggleCompare(p.id)}
                          className="p-1.5 rounded-lg border border-slate-200 text-slate-500 hover:text-rose-600"
                          title="Remove from compare"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 text-xs">
            <tr>
              <td className="p-4 font-semibold text-slate-600">Price (MRP)</td>
              {data.products.map((p) => (
                <td key={p.id} className="p-4 font-bold text-slate-900">
                  ₹{p.price.toLocaleString("en-IN")}{" "}
                  <span className="text-slate-400 line-through font-normal">
                    ₹{p.mrp.toLocaleString("en-IN")}
                  </span>
                </td>
              ))}
            </tr>
            <tr>
              <td className="p-4 font-semibold text-slate-600">You Save</td>
              {data.products.map((p) => (
                <td key={p.id} className="p-4 text-emerald-700 font-semibold">
                  ₹{(data.savings_by_product_id?.[p.id] || 0).toLocaleString("en-IN")}
                </td>
              ))}
            </tr>
            <tr>
              <td className="p-4 font-semibold text-slate-600">Rating</td>
              {data.products.map((p) => (
                <td key={p.id} className="p-4">
                  <span className="inline-flex items-center gap-1 font-semibold text-amber-700">
                    <Star className="w-3.5 h-3.5 fill-amber-400 text-amber-400" />
                    {p.avg_rating.toFixed(1)} ({p.review_count})
                  </span>
                </td>
              ))}
            </tr>
            <tr>
              <td className="p-4 font-semibold text-slate-600">Availability</td>
              {data.products.map((p) => (
                <td key={p.id} className="p-4">
                  {p.stock_quantity > 0 ? (
                    <span className="text-emerald-700 font-semibold">{p.stock_quantity} in stock</span>
                  ) : (
                    <span className="text-rose-600 font-semibold">Out of stock</span>
                  )}
                </td>
              ))}
            </tr>
            {keysToShow.map((key) => (
              <tr key={key}>
                <td className="p-4 font-semibold text-slate-600">{key}</td>
                {data.products.map((p) => (
                  <td key={p.id} className="p-4 text-slate-800">
                    {String((p.specifications_json || {})[key] ?? "—")}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
