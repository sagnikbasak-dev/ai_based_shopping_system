import React, { useCallback, useEffect, useState } from "react";
import { Bell, MapPin, Plus, ShieldCheck, Trash2, User } from "lucide-react";
import { api } from "../api/client";
import { useApp } from "../context/AppContext";

export function ProfilePage() {
  const { user, refreshUser, setAuthModalOpen, showToast, t } = useApp();

  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [preferredLang, setPreferredLang] = useState("en");
  const [consent, setConsent] = useState(true);
  const [budgetMin, setBudgetMin] = useState("");
  const [budgetMax, setBudgetMax] = useState("");
  const [prefPayment, setPrefPayment] = useState("upi");
  const [storeName, setStoreName] = useState("");
  const [gstNumber, setGstNumber] = useState("");
  const [saving, setSaving] = useState(false);

  const [addresses, setAddresses] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [newAddr, setNewAddr] = useState({
    label: "Home",
    recipient_name: "",
    phone: "",
    line1: "",
    city: "",
    state: "",
    postal_code: "",
    is_default: true,
  });
  const [showAddrForm, setShowAddrForm] = useState(false);

  const loadExtras = useCallback(async () => {
    if (!user) return;
    try {
      const [addrs, notifs] = await Promise.all([api.getAddresses(), api.getNotifications()]);
      setAddresses(addrs);
      setNotifications(notifs);
    } catch {
      // ignore
    }
  }, [user]);

  useEffect(() => {
    if (user) {
      setFullName(user.full_name || "");
      setPhone(user.phone || "");
      setPreferredLang(user.preferred_language || "en");
      setConsent(Boolean(user.personalization_consent));
      setBudgetMin(user.profile?.budget_min ?? "");
      setBudgetMax(user.profile?.budget_max ?? "");
      setPrefPayment(user.profile?.preferred_payment_method || "upi");
      setStoreName(user.profile?.store_name || "");
      setGstNumber(user.profile?.gst_number || "");
      loadExtras();
    }
  }, [user, loadExtras]);

  if (!user) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center space-y-4">
        <User className="w-12 h-12 text-indigo-600 mx-auto" />
        <h1 className="text-xl font-bold text-slate-900">{t.profile}</h1>
        <p className="text-sm text-slate-600">Sign in to manage your preferences, privacy consent, and addresses.</p>
        <button
          type="button"
          onClick={() => setAuthModalOpen(true)}
          className="px-5 py-2.5 rounded-xl bg-indigo-600 text-white text-xs font-semibold"
        >
          {t.signIn}
        </button>
      </div>
    );
  }

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.updateMe({
        full_name: fullName,
        phone: phone || null,
        preferred_language: preferredLang,
        personalization_consent: consent,
        budget_min: budgetMin !== "" ? Number(budgetMin) : null,
        budget_max: budgetMax !== "" ? Number(budgetMax) : null,
        preferred_payment_method: prefPayment,
        ...(user.role === "seller" ? { store_name: storeName || null, gst_number: gstNumber || null } : {}),
      });
      await refreshUser();
      showToast("Profile & preferences updated!", "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setSaving(false);
    }
  };

  const handleClearAiData = async () => {
    if (!window.confirm("Delete your stored AI interaction & chat history and opt out of personalization?")) return;
    try {
      const res = await api.deletePersonalData();
      await refreshUser();
      showToast(
        `Cleared ${res.interactions_deleted} interactions, ${res.recommendations_deleted} recs, ${res.chat_sessions_deleted} chats.`,
        "info"
      );
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleAddAddress = async (e) => {
    e.preventDefault();
    try {
      await api.addAddress(newAddr);
      setShowAddrForm(false);
      setNewAddr({
        label: "Home",
        recipient_name: "",
        phone: "",
        line1: "",
        city: "",
        state: "",
        postal_code: "",
        is_default: false,
      });
      await loadExtras();
      showToast("Address saved!", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleDeleteAddress = async (id) => {
    try {
      await api.deleteAddress(id);
      await loadExtras();
      showToast("Address deleted", "info");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">My Profile, Privacy &amp; Notifications</h1>
          <p className="text-xs text-slate-500">
            Signed in as <strong>{user.email}</strong> · Role:{" "}
            <span className="uppercase font-bold text-indigo-600">{user.role}</span>
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Profile Form */}
        <form
          onSubmit={handleSaveProfile}
          className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4 text-xs"
        >
          <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-indigo-600" />
            Account Preferences &amp; AI Consent
          </h2>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Full Name</label>
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-xl"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Mobile Number</label>
              <input
                type="text"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-xl"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Preferred Language</label>
              <select
                value={preferredLang}
                onChange={(e) => setPreferredLang(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-xl bg-white"
              >
                <option value="en">English (EN)</option>
                <option value="hi">हिन्दी (HI)</option>
                <option value="bn">বাংলা (BN)</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Default Payment Method</label>
              <select
                value={prefPayment}
                onChange={(e) => setPrefPayment(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-xl bg-white"
              >
                <option value="upi">UPI</option>
                <option value="card">Card</option>
                <option value="net_banking">Net Banking</option>
                <option value="wallet">Wallet</option>
                <option value="cod">Cash on Delivery</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Budget Min (₹)</label>
              <input
                type="number"
                min={0}
                value={budgetMin}
                onChange={(e) => setBudgetMin(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-xl"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Budget Max (₹)</label>
              <input
                type="number"
                min={0}
                value={budgetMax}
                onChange={(e) => setBudgetMax(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-xl"
              />
            </div>

            {user.role === "seller" && (
              <>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Store Name</label>
                  <input
                    type="text"
                    value={storeName}
                    onChange={(e) => setStoreName(e.target.value)}
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">GST Number</label>
                  <input
                    type="text"
                    value={gstNumber}
                    onChange={(e) => setGstNumber(e.target.value)}
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl"
                  />
                </div>
              </>
            )}
          </div>

          <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 flex flex-wrap items-center justify-between gap-3">
            <label className="flex items-center gap-2 cursor-pointer font-semibold text-slate-800">
              <input
                type="checkbox"
                checked={consent}
                onChange={(e) => setConsent(e.target.checked)}
              />
              Enable AI Personalization (tailored recommendations &amp; interaction signals)
            </label>
            <button
              type="button"
              onClick={handleClearAiData}
              className="text-rose-600 font-semibold hover:underline"
            >
              Delete Personal AI Data &amp; Opt Out
            </button>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="px-5 py-2.5 rounded-xl bg-indigo-600 text-white font-semibold hover:bg-indigo-700"
          >
            {saving ? "Saving..." : t.saveChanges}
          </button>
        </form>

        {/* Notifications Log */}
        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
          <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <Bell className="w-4 h-4 text-amber-600" />
            Notifications ({notifications.length})
          </h2>
          <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
            {notifications.length === 0 ? (
              <p className="text-xs text-slate-400">No notifications yet.</p>
            ) : (
              notifications.map((n) => (
                <div key={n.id} className="p-3 rounded-xl bg-slate-50 border border-slate-100 text-xs space-y-1">
                  <div className="flex justify-between items-center">
                    <span className="font-bold text-slate-900">{n.title}</span>
                    <span className="px-1.5 py-0.5 rounded bg-indigo-100 text-indigo-700 text-[10px] uppercase font-bold">
                      {n.channel}
                    </span>
                  </div>
                  <p className="text-slate-600">{n.message}</p>
                  <p className="text-[10px] text-slate-400">{new Date(n.created_at).toLocaleString()}</p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Saved Addresses */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <MapPin className="w-4 h-4 text-indigo-600" />
            Saved Shipping Addresses ({addresses.length})
          </h2>
          <button
            type="button"
            onClick={() => setShowAddrForm((v) => !v)}
            className="px-3 py-1.5 rounded-xl bg-indigo-50 text-indigo-700 text-xs font-semibold hover:bg-indigo-100 inline-flex items-center gap-1"
          >
            <Plus className="w-3.5 h-3.5" />
            Add Address
          </button>
        </div>

        {showAddrForm && (
          <form onSubmit={handleAddAddress} className="p-4 rounded-xl bg-slate-50 border border-slate-200 grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
            <input
              type="text"
              required
              placeholder="Label (Home/Work)"
              value={newAddr.label}
              onChange={(e) => setNewAddr({ ...newAddr, label: e.target.value })}
              className="px-3 py-2 border border-slate-300 rounded-xl bg-white"
            />
            <input
              type="text"
              required
              placeholder="Recipient Name"
              value={newAddr.recipient_name}
              onChange={(e) => setNewAddr({ ...newAddr, recipient_name: e.target.value })}
              className="px-3 py-2 border border-slate-300 rounded-xl bg-white"
            />
            <input
              type="text"
              required
              placeholder="Phone"
              value={newAddr.phone}
              onChange={(e) => setNewAddr({ ...newAddr, phone: e.target.value })}
              className="px-3 py-2 border border-slate-300 rounded-xl bg-white"
            />
            <input
              type="text"
              required
              placeholder="Address Line 1"
              value={newAddr.line1}
              onChange={(e) => setNewAddr({ ...newAddr, line1: e.target.value })}
              className="sm:col-span-3 px-3 py-2 border border-slate-300 rounded-xl bg-white"
            />
            <input
              type="text"
              required
              placeholder="City"
              value={newAddr.city}
              onChange={(e) => setNewAddr({ ...newAddr, city: e.target.value })}
              className="px-3 py-2 border border-slate-300 rounded-xl bg-white"
            />
            <input
              type="text"
              required
              placeholder="State"
              value={newAddr.state}
              onChange={(e) => setNewAddr({ ...newAddr, state: e.target.value })}
              className="px-3 py-2 border border-slate-300 rounded-xl bg-white"
            />
            <input
              type="text"
              required
              placeholder="Postal Code"
              value={newAddr.postal_code}
              onChange={(e) => setNewAddr({ ...newAddr, postal_code: e.target.value })}
              className="px-3 py-2 border border-slate-300 rounded-xl bg-white"
            />
            <div className="sm:col-span-3 flex items-center justify-between">
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={newAddr.is_default}
                  onChange={(e) => setNewAddr({ ...newAddr, is_default: e.target.checked })}
                />
                Set as default address
              </label>
              <button
                type="submit"
                className="px-4 py-2 rounded-xl bg-indigo-600 text-white font-semibold hover:bg-indigo-700"
              >
                Save Address
              </button>
            </div>
          </form>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
          {addresses.map((a) => (
            <div key={a.id} className="p-4 rounded-xl border border-slate-200 bg-slate-50/50 space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-bold text-slate-900">
                  {a.label} {a.is_default && <span className="text-indigo-600">(Default)</span>}
                </span>
                <button
                  type="button"
                  onClick={() => handleDeleteAddress(a.id)}
                  className="text-slate-400 hover:text-rose-600"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
              <p className="font-medium text-slate-800">{a.recipient_name}</p>
              <p className="text-slate-600">{a.line1}</p>
              <p className="text-slate-600">
                {a.city}, {a.state} - {a.postal_code}
              </p>
              <p className="text-slate-500">{a.phone}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
