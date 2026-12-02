import React, { useEffect, useState } from "react";
import { CheckCircle2, Database, Server } from "lucide-react";
import { apiRequest } from "../api/client";
import { useApp } from "../context/AppContext";

export function HomePlaceholder() {
  const { t } = useApp();
  const [health, setHealth] = useState(null);
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([apiRequest("/health"), apiRequest("/api/v1/system/schema-summary")])
      .then(([h, s]) => {
        setHealth(h);
        setSummary(s);
      })
      .catch((err) => setError(err.message));
  }, []);

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <h2 className="text-2xl font-semibold text-slate-900">{t.greeting}</h2>
        <p className="text-sm text-slate-600 mt-1">
          Phase 1 skeleton ready. Backend FastAPI + SQLite D1–D6 schema and React + Tailwind shell are wired.
        </p>

        <div className="mt-4 flex items-center gap-3 text-sm">
          <Server className="w-4 h-4 text-indigo-600" />
          <span className="font-medium">{t.backendStatus}:</span>
          {health ? (
            <span className="inline-flex items-center gap-1 text-emerald-700 bg-emerald-50 px-2.5 py-0.5 rounded-full font-medium">
              <CheckCircle2 className="w-4 h-4" />
              {health.status.toUpperCase()} ({health.environment})
            </span>
          ) : error ? (
            <span className="text-rose-600">Offline ({error})</span>
          ) : (
            <span className="text-slate-500">Checking...</span>
          )}
        </div>
      </div>

      {summary && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
          <div className="flex items-center gap-2 mb-4">
            <Database className="w-5 h-5 text-indigo-600" />
            <h3 className="text-lg font-semibold text-slate-900">
              {t.dataStoresTitle} ({summary.total_tables} tables)
            </h3>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {Object.entries(summary.data_stores).map(([storeName, tables]) => (
              <div key={storeName} className="rounded-lg border border-slate-200 p-4 bg-slate-50">
                <h4 className="font-semibold text-sm text-indigo-700 mb-2">{storeName}</h4>
                <ul className="space-y-1 text-xs text-slate-700">
                  {Object.entries(tables).map(([table, count]) => (
                    <li key={table} className="flex justify-between">
                      <span className="font-mono">{table}</span>
                      <span className="font-semibold">{count}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
