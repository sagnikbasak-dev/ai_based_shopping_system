import React, { useEffect, useState } from "react";
import { AlertTriangle, GitCompare, ShieldCheck, Sparkles, Tag } from "lucide-react";
import { api } from "../api/client";
import { ProductCard } from "../components/ProductCard";
import { useApp } from "../context/AppContext";

export function HomePage() {
  const {
    user,
    greeting,
    t,
    setAuthModalOpen,
    searchResults,
    setSearchResults,
    compareIds,
    navigate,
  } = useApp();

  const [categories, setCategories] = useState([]);
  const [products, setProducts] = useState([]);
  const [offers, setOffers] = useState([]);
  const [recs, setRecs] = useState(null);
  const [selectedCategory, setSelectedCategory] = useState("");
  const [sort, setSort] = useState("featured");
  const [simulateAiError, setSimulateAiError] = useState(false);
  const [loading, setLoading] = useState(true);
  const [catalogError, setCatalogError] = useState("");

  useEffect(() => {
    Promise.all([api.getCategories(), api.getOffers()])
      .then(([cats, offs]) => {
        setCategories(cats);
        setOffers(offs);
      })
      .catch(() => {});
  }, []);

  const loadCatalog = () => {
    setLoading(true);
    setCatalogError("");
    api
      .getProducts({ category: selectedCategory, sort })
      .then(setProducts)
      .catch((err) => {
        setProducts([]);
        setCatalogError(err.message || "Unable to reach backend API.");
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadCatalog();
  }, [selectedCategory, sort]);

  useEffect(() => {
    api
      .getRecommendations(4, simulateAiError)
      .then(setRecs)
      .catch(() => setRecs(null));
  }, [user, simulateAiError]);

  return (
    <div className="space-y-8">
      {/* Greeting Banner */}
      <section className="rounded-2xl bg-gradient-to-r from-indigo-600 via-indigo-700 to-violet-700 text-white p-6 shadow-md">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1.5">
            <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-white/15 text-xs font-medium">
              <Sparkles className="w-3.5 h-3.5" />
              {user
                ? user.personalization_consent
                  ? t.consentOn
                  : t.consentOff
                : "Guest Mode · Popular Picks"}
            </div>
            <h1 className="text-xl sm:text-2xl font-bold">{greeting || t.guestGreeting}</h1>
            {offers.length > 0 && (
              <div className="flex flex-wrap gap-2 pt-1">
                {offers.slice(0, 3).map((o) => (
                  <span
                    key={o.id}
                    className="inline-flex items-center gap-1 text-[11px] bg-white/15 px-2.5 py-1 rounded-lg"
                  >
                    <Tag className="w-3 h-3" />
                    {o.title}
                    {o.promo_code && <strong className="font-mono ml-1">({o.promo_code})</strong>}
                  </span>
                ))}
              </div>
            )}
          </div>

          {!user && (
            <button
              type="button"
              onClick={() => setAuthModalOpen(true)}
              className="self-start md:self-center px-4 py-2.5 rounded-xl bg-white text-indigo-700 text-xs font-bold shadow hover:bg-indigo-50 transition"
            >
              {t.signIn} / OTP
            </button>
          )}
        </div>
      </section>

      {/* Search Results View (when smart/voice/image search is active) */}
      {searchResults && (
        <section className="space-y-4">
          <div className="bg-white rounded-2xl border border-indigo-200 p-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-base font-bold text-slate-900">
                Search Results ({searchResults.total_results}) — Mode:{" "}
                <span className="uppercase text-indigo-600">{searchResults.mode.replace("_", " ")}</span>
              </h2>
              <div className="flex flex-wrap gap-2 mt-1 text-xs text-slate-600">
                <span>Query: &ldquo;{searchResults.intent.raw_query}&rdquo;</span>
                {searchResults.intent.detected_category && (
                  <span className="px-2 py-0.5 bg-indigo-50 text-indigo-700 rounded-full">
                    Category: {searchResults.intent.detected_category}
                  </span>
                )}
                {searchResults.intent.max_price && (
                  <span className="px-2 py-0.5 bg-emerald-50 text-emerald-700 rounded-full">
                    Budget &le; ₹{searchResults.intent.max_price.toLocaleString("en-IN")}
                  </span>
                )}
                {searchResults.detected_labels?.length > 0 && (
                  <span className="px-2 py-0.5 bg-violet-50 text-violet-700 rounded-full">
                    Visual Labels: {searchResults.detected_labels.join(", ")}
                  </span>
                )}
              </div>
            </div>

            <button
              type="button"
              onClick={() => setSearchResults(null)}
              className="px-3 py-1.5 rounded-lg border border-slate-300 text-xs font-semibold text-slate-700 hover:bg-slate-100"
            >
              Clear Search
            </button>
          </div>

          {searchResults.results.length === 0 ? (
            <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-sm text-slate-500">
              No matching products found. Try broadening your budget or keywords, or ask the AI Assistant!
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
              {searchResults.results.map((item) => (
                <ProductCard
                  key={item.product.id}
                  product={item.product}
                  reason={item.match_reasons.join(" · ")}
                />
              ))}
            </div>
          )}
        </section>
      )}

      {/* Recommended for You Section */}
      {!searchResults && recs && recs.items?.length > 0 && (
        <section className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-indigo-600" />
                {recs.personalized ? t.recommendedForYou : t.popularFallbackTitle}
              </h2>
              <p className="text-xs text-slate-500">
                {recs.personalized
                  ? "Tailored from your browsing, purchases, and preferences with transparent reasons."
                  : recs.fallback_reason || "Showing popular top-rated items across categories."}
              </p>
            </div>

            <label className="flex items-center gap-1.5 text-xs text-slate-600 bg-white px-3 py-1.5 rounded-xl border border-slate-200 cursor-pointer">
              <input
                type="checkbox"
                checked={simulateAiError}
                onChange={(e) => setSimulateAiError(e.target.checked)}
              />
              Simulate AI Fallback
            </label>
          </div>

          {recs.fallback_used && (
            <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-800 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>{recs.fallback_reason}</span>
            </div>
          )}

          {user && !user.personalization_consent && (
            <div className="p-3 rounded-xl bg-slate-100 border border-slate-200 text-xs text-slate-700 flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-slate-500 shrink-0" />
              <span>
                You opted out of AI personalization. Showing non-personalized popular items (you can re-enable this in{" "}
                <button
                  type="button"
                  onClick={() => navigate("/profile")}
                  className="underline font-semibold text-indigo-600"
                >
                  Profile
                </button>
                ).
              </span>
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {recs.items.map((item) => (
              <ProductCard
                key={item.product.id}
                product={item.product}
                reason={item.reason}
                strategy={item.strategy}
              />
            ))}
          </div>
        </section>
      )}

      {/* Full Catalogue with Category & Sort Filters */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setSelectedCategory("")}
              className={`px-3 py-1.5 rounded-full text-xs font-semibold transition ${
                selectedCategory === ""
                  ? "bg-indigo-600 text-white"
                  : "bg-white border border-slate-200 text-slate-700 hover:bg-slate-100"
              }`}
            >
              {t.allCategories}
            </button>
            {categories.map((cat) => (
              <button
                key={cat.id}
                type="button"
                onClick={() => setSelectedCategory(cat.slug)}
                className={`px-3 py-1.5 rounded-full text-xs font-semibold transition ${
                  selectedCategory === cat.slug
                    ? "bg-indigo-600 text-white"
                    : "bg-white border border-slate-200 text-slate-700 hover:bg-slate-100"
                }`}
              >
                {cat.name}
              </button>
            ))}
          </div>

          <select
            value={sort}
            onChange={(e) => setSort(e.target.value)}
            aria-label="Sort products"
            className="text-xs border border-slate-200 rounded-xl px-3 py-1.5 bg-white text-slate-700"
          >
            <option value="featured">Sort: Featured</option>
            <option value="price_asc">Price: Low to High</option>
            <option value="price_desc">Price: High to Low</option>
            <option value="rating_desc">Highest Rated</option>
            <option value="newest">Newest Arrivals</option>
          </select>
        </div>

        {loading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {[1, 2, 3, 4].map((n) => (
              <div key={n} className="h-72 rounded-2xl bg-slate-200 animate-pulse" />
            ))}
          </div>
        ) : catalogError ? (
          <div className="bg-rose-50 border border-rose-200 rounded-2xl p-6 text-center space-y-3">
            <p className="text-sm font-semibold text-rose-800">{catalogError}</p>
            <button
              type="button"
              onClick={loadCatalog}
              className="px-4 py-2 rounded-xl bg-rose-600 text-white text-xs font-semibold hover:bg-rose-700"
            >
              Retry
            </button>
          </div>
        ) : products.length === 0 ? (
          <div className="bg-white border border-slate-200 rounded-2xl p-8 text-center text-sm text-slate-500">
            No products found in this category.
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {products.map((p) => (
              <ProductCard key={p.id} product={p} />
            ))}
          </div>
        )}
      </section>

      {/* Compare Dock */}
      {compareIds.length >= 2 && (
        <div className="fixed bottom-5 left-5 z-40 bg-slate-900 text-white px-4 py-2.5 rounded-2xl shadow-xl flex items-center gap-3">
          <GitCompare className="w-4 h-4 text-indigo-400" />
          <span className="text-xs font-medium">{compareIds.length} products selected</span>
          <button
            type="button"
            onClick={() => navigate(`/compare?ids=${compareIds.join(",")}`)}
            className="px-3 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-semibold"
          >
            Compare Now
          </button>
        </div>
      )}
    </div>
  );
}
