"use client";

import { useState, useEffect } from "react";
import { fetchCustomerHistory, EvaluationReport } from "@/lib/api";
import { Search, History, Award, BarChart2, X, Lock, ShieldAlert, Sparkles, CheckCircle2, Mic2 } from "lucide-react";

export default function HistoryPage() {
  const [searchFilter, setSearchFilter] = useState("");
  const [evaluations, setEvaluations] = useState<EvaluationReport[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedCall, setSelectedCall] = useState<EvaluationReport | null>(null);
  const [statsModalCall, setStatsModalCall] = useState<EvaluationReport | null>(null);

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
            Search customer interaction records with fuzzy query matching. Filter by Customer Names, Agent Names ("Alex"), Status Tags ("Partially Resolved"), Judge Modes ("Dual Judge"), or Score Thresholds ("above 80%").
          </p>
        </div>

        <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-3 max-w-2xl">
          <div className="relative flex-1">
            <Search className="w-5 h-5 absolute left-4 top-3.5 text-slate-400" />
            <input
              type="text"
              value={searchFilter}
              onChange={(e) => setSearchFilter(e.target.value)}
              placeholder="Search e.g. Alex, Customer A, Dual Judge, Partially Resolved, above 80%..."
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
          No customer call records match your search criteria. Try searching for "Alex", "Customer A", "Dual Judge", "Partially Resolved", or "above 50%".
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
                    className={`p-4 rounded-2xl cursor-pointer transition-all border space-y-3 ${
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

                    <div className="flex items-center justify-between pt-2 border-t border-slate-200/60">
                      <span className="text-[10px] font-extrabold uppercase px-2 py-0.5 rounded bg-sky-100 text-sky-800">
                        {ev.resolution_status}
                      </span>

                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          setStatsModalCall(ev);
                        }}
                        className="px-2.5 py-1 rounded-lg bg-slate-900 hover:bg-sky-700 text-white text-[11px] font-bold flex items-center space-x-1 transition-all cursor-pointer shadow-sm"
                      >
                        <BarChart2 className="w-3 h-3 text-sky-400" />
                        <span>View Call Stats</span>
                      </button>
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
                      Customer: <strong>{selectedCall.customer_name}</strong> ({selectedCall.customer_id}) | Agent: <strong>{selectedCall.agent_name}</strong>
                    </p>
                  </div>
                  <div className="flex items-center space-x-3">
                    <button
                      onClick={() => setStatsModalCall(selectedCall)}
                      className="px-3.5 py-1.5 rounded-xl bg-slate-900 text-sky-400 font-extrabold text-xs flex items-center space-x-1.5 hover:bg-slate-800 transition-all cursor-pointer shadow-md"
                    >
                      <BarChart2 className="w-4 h-4" />
                      <span>Call Analytics Stats</span>
                    </button>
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
                    <h3 className="text-sm font-bold text-slate-900">Role-Tagged Call Transcript ({selectedCall.transcript.length} Turns)</h3>
                    <div className="space-y-2.5 max-h-[380px] overflow-y-auto p-4 bg-slate-50 rounded-2xl border border-slate-200 text-xs font-mono">
                      {selectedCall.transcript.map((t, idx) => (
                        <div key={idx} className="p-2.5 rounded-xl bg-white border border-slate-200/80 space-y-1 shadow-sm">
                          <span className={t.role === "agent" ? "font-bold text-sky-600" : "font-bold text-emerald-600"}>
                            {t.role.toUpperCase()} [Turn #{t.turn_index}]:
                          </span>{" "}
                          <span className="text-slate-800 leading-relaxed">{t.text}</span>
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

      {/* Call Specific Stats Modal */}
      {statsModalCall && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4 animate-fadeIn">
          <div className="bg-white rounded-3xl max-w-2xl w-full p-6 sm:p-8 space-y-6 shadow-2xl border border-slate-200 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-slate-100 pb-4">
              <div className="flex items-center space-x-3">
                <div className="w-10 h-10 rounded-2xl bg-sky-100 flex items-center justify-center text-sky-600">
                  <BarChart2 className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-xl font-black text-slate-900">Call Performance Analytics</h3>
                  <p className="text-xs text-slate-500">Call #{statsModalCall.conversation_id} | Agent: {statsModalCall.agent_name}</p>
                </div>
              </div>
              <button
                onClick={() => setStatsModalCall(null)}
                className="p-2 rounded-xl text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors cursor-pointer"
              >
                <X className="w-6 h-6" />
              </button>
            </div>

            {/* Quick KPI Grid */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div className="p-3.5 rounded-2xl bg-slate-50 border border-slate-200/80">
                <div className="text-[10px] uppercase font-bold text-slate-400">Overall Score</div>
                <div className="text-xl font-black text-sky-600">{statsModalCall.overall_score} / 100</div>
              </div>
              <div className="p-3.5 rounded-2xl bg-slate-50 border border-slate-200/80">
                <div className="text-[10px] uppercase font-bold text-slate-400">Resolution</div>
                <div className="text-xs font-black text-emerald-600 mt-1">{statsModalCall.resolution_status}</div>
              </div>
              <div className="p-3.5 rounded-2xl bg-slate-50 border border-slate-200/80">
                <div className="text-[10px] uppercase font-bold text-slate-400">PII Entities Masked</div>
                <div className="text-xl font-black text-indigo-600">{statsModalCall.redaction_log.length}</div>
              </div>
              <div className="p-3.5 rounded-2xl bg-slate-50 border border-slate-200/80">
                <div className="text-[10px] uppercase font-bold text-slate-400">Flagged Issues</div>
                <div className="text-xl font-black text-amber-600">{statsModalCall.flagged_issues.length}</div>
              </div>
            </div>

            {/* STT Model Performance Banner */}
            {statsModalCall.stt_stats && statsModalCall.stt_stats.model_name && (
              <div className="p-4 rounded-2xl bg-slate-900 text-white space-y-2">
                <div className="text-xs font-bold text-sky-400 uppercase tracking-wider flex items-center space-x-2">
                  <Mic2 className="w-4 h-4" />
                  <span>STT Model Engine: {statsModalCall.stt_stats.model_name}</span>
                </div>
                <div className="grid grid-cols-3 gap-2 pt-1 text-xs">
                  <div>Accuracy: <strong className="text-emerald-400">{statsModalCall.stt_stats.accuracy_score ?? 98.5}%</strong></div>
                  <div>Diarization: <strong className="text-sky-400">{statsModalCall.stt_stats.diarization_confidence ?? 95.0}%</strong></div>
                  <div>Latency: <strong className="text-amber-400">{statsModalCall.stt_stats.rtf_latency ?? 0.04} RTF</strong></div>
                </div>
              </div>
            )}

            {/* 10 Metric Detailed Breakdown */}
            <div className="space-y-3">
              <h4 className="text-xs font-extrabold uppercase tracking-wider text-slate-500">10-Metric Score Breakdown</h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {Object.entries(statsModalCall.metric_scores).map(([k, v]) => (
                  <div key={k} className="p-3 rounded-xl bg-slate-50 border border-slate-200/70 space-y-1.5">
                    <div className="flex justify-between items-center text-xs">
                      <span className="font-bold text-slate-700 capitalize">{k.replace(/_/g, " ")}</span>
                      <span className="font-black text-slate-900">{v} / 100</span>
                    </div>
                    <div className="w-full bg-slate-200 h-1.5 rounded-full overflow-hidden">
                      <div
                        className={`h-full rounded-full ${
                          v >= 80 ? "bg-emerald-500" : (v >= 60 ? "bg-amber-500" : "bg-rose-500")
                        }`}
                        style={{ width: `${v}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Judge Agreement Details */}
            {statsModalCall.judge_agreement && (
              <div className="p-4 rounded-2xl bg-slate-900 text-white space-y-2">
                <div className="text-xs font-bold text-sky-400 uppercase tracking-wider flex items-center space-x-2">
                  <Award className="w-4 h-4" />
                  <span>Judge Architecture: {getJudgeTag(statsModalCall)}</span>
                </div>
                <div className="text-xs text-slate-300">
                  Primary LLM: <strong className="text-white">Groq Llama-3.3</strong>
                  {statsModalCall.judge_agreement.secondary_judge && <span> | Secondary: <strong className="text-white">Gemini Flash</strong></span>}
                  {statsModalCall.judge_agreement.tertiary_judge && <span> | Tertiary: <strong className="text-white">Ollama Llama3</strong></span>}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
