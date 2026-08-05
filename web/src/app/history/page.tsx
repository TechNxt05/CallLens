"use client";

import { useState, useEffect } from "react";
import { fetchCustomerHistory, EvaluationReport } from "@/lib/api";
import { Search, History, ShieldCheck, Award } from "lucide-react";

export default function HistoryPage() {
  const [searchFilter, setSearchFilter] = useState("");
  const [evaluations, setEvaluations] = useState<EvaluationReport[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedCall, setSelectedCall] = useState<EvaluationReport | null>(null);

  const loadData = async (query?: string) => {
    setLoading(true);
    const data = await fetchCustomerHistory(undefined, query);
    setEvaluations(data);
    if (data.length > 0) setSelectedCall(data[0]);
    else setSelectedCall(null);
    setLoading(false);
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    loadData(searchFilter);
  };

  const avgScore = evaluations.length
    ? Math.round(evaluations.reduce((acc, c) => acc + c.overall_score, 0) / evaluations.length)
    : 0;

  const uniqueCustomers = new Set(evaluations.map((c) => c.customer_id)).size;

  const getJudgeTag = (ev: EvaluationReport) => {
    const mode = ev.judge_agreement?.eval_mode;
    if (mode === "triple_judge") return "Triple Judge Consensus";
    if (mode === "dual_judge") return "Dual Judge (Groq + Gemini)";
    return "Single Judge (Groq)";
  };

  return (
    <div className="space-y-8">
      {/* Header Banner */}
      <div className="bg-slate-900 text-white rounded-3xl p-6 sm:p-10 shadow-xl border border-slate-800 space-y-6">
        <div>
          <h1 className="text-3xl font-black tracking-tight flex items-center space-x-3">
            <History className="w-8 h-8 text-sky-400" />
            <span>Customer Call History Inspector</span>
          </h1>
          <p className="text-slate-300 mt-2 text-sm sm:text-base max-w-3xl">
            Search customer interaction records with fuzzy query matching. Filter by customer names, status tags ("Partially Resolved"), judge modes ("Dual Judge"), or score thresholds ("above 80%").
          </p>
        </div>

        <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-3 max-w-2xl">
          <div className="relative flex-1">
            <Search className="w-5 h-5 absolute left-4 top-3.5 text-slate-400" />
            <input
              type="text"
              value={searchFilter}
              onChange={(e) => setSearchFilter(e.target.value)}
              placeholder="Search e.g. Customer A, Dual Judge, Partially Resolved, above 80%..."
              className="w-full pl-12 pr-4 py-3 rounded-2xl bg-slate-800 border border-slate-700 text-white text-sm focus:outline-none focus:ring-2 focus:ring-sky-500 placeholder-slate-400"
            />
          </div>
          <button
            type="submit"
            className="px-6 py-3 rounded-2xl bg-sky-600 hover:bg-sky-500 font-extrabold text-sm shadow-lg transition-all cursor-pointer"
          >
            Search Call Logs
          </button>
        </form>

        {/* Top Summary KPI Cards */}
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 pt-4 border-t border-slate-800">
          <div className="p-4 rounded-2xl bg-slate-800/60 border border-slate-700/60">
            <div className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Total Calls Logged</div>
            <div className="text-2xl font-black text-white mt-1">{evaluations.length}</div>
          </div>
          <div className="p-4 rounded-2xl bg-slate-800/60 border border-slate-700/60">
            <div className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Average Quality Score</div>
            <div className="text-2xl font-black text-sky-400 mt-1">{avgScore} / 100</div>
          </div>
          <div className="p-4 rounded-2xl bg-slate-800/60 border border-slate-700/60 col-span-2 sm:col-span-1">
            <div className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Unique Customer Profiles</div>
            <div className="text-2xl font-black text-emerald-400 mt-1">{uniqueCustomers}</div>
          </div>
        </div>
      </div>

      {/* Main Master-Detail Inspector */}
      {loading ? (
        <div className="text-center py-16 text-slate-500 font-semibold">Loading call history database...</div>
      ) : evaluations.length === 0 ? (
        <div className="text-center py-16 bg-white rounded-3xl border border-slate-200 text-slate-500 font-medium">
          No customer call records match your search criteria. Try searching for "Customer A", "Dual Judge", "Partially Resolved", or "above 50%".
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Call Cards Master List */}
          <div className="lg:col-span-1 bg-white rounded-3xl p-6 shadow-sm border border-slate-200/80 space-y-4">
            <h2 className="text-base font-bold text-slate-900">Interaction Log ({evaluations.length})</h2>

            <div className="space-y-3 max-h-[650px] overflow-y-auto pr-1">
              {evaluations.map((ev) => {
                const isSelected = selectedCall?.conversation_id === ev.conversation_id;
                const judgeTag = getJudgeTag(ev);
                return (
                  <div
                    key={ev.conversation_id}
                    onClick={() => setSelectedCall(ev)}
                    className={`p-4 rounded-2xl cursor-pointer transition-all border space-y-2 ${
                      isSelected
                        ? "bg-sky-50 border-sky-300 ring-2 ring-sky-500/20 shadow-md"
                        : "bg-slate-50/60 border-slate-200/80 hover:bg-slate-100/80"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-extrabold text-slate-900 text-sm">#{ev.conversation_id}</span>
                      <span className={`px-2.5 py-1 rounded-full text-xs font-black text-white ${
                        ev.overall_score >= 80 ? "bg-emerald-600" : (ev.overall_score >= 60 ? "bg-amber-500" : "bg-rose-600")
                      }`}>
                        {ev.overall_score} / 100
                      </span>
                    </div>

                    <div className="text-xs text-slate-600 space-y-1">
                      <div>👤 <strong>{ev.customer_name || "Valued Customer"}</strong> ({ev.customer_id})</div>
                      <div>👨‍💼 Agent: <strong>{ev.agent_name || "Agent"}</strong></div>
                    </div>

                    <div className="flex items-center justify-between pt-1 border-t border-slate-200/60">
                      <span className="text-[10px] font-extrabold uppercase px-2 py-0.5 rounded bg-sky-100 text-sky-800">
                        {ev.resolution_status}
                      </span>
                      <span className="text-[10px] font-bold text-slate-500 flex items-center space-x-1">
                        <Award className="w-3 h-3 text-indigo-500" />
                        <span>{judgeTag}</span>
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Call Detail Deep Dive */}
          <div className="lg:col-span-2 bg-white rounded-3xl p-6 sm:p-8 shadow-sm border border-slate-200/80 space-y-6">
            {selectedCall ? (
              <div className="space-y-6">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between border-b border-slate-100 pb-4 gap-4">
                  <div>
                    <h2 className="text-2xl font-black text-slate-900">Call #{selectedCall.conversation_id}</h2>
                    <p className="text-xs text-slate-500 mt-1">
                      Customer: <strong>{selectedCall.customer_name}</strong> ({selectedCall.customer_id}) | Order: <strong>{selectedCall.order_id || "N/A"}</strong>
                    </p>
                  </div>
                  <div className="flex items-center space-x-3">
                    <span className="px-3.5 py-1.5 rounded-xl bg-indigo-50 font-extrabold text-xs text-indigo-700 border border-indigo-200">
                      {getJudgeTag(selectedCall)}
                    </span>
                    <span className="px-3.5 py-1.5 rounded-xl bg-slate-100 font-extrabold text-xs text-sky-700 border border-slate-200">
                      {selectedCall.resolution_status}
                    </span>
                    <span className="px-3.5 py-1.5 rounded-xl bg-emerald-600 font-extrabold text-xs text-white">
                      Score: {selectedCall.overall_score} / 100
                    </span>
                  </div>
                </div>

                <div className="p-5 bg-slate-900 text-white rounded-2xl space-y-2">
                  <div className="text-xs font-bold text-sky-400 uppercase tracking-wider">LLM Judge Summary Verdict</div>
                  <p className="text-sm text-slate-200 leading-relaxed">{selectedCall.final_verdict}</p>
                </div>

                {selectedCall.transcript && (
                  <div className="space-y-3">
                    <h3 className="text-sm font-bold text-slate-900">Call Transcript History</h3>
                    <div className="space-y-2.5 max-h-[380px] overflow-y-auto p-4 bg-slate-50 rounded-2xl border border-slate-200 text-xs font-mono">
                      {selectedCall.transcript.map((t, idx) => (
                        <div key={idx} className="p-2.5 rounded-xl bg-white border border-slate-200/80">
                          <span className={t.role === "agent" ? "font-bold text-sky-600" : "font-bold text-emerald-600"}>
                            {t.role.toUpperCase()} [Turn #{t.turn_index}]:
                          </span>{" "}
                          <span className="text-slate-800">{t.text}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="text-center py-20 text-slate-400">Select a call record from the left list to inspect details.</div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
