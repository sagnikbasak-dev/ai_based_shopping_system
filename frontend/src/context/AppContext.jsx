import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "../api/client";
import { translations } from "../i18n/translations";

const AppContext = createContext(null);

function getCurrentRoute() {
  return window.location.pathname + window.location.search;
}

export function AppProvider({ children }) {
  const [route, setRoute] = useState(getCurrentRoute);
  const [language, setLanguageState] = useState(() => localStorage.getItem("shopai_lang") || "en");
  const [user, setUser] = useState(null);
  const [greeting, setGreeting] = useState("");
  const [cart, setCart] = useState(null);
  const [wishlist, setWishlist] = useState([]);
  const [compareIds, setCompareIds] = useState([]);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [voiceModalOpen, setVoiceModalOpen] = useState(false);
  const [imageModalOpen, setImageModalOpen] = useState(false);
  const [searchResults, setSearchResults] = useState(null);
  const [toast, setToast] = useState(null);

  const t = translations[language] || translations.en;

  const showToast = useCallback((message, type = "info") => {
    setToast({ message, type, id: Date.now() });
    setTimeout(() => {
      setToast((prev) => (prev && Date.now() - prev.id >= 2900 ? null : prev));
    }, 3000);
  }, []);

  const navigate = useCallback((to) => {
    window.history.pushState({}, "", to);
    setRoute(to);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }, []);

  useEffect(() => {
    const onPop = () => setRoute(getCurrentRoute());
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  const refreshCartAndWishlist = useCallback(async (activeUser) => {
    const targetUser = activeUser || user;
    if (!targetUser || targetUser.role !== "customer") {
      setCart(null);
      setWishlist([]);
      return;
    }
    try {
      const [c, w] = await Promise.all([api.getCart(), api.getWishlist()]);
      setCart(c);
      setWishlist(w);
    } catch {
      // Ignore transient errors
    }
  }, [user]);

  const refreshUser = useCallback(async () => {
    const token = localStorage.getItem("shopai_token");
    if (!token) {
      setUser(null);
      setGreeting("");
      setCart(null);
      setWishlist([]);
      return null;
    }
    try {
      const me = await api.getMe();
      setUser(me);
      setGreeting(me.greeting);
      if (me.preferred_language) {
        setLanguageState(me.preferred_language);
        localStorage.setItem("shopai_lang", me.preferred_language);
      }
      await refreshCartAndWishlist(me);
      return me;
    } catch {
      localStorage.removeItem("shopai_token");
      setUser(null);
      setGreeting("");
      return null;
    }
  }, [refreshCartAndWishlist]);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const handleAuthSuccess = async (tokenResponse) => {
    localStorage.setItem("shopai_token", tokenResponse.access_token);
    setGreeting(tokenResponse.greeting);
    const me = await refreshUser();
    setAuthModalOpen(false);
    showToast(tokenResponse.greeting, "success");
    if (me?.role === "seller") {
      navigate("/seller");
    } else if (me?.role === "admin") {
      navigate("/admin");
    } else if (route.startsWith("/seller") || route.startsWith("/admin")) {
      navigate("/");
    }
  };

  const logout = () => {
    localStorage.removeItem("shopai_token");
    setUser(null);
    setGreeting("");
    setCart(null);
    setWishlist([]);
    showToast("Signed out successfully", "info");
    navigate("/");
  };

  const setLanguage = async (lang) => {
    setLanguageState(lang);
    localStorage.setItem("shopai_lang", lang);
    if (user) {
      try {
        const updated = await api.updateMe({ preferred_language: lang });
        setUser(updated);
        setGreeting(updated.greeting);
      } catch {
        // Keep local toggle
      }
    }
  };

  const addToCart = async (productId, quantity = 1) => {
    if (!user) {
      setAuthModalOpen(true);
      showToast("Please sign in as a customer to add items to your cart", "info");
      return false;
    }
    if (user.role !== "customer") {
      showToast("Switch to a customer account to use the shopping cart", "error");
      return false;
    }
    try {
      const updated = await api.addToCart(productId, quantity);
      setCart(updated);
      showToast("Added to cart", "success");
      return true;
    } catch (err) {
      showToast(err.message, "error");
      return false;
    }
  };

  const toggleWishlist = async (productId) => {
    if (!user) {
      setAuthModalOpen(true);
      showToast("Please sign in to save items to your wishlist", "info");
      return;
    }
    if (user.role !== "customer") {
      showToast("Wishlist is available for customer accounts", "error");
      return;
    }
    const exists = wishlist.some((w) => w.product_id === productId);
    try {
      if (exists) {
        await api.removeFromWishlist(productId);
        setWishlist((prev) => prev.filter((w) => w.product_id !== productId));
        showToast("Removed from wishlist", "info");
      } else {
        await api.addToWishlist(productId);
        const w = await api.getWishlist();
        setWishlist(w);
        showToast("Saved to wishlist", "success");
      }
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const toggleCompare = (productId) => {
    setCompareIds((prev) => {
      if (prev.includes(productId)) {
        return prev.filter((id) => id !== productId);
      }
      if (prev.length >= 4) {
        showToast("You can compare up to 4 products at a time", "error");
        return prev;
      }
      return [...prev, productId];
    });
  };

  const clearCompare = () => setCompareIds([]);

  const runSmartSearch = async (query) => {
    const trimmed = query.trim();
    if (!trimmed) {
      setSearchResults(null);
      return;
    }
    try {
      const res = await api.smartSearch(trimmed);
      setSearchResults(res);
      if (route !== "/") navigate("/");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  return (
    <AppContext.Provider
      value={{
        route,
        navigate,
        language,
        setLanguage,
        t,
        user,
        greeting,
        cart,
        setCart,
        wishlist,
        refreshUser,
        refreshCartAndWishlist,
        handleAuthSuccess,
        logout,
        addToCart,
        toggleWishlist,
        compareIds,
        toggleCompare,
        clearCompare,
        authModalOpen,
        setAuthModalOpen,
        voiceModalOpen,
        setVoiceModalOpen,
        imageModalOpen,
        setImageModalOpen,
        searchResults,
        setSearchResults,
        runSmartSearch,
        toast,
        showToast,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  return useContext(AppContext);
}
