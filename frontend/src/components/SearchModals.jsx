import React, { useState } from "react";
import { Camera, Mic, Sparkles, Upload, X } from "lucide-react";
import { api } from "../api/client";
import { useApp } from "../context/AppContext";

export function VoiceSearchModal() {
  const { voiceModalOpen, setVoiceModalOpen, language, setSearchResults, navigate, showToast } = useApp();
  const [transcript, setTranscript] = useState("");
  const [listening, setListening] = useState(false);
  const [loading, setLoading] = useState(false);

  if (!voiceModalOpen) return null;

  const startBrowserSpeech = () => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      showToast("Browser Speech API unavailable; type or pick a sample phrase below.", "info");
      return;
    }
    const recognition = new SpeechRec();
    recognition.lang = language === "hi" ? "hi-IN" : language === "bn" ? "bn-IN" : "en-IN";
    recognition.interimResults = false;
    setListening(true);
    recognition.onresult = (event) => {
      const text = event.results?.[0]?.[0]?.transcript || "";
      setTranscript(text);
      setListening(false);
    };
    recognition.onerror = () => {
      setListening(false);
      showToast("Microphone input cancelled or unavailable.", "error");
    };
    recognition.onend = () => setListening(false);
    recognition.start();
  };

  const runVoice = async (textOverride = null) => {
    const text = (textOverride ?? transcript).trim();
    if (!text) return;
    setLoading(true);
    try {
      const res = await api.voiceSearch(text, language);
      setSearchResults(res);
      setVoiceModalOpen(false);
      navigate("/");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-md w-full shadow-2xl border border-slate-200 overflow-hidden">
        <div className="px-5 py-4 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Mic className="w-5 h-5 text-indigo-600" />
            <h3 className="font-bold text-slate-900">Voice Search ({language.toUpperCase()})</h3>
          </div>
          <button
            type="button"
            onClick={() => setVoiceModalOpen(false)}
            className="p-1 text-slate-400 hover:text-slate-600"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-5 space-y-4">
          <div className="flex flex-col items-center py-3">
            <button
              type="button"
              onClick={startBrowserSpeech}
              className={`w-16 h-16 rounded-full flex items-center justify-center transition shadow-md ${
                listening
                  ? "bg-rose-500 text-white animate-pulse"
                  : "bg-indigo-600 text-white hover:bg-indigo-700"
              }`}
            >
              <Mic className="w-7 h-7" />
            </button>
            <p className="text-xs text-slate-500 mt-2">
              {listening ? "Listening..." : "Click mic to speak, or type/select a voice query"}
            </p>
          </div>

          <div className="flex gap-2">
            <input
              type="text"
              value={transcript}
              onChange={(e) => setTranscript(e.target.value)}
              placeholder="Voice transcript..."
              className="flex-1 px-3 py-2 text-sm border border-slate-300 rounded-xl"
            />
            <button
              type="button"
              onClick={() => runVoice()}
              disabled={loading || !transcript.trim()}
              className="px-4 py-2 bg-indigo-600 text-white text-xs font-semibold rounded-xl hover:bg-indigo-700 disabled:opacity-50"
            >
              Search
            </button>
          </div>

          <div>
            <p className="text-[11px] font-medium text-slate-500 mb-1.5">Try sample EN/HI/BN voice queries:</p>
            <div className="flex flex-wrap gap-1.5">
              {[
                "wireless headphones under 5000",
                "সস্তা হেডফোন under 5000",
                "दार्जिलिंग चाय",
                "software engineering book",
              ].map((sample) => (
                <button
                  key={sample}
                  type="button"
                  onClick={() => {
                    setTranscript(sample);
                    runVoice(sample);
                  }}
                  className="text-xs px-2.5 py-1 rounded-full bg-slate-100 hover:bg-indigo-50 text-slate-700 hover:text-indigo-700 border border-slate-200"
                >
                  {sample}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export function ImageSearchModal() {
  const { imageModalOpen, setImageModalOpen, setSearchResults, navigate, showToast } = useApp();
  const [file, setFile] = useState(null);
  const [hintTags, setHintTags] = useState("");
  const [loading, setLoading] = useState(false);

  if (!imageModalOpen) return null;

  const submitImageSearch = async (e) => {
    e.preventDefault();
    if (!file) {
      showToast("Please select a JPG, PNG, or WEBP product image", "error");
      return;
    }
    setLoading(true);
    try {
      const res = await api.imageSearch(file, hintTags);
      setSearchResults(res);
      setImageModalOpen(false);
      navigate("/");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  };

  const runDemoVisualPreset = async (presetName, tags) => {
    setLoading(true);
    try {
      // Create a small valid PNG blob in-memory for instant visual search demo
      const blob = new Blob([new Uint8Array([137, 80, 78, 71, 13, 10, 26, 10])], { type: "image/png" });
      const demoFile = new File([blob], `${presetName}.png`, { type: "image/png" });
      const res = await api.imageSearch(demoFile, tags);
      setSearchResults(res);
      setImageModalOpen(false);
      navigate("/");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-md w-full shadow-2xl border border-slate-200 overflow-hidden">
        <div className="px-5 py-4 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Camera className="w-5 h-5 text-indigo-600" />
            <h3 className="font-bold text-slate-900">Visual Image Search</h3>
          </div>
          <button
            type="button"
            onClick={() => setImageModalOpen(false)}
            className="p-1 text-slate-400 hover:text-slate-600"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={submitImageSearch} className="p-5 space-y-4">
          <label className="block border-2 border-dashed border-slate-300 rounded-xl p-6 text-center cursor-pointer hover:border-indigo-400 hover:bg-indigo-50/30 transition">
            <Upload className="w-7 h-7 text-indigo-600 mx-auto mb-2" />
            <span className="text-sm font-medium text-slate-700 block">
              {file ? file.name : "Upload a product photo (JPG, PNG, WEBP)"}
            </span>
            <input
              type="file"
              accept=".jpg,.jpeg,.png,.webp,image/*"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="hidden"
            />
          </label>

          <input
            type="text"
            value={hintTags}
            onChange={(e) => setHintTags(e.target.value)}
            placeholder="Optional visual tags (e.g. wireless, headphones, saree)"
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
          />

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 bg-indigo-600 text-white text-sm font-semibold rounded-xl hover:bg-indigo-700 disabled:opacity-50"
          >
            {loading ? "Matching visual features..." : "Find Visually Similar Products"}
          </button>

          <div className="pt-3 border-t border-slate-200">
            <p className="text-[11px] font-medium text-slate-500 mb-1.5 flex items-center gap-1">
              <Sparkles className="w-3.5 h-3.5 text-indigo-500" /> Quick Visual Presets:
            </p>
            <div className="flex flex-wrap gap-1.5">
              <button
                type="button"
                onClick={() => runDemoVisualPreset("wireless_headphones", "headphones, audio")}
                className="text-xs px-2.5 py-1 rounded-full bg-slate-100 hover:bg-indigo-50 border border-slate-200"
              >
                Headphones Photo
              </button>
              <button
                type="button"
                onClick={() => runDemoVisualPreset("cotton_saree", "saree, cotton")}
                className="text-xs px-2.5 py-1 rounded-full bg-slate-100 hover:bg-indigo-50 border border-slate-200"
              >
                Cotton Saree Photo
              </button>
              <button
                type="button"
                onClick={() => runDemoVisualPreset("running_shoes", "shoes, sneakers")}
                className="text-xs px-2.5 py-1 rounded-full bg-slate-100 hover:bg-indigo-50 border border-slate-200"
              >
                Sneakers Photo
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}
