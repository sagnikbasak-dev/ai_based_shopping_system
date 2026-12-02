import React, { useState } from "react";
import {
  Camera,
  GitCompare,
  Globe,
  Heart,
  LogOut,
  Mic,
  Package,
  Search,
  ShieldAlert,
  ShoppingBag,
  ShoppingCart,
  Store,
  User,
  X,
} from "lucide-react";
import { useApp } from "../context/AppContext";

export function Navbar() {
  const {
    route,
    navigate,
    language,
    setLanguage,
    t,
    user,
    cart,
    wishlist,
    compareIds,
    logout,
    setAuthModalOpen,
    setVoiceModalOpen,
    setImageModalOpen,
    searchResults,
    setSearchResults,
    runSmartSearch,
  } = useApp();

  const [query, setQuery] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    runSmartSearch(query);
  };

  const clearSearch = () => {
    setQuery("");
    setSearchResults(null);
  };

  const cartCount = cart?.item_count || 0;

  return (
    <header className="bg-white border-b border-slate-200 sticky top-0 z-30 shadow-sm">
      <div className="max-w-7xl mx-auto px-4 py-3 flex flex-wrap items-center gap-3 justify-between">
        {/* Brand */}
        <button
          type="button"
          onClick={() => {
            setSearchResults(null);
            navigate("/");
          }}
          className="flex items-center gap-2.5 text-left"
        >
          <div className="p-2 rounded-xl bg-indigo-600 text-white shadow-sm">
            <ShoppingBag className="w-5 h-5" />
          </div>
          <div>
            <span className="text-lg font-bold text-slate-900 block leading-none">{t.brand}</span>
            <span className="text-[11px] text-slate-500">AI Shopping System</span>
          </div>
        </button>

        {/* Smart Search Bar + Voice & Image Triggers */}
        <form onSubmit={handleSubmit} className="flex-1 min-w-[260px] max-w-xl order-3 md:order-2 w-full md:w-auto">
          <div className="flex items-center bg-slate-100 border border-slate-200 rounded-xl px-3 py-1.5 focus-within:ring-2 focus-within:ring-indigo-500 focus-within:bg-white transition">
            <Search className="w-4 h-4 text-slate-400 shrink-0 mr-2" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={t.searchPlaceholder}
              className="w-full bg-transparent text-sm text-slate-800 placeholder-slate-400 focus:outline-none"
            />
            {(query || searchResults) && (
              <button
                type="button"
                onClick={clearSearch}
                title="Clear search"
                className="p-1 text-slate-400 hover:text-slate-600"
              >
                <X className="w-4 h-4" />
              </button>
            )}
            <button
              type="button"
              onClick={() => setVoiceModalOpen(true)}
              title={t.voiceSearch}
              className="p-1.5 text-slate-500 hover:text-indigo-600 rounded-lg hover:bg-indigo-50 transition"
            >
              <Mic className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={() => setImageModalOpen(true)}
              title={t.imageSearch}
              className="p-1.5 text-slate-500 hover:text-indigo-600 rounded-lg hover:bg-indigo-50 transition"
            >
              <Camera className="w-4 h-4" />
            </button>
            <button
              type="submit"
              className="ml-1.5 px-3 py-1 bg-indigo-600 text-white text-xs font-semibold rounded-lg hover:bg-indigo-700 transition"
            >
              Go
            </button>
          </div>
        </form>

        {/* Right Actions */}
        <div className="flex flex-wrap items-center gap-1.5 sm:gap-2 order-2 md:order-3">
          {/* Role-based Portal Links */}
          {(user?.role === "seller" || user?.role === "admin") && (
            <button
              type="button"
              onClick={() => navigate("/seller")}
              className={`flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition ${
                route.startsWith("/seller")
                  ? "bg-emerald-600 text-white"
                  : "bg-emerald-50 text-emerald-700 hover:bg-emerald-100"
              }`}
            >
              <Store className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">{t.sellerPortal}</span>
            </button>
          )}
          {user?.role === "admin" && (
            <button
              type="button"
              onClick={() => navigate("/admin")}
              className={`flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition ${
                route.startsWith("/admin")
                  ? "bg-violet-600 text-white"
                  : "bg-violet-50 text-violet-700 hover:bg-violet-100"
              }`}
            >
              <ShieldAlert className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">{t.adminPortal}</span>
            </button>
          )}

          {/* Language Toggle EN/HI/BN */}
          <div className="flex items-center gap-1 border border-slate-200 rounded-lg px-2 py-1 bg-slate-50">
            <Globe className="w-3.5 h-3.5 text-slate-500" />
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              aria-label="Language toggle"
              className="text-xs font-medium text-slate-700 bg-transparent focus:outline-none cursor-pointer"
            >
              <option value="en">EN</option>
              <option value="hi">HI</option>
              <option value="bn">BN</option>
            </select>
          </div>

          {/* Compare */}
          <button
            type="button"
            onClick={() => navigate(`/compare${compareIds.length >= 2 ? `?ids=${compareIds.join(",")}` : ""}`)}
            className={`relative flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium transition ${
              route.startsWith("/compare") ? "bg-indigo-50 text-indigo-700" : "text-slate-700 hover:bg-slate-100"
            }`}
          >
            <GitCompare className="w-4 h-4 text-indigo-600" />
            <span className="hidden sm:inline">{t.compare}</span>
            {compareIds.length > 0 && (
              <span className="px-1.5 py-0.5 text-[10px] font-bold bg-indigo-600 text-white rounded-full">
                {compareIds.length}
              </span>
            )}
          </button>

          {/* Customer-focused actions (also shown to guests) */}
          {(!user || user.role === "customer") && (
            <>
              <button
                type="button"
                onClick={() => navigate("/wishlist")}
                className={`relative flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium transition ${
                  route.startsWith("/wishlist") ? "bg-rose-50 text-rose-700" : "text-slate-700 hover:bg-slate-100"
                }`}
              >
                <Heart className="w-4 h-4 text-rose-500" />
                <span className="hidden lg:inline">{t.wishlist}</span>
                {wishlist.length > 0 && (
                  <span className="px-1.5 py-0.5 text-[10px] font-bold bg-rose-500 text-white rounded-full">
                    {wishlist.length}
                  </span>
                )}
              </button>

              <button
                type="button"
                onClick={() => navigate("/cart")}
                className={`relative flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium transition ${
                  route.startsWith("/cart") ? "bg-emerald-50 text-emerald-700" : "text-slate-700 hover:bg-slate-100"
                }`}
              >
                <ShoppingCart className="w-4 h-4 text-emerald-600" />
                <span className="hidden sm:inline">{t.cart}</span>
                {cartCount > 0 && (
                  <span className="px-1.5 py-0.5 text-[10px] font-bold bg-emerald-600 text-white rounded-full">
                    {cartCount}
                  </span>
                )}
              </button>
            </>
          )}

          {user ? (
            <>
              {user.role === "customer" && (
                <button
                  type="button"
                  onClick={() => navigate("/orders")}
                  className={`flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium transition ${
                    route.startsWith("/orders") ? "bg-amber-50 text-amber-700" : "text-slate-700 hover:bg-slate-100"
                  }`}
                >
                  <Package className="w-4 h-4 text-amber-600" />
                  <span className="hidden sm:inline">{t.orders}</span>
                </button>
              )}
              <button
                type="button"
                onClick={() => navigate("/profile")}
                className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition ${
                  route.startsWith("/profile")
                    ? "bg-indigo-600 text-white"
                    : "bg-indigo-50 text-indigo-700 hover:bg-indigo-100"
                }`}
              >
                <User className="w-4 h-4" />
                <span className="hidden sm:inline">{user.full_name.split(" ")[0]}</span>
              </button>
              <button
                type="button"
                onClick={logout}
                title={t.signOut}
                className="p-1.5 rounded-lg text-slate-500 hover:text-rose-600 hover:bg-rose-50 transition"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </>
          ) : (
            <button
              type="button"
              onClick={() => setAuthModalOpen(true)}
              className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-indigo-600 text-white hover:bg-indigo-700 transition"
            >
              {t.signIn}
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
