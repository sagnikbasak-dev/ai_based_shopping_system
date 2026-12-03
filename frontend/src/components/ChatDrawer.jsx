import React, { useState } from "react";
import { AlertCircle, Bot, ExternalLink, MessageCircle, Send, X } from "lucide-react";
import { api } from "../api/client";
import { useApp } from "../context/AppContext";

export function ChatDrawer() {
  const { language, navigate, t, showToast, user } = useApp();
  const [open, setOpen] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [simulateTimeout, setSimulateTimeout] = useState(false);
  const [escalated, setEscalated] = useState(false);

  const ensureSession = async () => {
    if (sessionId) return sessionId;
    const sess = await api.createChatSession({
      title: "ShopAI Assistant",
      language,
    });
    setSessionId(sess.id);
    return sess.id;
  };

  const sendMessage = async (textOverride = null) => {
    const text = (textOverride ?? input).trim();
    if (!text || loading) return;
    setInput("");
    setLoading(true);
    try {
      const sid = await ensureSession();
      const res = await api.sendChatMessage(sid, {
        content: text,
        language,
        simulate_timeout: simulateTimeout,
      });
      setMessages((prev) => [...prev, res.user_message, res.assistant_message]);
      setEscalated(res.escalated_to_human);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  };

  const handleLinkClick = async (productId, url) => {
    if (user && user.personalization_consent) {
      api.recordInteraction({ product_id: productId, event_type: "chat_recommend_click" }).catch(() => {});
    }
    navigate(url);
    setOpen(false);
  };

  return (
    <>
      {/* Floating Chat Button */}
      {!open && (
        <button
          type="button"
          onClick={() => setOpen(true)}
          aria-label="Open AI Shopping Assistant"
          className="fixed bottom-5 right-5 z-40 flex items-center gap-2 px-4 py-3 rounded-full bg-indigo-600 text-white shadow-lg hover:bg-indigo-700 transition"
        >
          <MessageCircle className="w-5 h-5" />
          <span className="text-sm font-semibold hidden sm:inline">{t.aiAssistant}</span>
        </button>
      )}

      {/* Slide-over Drawer */}
      {open && (
        <div className="fixed bottom-4 right-4 z-50 w-[calc(100vw-2rem)] sm:w-96 h-[540px] max-h-[82vh] bg-white rounded-2xl shadow-2xl border border-slate-200 flex flex-col overflow-hidden">
          <div className="px-4 py-3 bg-indigo-600 text-white flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Bot className="w-5 h-5" />
              <div>
                <h3 className="text-sm font-bold leading-tight">{t.aiAssistant}</h3>
                <p className="text-[11px] text-indigo-100">Language: {language.toUpperCase()}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setOpen(false)}
              className="p-1 rounded-lg hover:bg-indigo-500 transition"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {escalated && (
            <div className="px-3 py-2 bg-amber-50 border-b border-amber-200 text-[11px] text-amber-800 flex items-center gap-1.5">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>Human Support notified (support@shopai.local)</span>
            </div>
          )}

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-3 space-y-3 bg-slate-50">
            {messages.length === 0 && (
              <div className="space-y-2">
                <div className="bg-white p-3 rounded-xl border border-slate-200 text-xs text-slate-700">
                  Hi! Ask me to recommend products within a budget, compare items, or help with order tracking & returns.
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {[
                    "Suggest headphones under 5000",
                    "Compare 1 and 2",
                    "How do returns work?",
                    "Track my order",
                  ].map((prompt) => (
                    <button
                      key={prompt}
                      type="button"
                      onClick={() => sendMessage(prompt)}
                      className="text-[11px] px-2.5 py-1 rounded-full bg-indigo-50 text-indigo-700 hover:bg-indigo-100 border border-indigo-200"
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((m) => (
              <div
                key={m.id}
                className={`flex flex-col ${m.sender === "user" ? "items-end" : "items-start"}`}
              >
                <div
                  className={`max-w-[85%] px-3 py-2 rounded-2xl text-xs whitespace-pre-line ${
                    m.sender === "user"
                      ? "bg-indigo-600 text-white rounded-br-none"
                      : "bg-white border border-slate-200 text-slate-800 rounded-bl-none"
                  }`}
                >
                  {m.content}
                </div>

                {m.suggested_products && m.suggested_products.length > 0 && (
                  <div className="mt-1.5 w-[85%] space-y-1.5">
                    {m.suggested_products.map((sp) => (
                      <button
                        key={sp.id}
                        type="button"
                        onClick={() => handleLinkClick(sp.id, sp.url)}
                        className="w-full p-2 rounded-xl bg-white border border-slate-200 hover:border-indigo-400 flex items-center justify-between gap-2 text-left shadow-xs"
                      >
                        <div className="min-w-0">
                          <p className="text-xs font-semibold text-slate-900 truncate">{sp.title}</p>
                          <p className="text-[11px] text-indigo-600 font-bold">
                            ₹{sp.price.toLocaleString("en-IN")}
                          </p>
                        </div>
                        <ExternalLink className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}

            {loading && <div className="text-xs text-slate-400 italic">Thinking...</div>}
          </div>

          {/* Footer Input */}
          <div className="p-3 bg-white border-t border-slate-200 space-y-2">
            <label className="flex items-center gap-1.5 text-[11px] text-slate-500 cursor-pointer">
              <input
                type="checkbox"
                checked={simulateTimeout}
                onChange={(e) => setSimulateTimeout(e.target.checked)}
              />
              Simulate AI timeout fallback
            </label>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                sendMessage();
              }}
              className="flex gap-2"
            >
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={t.askAssistantPlaceholder}
                className="flex-1 px-3 py-2 text-xs border border-slate-300 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:outline-none"
              />
              <button
                type="submit"
                disabled={loading || !input.trim()}
                className="p-2 rounded-xl bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-50"
              >
                <Send className="w-4 h-4" />
              </button>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
