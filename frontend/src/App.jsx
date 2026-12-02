import React from "react";
import { AlertCircle, CheckCircle2, Info } from "lucide-react";
import { AuthModal } from "./components/AuthModal";
import { ChatDrawer } from "./components/ChatDrawer";
import { Navbar } from "./components/Navbar";
import { ImageSearchModal, VoiceSearchModal } from "./components/SearchModals";
import { AppProvider, useApp } from "./context/AppContext";
import { AdminDashboardPage } from "./pages/AdminDashboardPage";
import { CartPage } from "./pages/CartPage";
import { CheckoutPage } from "./pages/CheckoutPage";
import { ComparePage } from "./pages/ComparePage";
import { HomePage } from "./pages/HomePage";
import { OrdersPage } from "./pages/OrdersPage";
import { ProductDetailPage } from "./pages/ProductDetailPage";
import { ProfilePage } from "./pages/ProfilePage";
import { SellerDashboardPage } from "./pages/SellerDashboardPage";
import { WishlistPage } from "./pages/WishlistPage";

function ToastBanner() {
  const { toast } = useApp();
  if (!toast) return null;

  const styles =
    toast.type === "error"
      ? "bg-rose-600 text-white"
      : toast.type === "success"
      ? "bg-emerald-600 text-white"
      : "bg-slate-900 text-white";

  const Icon =
    toast.type === "error" ? AlertCircle : toast.type === "success" ? CheckCircle2 : Info;

  return (
    <div
      role="status"
      className={`fixed top-16 right-4 z-50 max-w-sm px-4 py-2.5 rounded-xl shadow-xl text-xs font-semibold flex items-center gap-2 ${styles}`}
    >
      <Icon className="w-4 h-4 shrink-0" />
      <span>{toast.message}</span>
    </div>
  );
}

function AppRouter() {
  const { route } = useApp();
  const [pathname, searchQuery] = route.split("?");

  if (pathname.startsWith("/products/")) {
    const idStr = pathname.replace("/products/", "").split("/")[0];
    const productId = Number(idStr);
    if (!Number.isNaN(productId) && productId > 0) {
      return <ProductDetailPage productId={productId} />;
    }
  }
  if (pathname === "/compare") return <ComparePage searchQuery={searchQuery || ""} />;
  if (pathname === "/cart") return <CartPage />;
  if (pathname === "/wishlist") return <WishlistPage />;
  if (pathname === "/checkout") return <CheckoutPage />;
  if (pathname === "/orders") return <OrdersPage searchQuery={searchQuery || ""} />;
  if (pathname === "/profile") return <ProfilePage />;
  if (pathname === "/seller") return <SellerDashboardPage />;
  if (pathname === "/admin") return <AdminDashboardPage />;

  return <HomePage />;
}

export default function App() {
  return (
    <AppProvider>
      <div className="min-h-screen flex flex-col bg-slate-50 text-slate-900">
        <Navbar />
        <ToastBanner />

        <main className="flex-1 max-w-7xl w-full mx-auto px-4 py-6">
          <AppRouter />
        </main>

        <footer className="border-t border-slate-200 bg-white py-4 text-center text-xs text-slate-500">
          ShopAI Prototype · AI-Based Shopping System (FastAPI + SQLite D1–D6 + React + Tailwind)
        </footer>

        <AuthModal />
        <VoiceSearchModal />
        <ImageSearchModal />
        <ChatDrawer />
      </div>
    </AppProvider>
  );
}
