"use client";

import { useState, useEffect } from "react";
import { fetchCustomerHistory, EvaluationReport } from "@/lib/api";
import { Search, History, User, Calendar, Phone, Award } from "lucide-react";

export default function HistoryPage() {
  const [searchFilter, setSearchFilter] = useState("");
  const [evaluations, setEvaluations] = useState<EvaluationReport[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedCall, setSelectedCall] = useState<EvaluationReport | null>(null);

  const loadData = async (query?: string) => {
    setLoading(true);
    const data = await fetchCustomerHistory(query);
    setEvaluations(data);
    setLoading(false);
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    loadData(searchFilter);
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="bg-slate-900 text-white rounded-2xl p-6 sm:p-8 shadow-xl">
        <h1 className="text-3xl font-extrabold tracking-tight">👤 Customer Call History Inspector</h1>
        <p className="text-slate-300 mt-2 max-w-3xl text-sm">
          Search customer profiles, inspect historical evaluation scores, and track interaction resolution call-by-call.
        </p>

        <form onSubmit={handleSearch} className="mt-6 flex flex-col sm:flex-row gap-3 max-w-2xl">
          <div className="relative flex-1">
            <Search className="w-5 h-5 absolute left-3.5 top-3.5 text-slate-400" />
            <input
              type="text"
              value={searchFilter}
              onChange={(e) => setSearchFilter(e.target.value)}
              placeholder="Search by Customer ID, Phone, Name, or Order ID..."
              className="w-full pl-11 pr-4 py-3 rounded-xl bg-slate-800 border border-slate-700 text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-sky-500 text-sm"
            />
          </div>
          <button
            type="submit"
            className="px-6 py-3 rounded-xl bg-sky-600 hover:bg-sky-500 font-bold text-sm shadow-md transition-all"
          >
            Search Customer History
          </button>
        </form>
      </div>

      {/* Content */}
      {loading ? (
        <div className="text-center py-12 text-slate-500">Loading call history from database...</div>
      ) : evaluations.length === 0 ? (
        <div className="text-center py-12 bg-white rounded-2xl border border-slate-200 text-slate-500">
          No customer call records found.
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* List Table */}
          <div className="lg:col-span-2 bg-white rounded-2xl p-6 shadow-sm border border-slate-200 space-y-4">
            <h2 className="text-lg font-bold text-slate-800">Stored Call Evaluations ({evaluations.length})</h2>

            <div className="divide-y divide-slate-100 max-h-[600px] overflow-y-auto">
              {evaluations.map((ev) => (
                <div
                  key={ev.conversation_id}
                  onClick={() => setSelectedCall(ev)}
                  className={`p-4 rounded-xl cursor-pointer transition-colors space-y-2 ${
                    selectedCall?.conversation_id === ev.conversation_id
                      ? "bg-sky-50 border border-sky-200"
                      : "hover:bg-slate-50"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-slate-900 text-sm">Call #{ev.conversation_id}</span>
                    <span className={`px-2.5 py-1 rounded-full text-xs font-bold text-white ${
                      ev.overall_score >= 80 ? "bg-emerald-600" : (ev.overall_score >= 60 ? "bg-amber-500" : "bg-rose-600")
                    }`}>
                      {ev.overall_score} / 100
                    </span>
                  </div>

                  <div className="text-xs text-slate-500 flex flex-wrap gap-4">
                    <span>👤 Customer: <strong>{ev.customer_name || "Valued Customer"}</strong> ({ev.customer_id})</span>
                    <span>👨‍💼 Agent: <strong>{ev.agent_name || "Agent"}</strong></span>
                    {ev.created_at && <span>📅 {new Date(ev.created_at).toLocaleString()}</span>}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Detailed Call Inspector */}
          <div className="bg-white rounded-2xl p-6 shadow-sm border border-slate-200 space-y-4">
            <h2 className="text-lg font-bold text-slate-800 border-b border-slate-100 pb-3">Call Inspection Details</h2>
            {selectedCall ? (
              <div className="space-y-4 text-xs text-slate-700">
                <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
                  <div className="font-bold text-slate-900 text-sm">Call #{selectedCall.conversation_id}</div>
                  <div>Status: <span className="font-bold text-sky-700">{selectedCall.resolution_status}</span></div>
                  <div>Score: <span className="font-bold text-emerald-700">{selectedCall.overall_score} / 100</span></div>
                </div>

                <div>
                  <div className="font-bold text-slate-900 mb-1">LLM Judge Verdict</div>
                  <div className="p-3 bg-slate-50 rounded-xl border border-slate-200 text-slate-600 leading-relaxed">
                    {selectedCall.final_verdict}
                  </div>
                </div>

                {selectedCall.transcript && (
                  <div>
                    <div className="font-bold text-slate-900 mb-1">Transcript Snippet</div>
                    <div className="p-3 bg-slate-900 text-slate-200 rounded-xl max-h-60 overflow-y-auto space-y-2 font-mono text-xs">
                      {selectedCall.transcript.map((t, idx) => (
                        <div key={idx}>
                          <span className={t.role === "agent" ? "text-sky-400" : "text-emerald-400"}>
                            {t.role.toUpperCase()}:
                          </span>{" "}
                          {t.text}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="text-center py-12 text-slate-400">Select a call from the list to inspect details.</div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
