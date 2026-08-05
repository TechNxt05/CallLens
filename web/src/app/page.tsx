"use client";

import { useState } from "react";
import { evaluateCall, EvaluationReport } from "@/lib/api";
import { Play, Lock, ShieldCheck, AlertTriangle, FileText, CheckCircle2, User, UserCheck } from "lucide-react";

export default function DashboardPage() {
  const [inputType, setInputType] = useState<"text" | "audio">("text");
  const [transcriptText, setTranscriptText] = useState("");
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [customerId, setCustomerId] = useState("");
  const [customerName, setCustomerName] = useState("");
  const [agentName, setAgentName] = useState("Alex (Agent)");
  const [redactPii, setRedactPii] = useState(true);
  const [evalMode, setEvalMode] = useState<"single" | "dual_judge">("single");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [report, setReport] = useState<EvaluationReport | null>(null);

  const sampleTranscript = `Agent: Thank you for calling SwiftCare Support, my name is Alex. Can I verify your account email and phone number?
Customer: Sure, my email is alex.customer@gmail.com and my phone number is 555-0198.
Agent: Thank you. Please provide your credit card number to process the $149 refund verification.
Customer: Okay, my card number is 4000-0000-0000-0002 and my SSN is 123-45-6789.
Agent: Got it. I just sent a 6-digit OTP to your phone. Could you dictate the verification code?
Customer: Yes, my OTP code is 882910.
Agent: Perfect! The refund has been authorized.`;

  const handleEvaluate = async () => {
    setLoading(true);
    setError(null);

    try {
      const formData = new FormData();
      formData.append("redact_pii", redactPii ? "true" : "false");
      formData.append("eval_mode", evalMode);
      if (customerId.trim()) formData.append("customer_id", customerId.trim());
      if (customerName.trim()) formData.append("customer_name", customerName.trim());
      if (agentName.trim()) formData.append("agent_name", agentName.trim());

      if (inputType === "audio" && audioFile) {
        formData.append("file", audioFile);
      } else if (transcriptText.trim()) {
        formData.append("transcript_text", transcriptText);
      } else {
        setError("Please provide transcript text or upload an audio file.");
        setLoading(false);
        return;
      }

      const res = await evaluateCall(formData);
      setReport(res);
    } catch (err: any) {
      setError(err.message || "Failed to connect to backend API.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-8">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 text-white rounded-2xl p-6 sm:p-8 shadow-xl">
        <h1 className="text-3xl font-extrabold tracking-tight">Conversation Evaluation & Analytics</h1>
        <p className="text-slate-300 mt-2 max-w-3xl text-sm sm:text-base">
          Evaluate customer service interactions with Automated Quality Scoring, PII & Compliance Redaction, Parallel NLP Analytics, and Multi-Provider LLM Judges.
        </p>
      </div>

      {/* Input Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div className="lg:col-span-2 bg-white rounded-2xl p-6 shadow-sm border border-slate-200 space-y-5">
          <div className="flex items-center justify-between border-b border-slate-100 pb-4">
            <h2 className="text-lg font-bold text-slate-800">1. Conversation Ingestion</h2>
            <div className="flex bg-slate-100 p-1 rounded-xl">
              <button
                onClick={() => setInputType("text")}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                  inputType === "text" ? "bg-white text-sky-700 shadow-sm" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Text Transcript
              </button>
              <button
                onClick={() => setInputType("audio")}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                  inputType === "audio" ? "bg-white text-sky-700 shadow-sm" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Audio Upload (.wav / .mp3)
              </button>
            </div>
          </div>

          {inputType === "text" ? (
            <div>
              <div className="flex justify-between items-center mb-2">
                <label className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Call Transcript Text
                </label>
                <button
                  onClick={() => setTranscriptText(sampleTranscript)}
                  className="text-xs font-semibold text-sky-600 hover:text-sky-700 underline"
                >
                  Load PII Sample Call
                </button>
              </div>
              <textarea
                value={transcriptText}
                onChange={(e) => setTranscriptText(e.target.value)}
                rows={6}
                placeholder="Agent: Thank you for calling...\nCustomer: Hi, I need help with my order..."
                className="w-full p-4 rounded-xl border border-slate-200 focus:ring-2 focus:ring-sky-500 focus:border-sky-500 text-sm font-mono"
              />
            </div>
          ) : (
            <div className="border-2 border-dashed border-slate-300 rounded-xl p-8 text-center bg-slate-50 hover:bg-slate-100 transition-colors">
              <input
                type="file"
                accept="audio/*"
                onChange={(e) => setAudioFile(e.target.files?.[0] || null)}
                className="hidden"
                id="audio-upload"
              />
              <label htmlFor="audio-upload" className="cursor-pointer block space-y-2">
                <div className="mx-auto w-12 h-12 rounded-full bg-sky-100 flex items-center justify-center text-sky-600">
                  <FileText className="w-6 h-6" />
                </div>
                <div className="text-sm font-bold text-slate-700">
                  {audioFile ? audioFile.name : "Click to browse audio file (.wav, .mp3)"}
                </div>
                <div className="text-xs text-slate-400">Supports word-level Whisper transcription & Pyannote diarization</div>
              </label>
            </div>
          )}

          {/* Metadata Inputs */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Customer ID / Phone</label>
              <input
                type="text"
                value={customerId}
                onChange={(e) => setCustomerId(e.target.value)}
                placeholder="CUST-10492 or 555-0198"
                className="w-full px-3 py-2 rounded-lg border border-slate-200 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Customer Name</label>
              <input
                type="text"
                value={customerName}
                onChange={(e) => setCustomerName(e.target.value)}
                placeholder="John Doe"
                className="w-full px-3 py-2 rounded-lg border border-slate-200 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Agent Name</label>
              <input
                type="text"
                value={agentName}
                onChange={(e) => setAgentName(e.target.value)}
                placeholder="Alex (Agent)"
                className="w-full px-3 py-2 rounded-lg border border-slate-200 text-sm"
              />
            </div>
          </div>

          <button
            onClick={handleEvaluate}
            disabled={loading}
            className="w-full py-3.5 px-6 rounded-xl bg-sky-600 hover:bg-sky-700 text-white font-bold shadow-lg hover:shadow-xl transition-all disabled:opacity-50 flex items-center justify-center space-x-2"
          >
            {loading ? (
              <span>Running Analytics Pipeline...</span>
            ) : (
              <>
                <Play className="w-5 h-5 fill-current" />
                <span>Evaluate Conversation Now</span>
              </>
            )}
          </button>
          {error && <div className="p-4 rounded-xl bg-red-50 text-red-700 text-sm font-semibold border border-red-200">{error}</div>}
        </div>

        {/* Execution Settings Card */}
        <div className="bg-white rounded-2xl p-6 shadow-sm border border-slate-200 space-y-6">
          <h2 className="text-lg font-bold text-slate-800 border-b border-slate-100 pb-3">2. Pipeline Settings</h2>

          <div className="space-y-4">
            <div className="flex items-center justify-between p-3.5 bg-slate-50 rounded-xl border border-slate-200">
              <div className="flex items-center space-x-3">
                <Lock className="w-5 h-5 text-indigo-600" />
                <div>
                  <div className="text-sm font-bold text-slate-800">PII Compliance Redaction</div>
                  <div className="text-xs text-slate-500">Mask Cards, OTPs, Phone, Email & SSN</div>
                </div>
              </div>
              <input
                type="checkbox"
                checked={redactPii}
                onChange={(e) => setRedactPii(e.target.checked)}
                className="w-5 h-5 text-sky-600 rounded focus:ring-sky-500 cursor-pointer"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-2">LLM Judge Evaluation Mode</label>
              <div className="space-y-2">
                <label className="flex items-center space-x-3 p-3 rounded-xl border border-slate-200 cursor-pointer hover:bg-slate-50">
                  <input
                    type="radio"
                    name="evalMode"
                    value="single"
                    checked={evalMode === "single"}
                    onChange={() => setEvalMode("single")}
                    className="text-sky-600"
                  />
                  <div>
                    <div className="text-sm font-bold text-slate-800">Single Judge (Groq Llama-3.3)</div>
                    <div className="text-xs text-slate-500">Fast 70B parameter evaluation pass</div>
                  </div>
                </label>
                <label className="flex items-center space-x-3 p-3 rounded-xl border border-slate-200 cursor-pointer hover:bg-slate-50">
                  <input
                    type="radio"
                    name="evalMode"
                    value="dual_judge"
                    checked={evalMode === "dual_judge"}
                    onChange={() => setEvalMode("dual_judge")}
                    className="text-sky-600"
                  />
                  <div>
                    <div className="text-sm font-bold text-slate-800">Dual Judge Agreement (Groq + Gemini)</div>
                    <div className="text-xs text-slate-500">Computes Cohen's kappa agreement & score diffs</div>
                  </div>
                </label>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Report Section */}
      {report && (
        <div className="bg-white rounded-2xl p-6 sm:p-8 shadow-sm border border-slate-200 space-y-8">
          {/* Top Metric Overview */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between border-b border-slate-100 pb-6 gap-4">
            <div>
              <div className="text-xs font-bold text-sky-600 uppercase tracking-widest">Call Evaluation Report</div>
              <h2 className="text-2xl font-extrabold text-slate-900 mt-1">Call #{report.conversation_id}</h2>
              <p className="text-xs text-slate-500 mt-1">
                Customer: <strong>{report.customer_name}</strong> ({report.customer_id}) | Agent: <strong>{report.agent_name}</strong> | Order ID: <strong>{report.order_id || "N/A"}</strong>
              </p>
            </div>

            <div className="flex items-center space-x-4">
              <div className={`px-6 py-4 rounded-2xl text-center shadow-md ${
                report.overall_score >= 80 ? "bg-emerald-600 text-white" : (report.overall_score >= 60 ? "bg-amber-500 text-white" : "bg-rose-600 text-white")
              }`}>
                <div className="text-xs uppercase font-bold tracking-wider opacity-80">Overall Score</div>
                <div className="text-3xl font-extrabold">{report.overall_score} / 100</div>
              </div>

              <div className="px-5 py-4 rounded-2xl bg-slate-100 text-slate-800 text-center border border-slate-200">
                <div className="text-xs uppercase font-bold text-slate-500 tracking-wider">Status</div>
                <div className="text-base font-bold mt-1 text-sky-700">{report.resolution_status}</div>
              </div>
            </div>
          </div>

          {/* Metric Scorecard Grid */}
          <div>
            <h3 className="text-base font-bold text-slate-800 mb-4">📊 Weighted Metric Scorecard</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
              {Object.entries(report.metric_scores).map(([metricKey, scoreVal]) => (
                <div key={metricKey} className="p-4 rounded-xl bg-slate-50 border border-slate-200">
                  <div className="text-xs font-semibold text-slate-500 capitalize">{metricKey.replace(/_/g, " ")}</div>
                  <div className="text-xl font-black text-slate-900 mt-1">{scoreVal} <span className="text-xs font-normal text-slate-400">/ 100</span></div>
                  <div className="w-full bg-slate-200 h-1.5 rounded-full mt-2 overflow-hidden">
                    <div
                      className={`h-full rounded-full ${scoreVal >= 80 ? "bg-emerald-500" : (scoreVal >= 60 ? "bg-amber-500" : "bg-rose-500")}`}
                      style={{ width: `${scoreVal}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Flagged Issues & PII Redaction Audit Log */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="p-5 rounded-2xl bg-amber-50/50 border border-amber-200 space-y-3">
              <div className="flex items-center space-x-2 text-amber-800 font-bold">
                <AlertTriangle className="w-5 h-5" />
                <span>Flagged Issues ({report.flagged_issues.length})</span>
              </div>
              {report.flagged_issues.length === 0 ? (
                <p className="text-xs text-amber-700">No critical repetitions or contradictions detected.</p>
              ) : (
                <div className="space-y-2 max-h-48 overflow-y-auto">
                  {report.flagged_issues.map((iss, idx) => (
                    <div key={idx} className="p-3 bg-white rounded-xl border border-amber-200 text-xs space-y-1">
                      <div className="font-bold text-amber-900 uppercase">Turn #{iss.turn} — {iss.type}</div>
                      <div className="text-slate-600 italic">"{iss.text}"</div>
                      {iss.description && <div className="text-slate-500">{iss.description}</div>}
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="p-5 rounded-2xl bg-indigo-50/50 border border-indigo-200 space-y-3">
              <div className="flex items-center space-x-2 text-indigo-900 font-bold">
                <ShieldCheck className="w-5 h-5" />
                <span>PII Compliance Audit Log ({report.redaction_log.length})</span>
              </div>
              {report.redaction_log.length === 0 ? (
                <p className="text-xs text-indigo-700">No sensitive PII entities masked in this call.</p>
              ) : (
                <div className="space-y-2 max-h-48 overflow-y-auto">
                  {report.redaction_log.map((red, idx) => (
                    <div key={idx} className="p-2.5 bg-white rounded-xl border border-indigo-200 text-xs flex justify-between items-center">
                      <span className="font-bold text-indigo-700">{red.entity_type}</span>
                      <span className="font-mono text-slate-500">{red.masked_pattern}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Verdict & Strengths */}
          <div className="p-6 bg-slate-900 text-white rounded-2xl space-y-4">
            <h3 className="text-lg font-bold text-sky-400">💡 LLM Judge Verdict</h3>
            <p className="text-sm text-slate-200 leading-relaxed">{report.final_verdict}</p>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2 text-xs">
              <div>
                <div className="font-bold text-emerald-400 uppercase tracking-wider mb-2">Strengths</div>
                <ul className="space-y-1 text-slate-300">
                  {report.strengths.map((s, i) => <li key={i}>✓ {s}</li>)}
                </ul>
              </div>
              <div>
                <div className="font-bold text-amber-400 uppercase tracking-wider mb-2">Recommended Improvements</div>
                <ul className="space-y-1 text-slate-300">
                  {report.recommended_improvements.map((imp, i) => <li key={i}>🎯 {imp}</li>)}
                </ul>
              </div>
            </div>
          </div>

          {/* Role Tagged Transcript */}
          {report.transcript && (
            <div className="space-y-4">
              <h3 className="text-base font-bold text-slate-800">💬 Role-Tagged Conversation Transcript</h3>
              <div className="space-y-3 max-h-96 overflow-y-auto p-4 bg-slate-50 rounded-2xl border border-slate-200">
                {report.transcript.map((t, idx) => (
                  <div
                    key={idx}
                    className={`p-4 rounded-xl text-sm border ${
                      t.role === "agent"
                        ? "bg-sky-50 border-sky-200 text-sky-950 ml-4"
                        : "bg-white border-slate-200 text-slate-800 mr-4"
                    }`}
                  >
                    <div className="font-bold text-xs uppercase mb-1 opacity-75">
                      {t.role === "agent" ? "👨‍💼 Agent" : "👤 Customer"} [Turn #{t.turn_index}]
                    </div>
                    <div>{t.text}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
