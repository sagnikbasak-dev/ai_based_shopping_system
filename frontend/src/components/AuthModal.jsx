import React, { useState } from "react";
import { CheckCircle2, KeyRound, ShieldCheck, X } from "lucide-react";
import { api } from "../api/client";
import { useApp } from "../context/AppContext";

export function AuthModal() {
  const { authModalOpen, setAuthModalOpen, handleAuthSuccess, showToast } = useApp();
  const [tab, setTab] = useState("login"); // login | register | otp
  const [loginMode, setLoginMode] = useState("password"); // password | otp
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [otpCode, setOtpCode] = useState("");
  const [simulatedOtp, setSimulatedOtp] = useState("");

  // Registration state
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [regPassword, setRegPassword] = useState("");
  const [regRole, setRegRole] = useState("customer");
  const [storeName, setStoreName] = useState("");
  const [consent, setConsent] = useState(true);
  const [lang, setLang] = useState("en");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  if (!authModalOpen) return null;

  const quickDemoLogin = async (demoEmail) => {
    setLoading(true);
    setError("");
    try {
      const res = await api.login({ identifier: demoEmail, password: "Demo@1234" });
      await handleAuthSuccess(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const submitLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const payload =
        loginMode === "password"
          ? { identifier, password }
          : { identifier, otp_code: otpCode };
      const res = await api.login(payload);
      await handleAuthSuccess(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRequestLoginOtp = async () => {
    if (!identifier.trim()) {
      setError("Enter your email or phone number first");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const res = await api.requestOtp({ identifier, purpose: "login" });
      setSimulatedOtp(res.simulated_otp);
      setOtpCode(res.simulated_otp);
      showToast(`Simulated OTP: ${res.simulated_otp}`, "info");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const submitRegister = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await api.register({
        full_name: fullName,
        email,
        phone: phone || null,
        password: regPassword,
        role: regRole,
        store_name: regRole === "seller" ? storeName || null : null,
        preferred_language: lang,
        personalization_consent: consent,
      });
      setIdentifier(email);
      setSimulatedOtp(res.simulated_otp);
      setOtpCode(res.simulated_otp);
      setTab("verify");
      showToast("Account created! Verify the simulated OTP to sign in.", "success");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const submitVerifyOtp = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await api.verifyOtp({
        identifier,
        otp_code: otpCode,
        purpose: "register",
      });
      await handleAuthSuccess(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-md w-full shadow-2xl border border-slate-200 overflow-hidden">
        <div className="px-6 py-4 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-indigo-600" />
            <h2 className="font-bold text-slate-900">ShopAI Account</h2>
          </div>
          <button
            type="button"
            onClick={() => setAuthModalOpen(false)}
            className="p-1 text-slate-400 hover:text-slate-600 rounded-lg"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 space-y-4">
          {/* Tabs */}
          <div className="grid grid-cols-2 gap-2 bg-slate-100 p-1 rounded-xl">
            <button
              type="button"
              onClick={() => {
                setTab("login");
                setError("");
              }}
              className={`py-2 text-xs font-semibold rounded-lg transition ${
                tab === "login" ? "bg-white text-indigo-700 shadow-sm" : "text-slate-600"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setTab("register");
                setError("");
              }}
              className={`py-2 text-xs font-semibold rounded-lg transition ${
                tab === "register" || tab === "verify" ? "bg-white text-indigo-700 shadow-sm" : "text-slate-600"
              }`}
            >
              Create Account
            </button>
          </div>

          {error && (
            <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700">
              {error}
            </div>
          )}

          {simulatedOtp && (
            <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 flex items-center gap-2">
              <KeyRound className="w-4 h-4 shrink-0" />
              <span>
                Simulated OTP: <strong className="font-mono">{simulatedOtp}</strong>
              </span>
            </div>
          )}

          {tab === "login" && (
            <>
              <form onSubmit={submitLogin} className="space-y-3">
                <div className="flex gap-3 text-xs">
                  <label className="flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="radio"
                      checked={loginMode === "password"}
                      onChange={() => setLoginMode("password")}
                    />
                    Password
                  </label>
                  <label className="flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="radio"
                      checked={loginMode === "otp"}
                      onChange={() => setLoginMode("otp")}
                    />
                    OTP Sign-In
                  </label>
                </div>

                <input
                  type="text"
                  required
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder="Email or Phone (e.g. sagnik@example.com)"
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:outline-none"
                />

                {loginMode === "password" ? (
                  <input
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Password"
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:outline-none"
                  />
                ) : (
                  <div className="flex gap-2">
                    <input
                      type="text"
                      required
                      value={otpCode}
                      onChange={(e) => setOtpCode(e.target.value)}
                      placeholder="6-digit OTP"
                      className="flex-1 px-3 py-2 text-sm border border-slate-300 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:outline-none"
                    />
                    <button
                      type="button"
                      onClick={handleRequestLoginOtp}
                      disabled={loading}
                      className="px-3 py-2 text-xs font-semibold bg-slate-100 hover:bg-slate-200 rounded-xl text-slate-700"
                    >
                      Send OTP
                    </button>
                  </div>
                )}

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full py-2.5 bg-indigo-600 text-white text-sm font-semibold rounded-xl hover:bg-indigo-700 transition disabled:opacity-50"
                >
                  {loading ? "Signing in..." : "Sign In"}
                </button>
              </form>

              <div className="pt-3 border-t border-slate-200 space-y-2.5">
                <p className="text-[11px] font-medium text-slate-500">
                  Quick Demo Sign-In (Password: <span className="font-mono">Demo@1234</span>):
                </p>
                <div className="grid grid-cols-1 gap-1.5 max-h-44 overflow-y-auto pr-0.5">
                  <button
                    type="button"
                    onClick={() => quickDemoLogin("sagnik@example.com")}
                    className="text-left px-3 py-2 rounded-lg border border-slate-200 hover:bg-indigo-50 text-xs flex justify-between items-center"
                  >
                    <span>
                      <strong>Sagnik Basak</strong> (Customer · EN · AI ON)
                    </span>
                    <span className="text-indigo-600 font-semibold">Use</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => quickDemoLogin("ananya@example.com")}
                    className="text-left px-3 py-2 rounded-lg border border-slate-200 hover:bg-indigo-50 text-xs flex justify-between items-center"
                  >
                    <span>
                      <strong>Ananya Chatterjee</strong> (Customer · BN · Active Order)
                    </span>
                    <span className="text-indigo-600 font-semibold">Use</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => quickDemoLogin("rahul@example.com")}
                    className="text-left px-3 py-2 rounded-lg border border-slate-200 hover:bg-indigo-50 text-xs flex justify-between items-center"
                  >
                    <span>
                      <strong>Rahul Verma</strong> (Customer · HI · Opted Out)
                    </span>
                    <span className="text-indigo-600 font-semibold">Use</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => quickDemoLogin("seller.tech@example.com")}
                    className="text-left px-3 py-2 rounded-lg border border-emerald-200 bg-emerald-50/40 hover:bg-emerald-50 text-xs flex justify-between items-center"
                  >
                    <span>
                      <strong>Arjun Mehta</strong> (Seller · TechNova Retail)
                    </span>
                    <span className="text-emerald-700 font-semibold">Seller</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => quickDemoLogin("seller.lifestyle@example.com")}
                    className="text-left px-3 py-2 rounded-lg border border-emerald-200 bg-emerald-50/40 hover:bg-emerald-50 text-xs flex justify-between items-center"
                  >
                    <span>
                      <strong>Priya Nair</strong> (Seller · BazaarFresh &amp; Styles)
                    </span>
                    <span className="text-emerald-700 font-semibold">Seller</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => quickDemoLogin("admin@example.com")}
                    className="text-left px-3 py-2 rounded-lg border border-violet-200 bg-violet-50/40 hover:bg-violet-50 text-xs flex justify-between items-center"
                  >
                    <span>
                      <strong>System Administrator</strong> (Admin · Platform Oversight)
                    </span>
                    <span className="text-violet-700 font-semibold">Admin</span>
                  </button>
                </div>
              </div>
            </>
          )}

          {tab === "register" && (
            <form onSubmit={submitRegister} className="space-y-3">
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Full Name"
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
              />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="Email Address"
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
              />
              <input
                type="text"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="Mobile Number (optional)"
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
              />
              <div className="grid grid-cols-2 gap-2 text-xs">
                <button
                  type="button"
                  onClick={() => setRegRole("customer")}
                  className={`py-2 px-3 rounded-xl border font-semibold ${
                    regRole === "customer"
                      ? "border-indigo-600 bg-indigo-50 text-indigo-700"
                      : "border-slate-200 text-slate-600"
                  }`}
                >
                  Customer Account
                </button>
                <button
                  type="button"
                  onClick={() => setRegRole("seller")}
                  className={`py-2 px-3 rounded-xl border font-semibold ${
                    regRole === "seller"
                      ? "border-emerald-600 bg-emerald-50 text-emerald-700"
                      : "border-slate-200 text-slate-600"
                  }`}
                >
                  Seller Account
                </button>
              </div>
              {regRole === "seller" && (
                <input
                  type="text"
                  required
                  value={storeName}
                  onChange={(e) => setStoreName(e.target.value)}
                  placeholder="Store / Business Name"
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
                />
              )}
              <input
                type="password"
                required
                minLength={6}
                value={regPassword}
                onChange={(e) => setRegPassword(e.target.value)}
                placeholder="Password (min 6 chars)"
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
              />
              <div className="flex items-center justify-between text-xs text-slate-700">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={consent}
                    onChange={(e) => setConsent(e.target.checked)}
                  />
                  Allow AI personalization
                </label>
                <select
                  value={lang}
                  onChange={(e) => setLang(e.target.value)}
                  className="border border-slate-300 rounded-lg px-2 py-1"
                >
                  <option value="en">English</option>
                  <option value="hi">Hindi</option>
                  <option value="bn">Bengali</option>
                </select>
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full py-2.5 bg-indigo-600 text-white text-sm font-semibold rounded-xl hover:bg-indigo-700 transition"
              >
                {loading ? "Creating account..." : "Register & Send OTP"}
              </button>
            </form>
          )}

          {tab === "verify" && (
            <form onSubmit={submitVerifyOtp} className="space-y-3">
              <p className="text-xs text-slate-600">
                Enter the 6-digit OTP sent to <strong>{identifier}</strong>:
              </p>
              <input
                type="text"
                required
                value={otpCode}
                onChange={(e) => setOtpCode(e.target.value)}
                placeholder="Enter 6-digit OTP"
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl font-mono"
              />
              <button
                type="submit"
                disabled={loading}
                className="w-full py-2.5 bg-emerald-600 text-white text-sm font-semibold rounded-xl hover:bg-emerald-700 transition flex items-center justify-center gap-1.5"
              >
                <CheckCircle2 className="w-4 h-4" />
                Verify OTP & Sign In
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
