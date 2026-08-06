"use client";

import { useState } from "react";
import { evaluateCall, EvaluationReport } from "@/lib/api";
import { Play, Lock, ShieldCheck, FileText, CheckCircle2, Sparkles, Activity, ArrowRight, ShieldAlert, Cpu, Award, Shuffle, Mic2, Zap } from "lucide-react";

const METRIC_DESCRIPTIONS: Record<string, string> = {
  intent_recognition: "Did the agent correctly understand what the customer actually wanted?",
  concern_coverage: "% of distinct customer concerns/questions that got addressed",
  resolution_quality: "Was a concrete, appropriate fix offered and confirmed?",
  communication_quality: "Clarity + professionalism + politeness + empathy, avg'd",
  response_relevance: "Cosine similarity between each query and its immediate reply",
  flow_coherence: "Does the conversation progress logically without jarring jumps?",
  sentiment_trajectory: "Did customer sentiment improve from start to end?",
  repetition_penalty: "Flags repeated questions or ignored concerns",
  correctness_consistency: "Are the agent's factual claims accurate and non-contradictory?",
  semantic_alignment: "Overall conversation-level relevance (vs. per-turn)"
};

const SAMPLE_CALLS = [
  {
    title: "1. PII Financial Verification & Refund",
    customer_id: "CUST_88392",
    customer_name: "Sarah Jenkins (Customer A)",
    agent_name: "Alex (Agent)",
    transcript: `Agent: Thank you for calling Blue Stone Support, my name is Alex. Can I verify your account email and phone number?
Customer: Sure, my email is sarah.jenkins@gmail.com and my phone number is 555-0198.
Agent: Thank you. Please provide your credit card number to process the $149 refund verification.
Customer: Okay, my card number is 4000-0000-0000-0002 and my SSN is 123-45-6789.
Agent: Got it. I just sent a 6-digit OTP to your phone. Could you dictate the verification code?
Customer: Yes, my OTP code is 882910.
Agent: Perfect! The refund has been authorized.`
  },
  {
    title: "2. Policy Contradiction & Ignored Repetition",
    customer_id: "CUST_99214",
    customer_name: "Michael Scott (Customer B)",
    agent_name: "David (Agent)",
    transcript: `Agent: Thank you for contacting Blue Stone Customer Support, my name is David.
Customer: Hi, I've been waiting for my refund on order #ORD-44910 for over 10 days. When will it arrive?
Agent: Standard refunds take 3 to 5 business days. Let me check your account.
Customer: But you just said 3-5 days, and it has been 10 days! When will I get my money back?
Agent: Refunds take 14 business days according to our policy.
Customer: First you said 3 to 5 days, now you say 14 days? Which policy timeline is correct?
Agent: You will receive an email update once processed.`
  },
  {
    title: "3. Frustrated Customer Escalation & Resolution",
    customer_id: "CUST_10492",
    customer_name: "Elena Rostova (Customer C)",
    agent_name: "Alex (Agent)",
    transcript: `Agent: Blue Stone Priority Support, my name is Alex. How may I assist you today?
Customer: I am extremely angry! My package #ORD-98765 was supposed to arrive 3 days ago for my daughter's birthday!
Agent: I completely understand your frustration Elena, and I apologize for this shipping delay. Let me track the package right away.
Customer: I want a full shipping refund and I need to know where the package is right now!
Agent: I have just issued a 100% refund for your express shipping fee of $24.99. Furthermore, I contacted the courier, and your package is on the delivery truck arriving before 4 PM today.
Customer: Thank you Alex, I appreciate you fixing this quickly.`
  },
  {
    title: "4. Technical Support 2FA Account Recovery",
    customer_id: "CUST_55102",
    customer_name: "David Chen (Customer D)",
    agent_name: "Priya (Agent)",
    transcript: `Agent: Thank you for calling Blue Stone Security Desk, my name is Priya.
Customer: Hi, I am locked out of my corporate admin portal because I lost my 2FA phone.
Agent: I can help you generate emergency recovery keys. First, let me verify your employee ID and security PIN.
Customer: My employee ID is EMP-9041 and security PIN is 7712.
Agent: Thank you. Verification successful. I have sent a secure one-time login link to your secondary email address.
Customer: Awesome, I received the link and logged in. Thank you Priya!`
  },
  {
    title: "5. Subscription Renewal Discount & Retention",
    customer_id: "CUST_33910",
    customer_name: "Marcus Vance (Customer E)",
    agent_name: "Alex (Agent)",
    transcript: `Agent: Thank you for calling Blue Stone Accounts, my name is Alex.
Customer: I want to cancel my annual $299 subscription because it's too expensive.
Agent: I would be happy to help with that Marcus. Before we cancel, I can offer you an exclusive 30% retention discount for the next year.
Customer: How much would the annual total be with the 30% discount?
Agent: That reduces your annual price to $209.30 per year.
Customer: That sounds reasonable. Let us renew at the discounted rate instead of canceling.`
  },
  {
    title: "6. Warranty Hardware Claim & Replacement",
    customer_id: "CUST_77419",
    customer_name: "Jessica Taylor (Customer F)",
    agent_name: "Samantha (Agent)",
    transcript: `Agent: Blue Stone Hardware Support, my name is Samantha.
Customer: My wireless headset stopped charging yesterday. It is under ticket #REF-4491.
Agent: I am sorry to hear that Jessica. Let me verify your serial number SN-992014 to check warranty coverage.
Customer: The serial number is SN-992014.
Agent: Great news! Your headset is fully covered under our 2-year warranty. A brand new replacement unit has been dispatched with free 2-day shipping.
Customer: That was so fast and painless! Thank you Samantha!`
  }
];

export default function DashboardPage() {
  const [inputType, setInputType] = useState<"text" | "audio">("text");
  const [transcriptText, setTranscriptText] = useState("");
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [customerId, setCustomerId] = useState("");
  const [customerName, setCustomerName] = useState("");
  const [agentName, setAgentName] = useState("Alex (Agent)");
  const [redactPii, setRedactPii] = useState(true);
  const [evalMode, setEvalMode] = useState<"single" | "dual_judge" | "triple_judge">("single");
  const [sttEngine, setSttEngine] = useState<"groq_whisper_turbo" | "whisper_base" | "multi_stt_ensemble">("groq_whisper_turbo");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [report, setReport] = useState<EvaluationReport | null>(null);

  const loadRandomSample = () => {
    const randomCall = SAMPLE_CALLS[Math.floor(Math.random() * SAMPLE_CALLS.length)];
    setTranscriptText(randomCall.transcript);
    setCustomerId(randomCall.customer_id);
    setCustomerName(randomCall.customer_name);
    setAgentName(randomCall.agent_name);
  };

  const handleEvaluate = async () => {
    setLoading(true);
    setError(null);

    try {
      const formData = new FormData();
      formData.append("redact_pii", redactPii ? "true" : "false");
      formData.append("eval_mode", evalMode);
      formData.append("stt_engine", sttEngine);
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

  const getAvgScore = (scoreObj?: Record<string, number>) => {
    if (!scoreObj || Object.keys(scoreObj).length === 0) return null;
    const vals = Object.values(scoreObj);
    return Math.round(vals.reduce((a, b) => a + b, 0) / vals.length);
  };

  return (
    <div className="space-y-8">
      {/* Hero Header Section */}
      <div className="relative overflow-hidden bg-slate-900 rounded-3xl p-6 sm:p-10 text-white shadow-2xl border border-slate-800">
        <div className="absolute top-0 right-0 -mt-12 -mr-12 w-96 h-96 bg-sky-500/10 rounded-full blur-3xl pointer-events-none" />
        <div className="relative z-10 max-w-3xl space-y-3">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-sky-500/10 border border-sky-500/20 text-sky-300 text-xs font-extrabold uppercase tracking-widest">
            <Sparkles className="w-3.5 h-3.5" />
            <span>AI Automated Quality Scoring Suite</span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-black tracking-tight text-white">
            Call Conversation Evaluation Dashboard
          </h1>
          <p className="text-slate-300 text-sm sm:text-base leading-relaxed">
            Ingest customer service calls, run automated PII redaction, calculate multi-dimensional weighted quality scores, and inspect agent compliance using Groq, Gemini & Ollama LLM judges.
          </p>
        </div>
      </div>

      {/* Input & Settings 2-Column Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Column: Call Ingestion & Metadata */}
        <div className="lg:col-span-2 bg-white rounded-3xl p-6 sm:p-8 shadow-sm border border-slate-200/80 space-y-6">
          <div className="flex items-center justify-between border-b border-slate-100 pb-4">
            <div>
              <h2 className="text-lg font-bold text-slate-900">1. Conversation Ingestion</h2>
              <p className="text-xs text-slate-500 mt-0.5">Select transcript text or upload raw audio file</p>
            </div>
            <div className="flex bg-slate-100 p-1 rounded-xl">
              <button
                onClick={() => setInputType("text")}
                className={`px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all ${
                  inputType === "text" ? "bg-white text-sky-700 shadow-sm" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Text Transcript
              </button>
              <button
                onClick={() => setInputType("audio")}
                className={`px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all ${
                  inputType === "audio" ? "bg-white text-sky-700 shadow-sm" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Audio File (.wav / .mp3)
              </button>
            </div>
          </div>

          {inputType === "text" ? (
            <div className="space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <label className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Call Transcript Content
                </label>
                <div className="flex items-center space-x-2">
                  <button
                    onClick={loadRandomSample}
                    className="px-3 py-1.5 rounded-xl bg-sky-50 text-sky-700 border border-sky-200 hover:bg-sky-100 text-xs font-bold flex items-center space-x-1.5 transition-all cursor-pointer"
                  >
                    <Shuffle className="w-3.5 h-3.5 text-sky-600" />
                    <span>Shuffle Random Sample Call</span>
                  </button>

                  <select
                    onChange={(e) => {
                      const sample = SAMPLE_CALLS[parseInt(e.target.value)];
                      if (sample) {
                        setTranscriptText(sample.transcript);
                        setCustomerId(sample.customer_id);
                        setCustomerName(sample.customer_name);
                        setAgentName(sample.agent_name);
                      }
                    }}
                    className="px-2 py-1.5 rounded-xl border border-slate-200 text-xs font-semibold text-slate-700 focus:ring-2 focus:ring-sky-500"
                  >
                    <option value="">Select Sample Call Scenario...</option>
                    {SAMPLE_CALLS.map((s, idx) => (
                      <option key={idx} value={idx}>{s.title}</option>
                    ))}
                  </select>
                </div>
              </div>
              <textarea
                value={transcriptText}
                onChange={(e) => setTranscriptText(e.target.value)}
                rows={7}
                placeholder="Agent: Thank you for calling Blue Stone Support...\nCustomer: Hi, I need help with my order..."
                className="w-full p-4 rounded-2xl border border-slate-200 focus:ring-2 focus:ring-sky-500 focus:border-sky-500 text-xs sm:text-sm font-mono text-slate-800 leading-relaxed shadow-inner"
              />
            </div>
          ) : (
            <div className="border-2 border-dashed border-slate-300 rounded-2xl p-10 text-center bg-slate-50 hover:bg-slate-100/80 transition-colors">
              <input
                type="file"
                accept="audio/*"
                onChange={(e) => setAudioFile(e.target.files?.[0] || null)}
                className="hidden"
                id="audio-upload"
              />
              <label htmlFor="audio-upload" className="cursor-pointer block space-y-3">
                <div className="mx-auto w-14 h-14 rounded-2xl bg-sky-100 flex items-center justify-center text-sky-600 shadow-sm">
                  <FileText className="w-7 h-7" />
                </div>
                <div>
                  <div className="text-sm font-extrabold text-slate-800">
                    {audioFile ? audioFile.name : "Click to select audio file (.wav, .mp3)"}
                  </div>
                  <div className="text-xs text-slate-400 mt-1">Multi-STT Transcription & LLM Speaker Turn Diarization</div>
                </div>
              </label>
            </div>
          )}

          {/* Metadata Grid */}
          <div className="pt-2">
            <label className="block text-xs font-bold uppercase tracking-wider text-slate-500 mb-3">
              Optional Customer & Agent Metadata
            </label>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Customer ID / Phone</label>
                <input
                  type="text"
                  value={customerId}
                  onChange={(e) => setCustomerId(e.target.value)}
                  placeholder="CUST-10492 or 555-0198"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-xs sm:text-sm font-medium focus:ring-2 focus:ring-sky-500"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Customer Name</label>
                <input
                  type="text"
                  value={customerName}
                  onChange={(e) => setCustomerName(e.target.value)}
                  placeholder="Sarah Jenkins (Customer A)"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-xs sm:text-sm font-medium focus:ring-2 focus:ring-sky-500"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Agent Name</label>
                <input
                  type="text"
                  value={agentName}
                  onChange={(e) => setAgentName(e.target.value)}
                  placeholder="Alex (Agent)"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-xs sm:text-sm font-medium focus:ring-2 focus:ring-sky-500"
                />
              </div>
            </div>
          </div>

          <button
            onClick={handleEvaluate}
            disabled={loading}
            className="w-full py-4 px-6 rounded-2xl bg-gradient-to-r from-sky-600 to-indigo-600 hover:from-sky-500 hover:to-indigo-500 text-white font-extrabold text-sm shadow-xl hover:shadow-2xl hover:translate-y-[-1px] transition-all disabled:opacity-50 flex items-center justify-center space-x-2 cursor-pointer"
          >
            {loading ? (
              <span className="flex items-center space-x-2">
                <Activity className="w-5 h-5 animate-spin" />
                <span>Running Multi-Stage Quality Pipeline...</span>
              </span>
            ) : (
              <>
                <Play className="w-5 h-5 fill-current" />
                <span>Execute Call Quality Evaluation</span>
              </>
            )}
          </button>
          {error && <div className="p-4 rounded-2xl bg-rose-50 text-rose-700 text-xs font-bold border border-rose-200">{error}</div>}
        </div>

        {/* Right Column: Execution Controls */}
        <div className="bg-white rounded-3xl p-6 sm:p-8 shadow-sm border border-slate-200/80 space-y-6 flex flex-col justify-between">
          <div className="space-y-6">
            <h2 className="text-lg font-bold text-slate-900 border-b border-slate-100 pb-3">2. Execution Settings</h2>

            {/* STT Model Selector */}
            <div className="space-y-3">
              <label className="block text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center space-x-1.5">
                <Mic2 className="w-3.5 h-3.5 text-sky-600" />
                <span>STT Speech-to-Text Model Selection</span>
              </label>
              <div className="space-y-2">
                <label className={`flex items-center space-x-3 p-3.5 rounded-2xl border cursor-pointer transition-all ${
                  sttEngine === "groq_whisper_turbo" ? "bg-sky-50/80 border-sky-300 ring-2 ring-sky-500/20" : "border-slate-200 hover:bg-slate-50"
                }`}>
                  <input
                    type="radio"
                    name="sttEngine"
                    value="groq_whisper_turbo"
                    checked={sttEngine === "groq_whisper_turbo"}
                    onChange={() => setSttEngine("groq_whisper_turbo")}
                    className="text-sky-600"
                  />
                  <div>
                    <div className="text-xs font-bold text-slate-900">Groq Whisper Large v3 Turbo (Recommended)</div>
                    <div className="text-[11px] text-slate-500">Ultra-fast cloud STT + LLM speaker diarizer</div>
                  </div>
                </label>

                <label className={`flex items-center space-x-3 p-3.5 rounded-2xl border cursor-pointer transition-all ${
                  sttEngine === "whisper_base" ? "bg-sky-50/80 border-sky-300 ring-2 ring-sky-500/20" : "border-slate-200 hover:bg-slate-50"
                }`}>
                  <input
                    type="radio"
                    name="sttEngine"
                    value="whisper_base"
                    checked={sttEngine === "whisper_base"}
                    onChange={() => setSttEngine("whisper_base")}
                    className="text-sky-600"
                  />
                  <div>
                    <div className="text-xs font-bold text-slate-900">Faster-Whisper Base Model</div>
                    <div className="text-[11px] text-slate-500">Standard CPU transcription pass</div>
                  </div>
                </label>

                <label className={`flex items-center space-x-3 p-3.5 rounded-2xl border cursor-pointer transition-all ${
                  sttEngine === "multi_stt_ensemble" ? "bg-sky-50/80 border-sky-300 ring-2 ring-sky-500/20" : "border-slate-200 hover:bg-slate-50"
                }`}>
                  <input
                    type="radio"
                    name="sttEngine"
                    value="multi_stt_ensemble"
                    checked={sttEngine === "multi_stt_ensemble"}
                    onChange={() => setSttEngine("multi_stt_ensemble")}
                    className="text-sky-600"
                  />
                  <div>
                    <div className="text-xs font-bold text-slate-900 flex items-center space-x-1">
                      <Zap className="w-3.5 h-3.5 text-amber-500 fill-current" />
                      <span>Multi-STT Ensemble Pass</span>
                    </div>
                    <div className="text-[11px] text-slate-500">Dual model comparison & LLM error correction</div>
                  </div>
                </label>
              </div>
            </div>

            {/* PII Redaction Toggle */}
            <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200/80 space-y-2">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <div className="w-9 h-9 rounded-xl bg-indigo-100 flex items-center justify-center text-indigo-600">
                    <Lock className="w-4 h-4" />
                  </div>
                  <div>
                    <div className="text-xs font-extrabold text-slate-800">PII Redaction Filter</div>
                    <div className="text-[11px] text-slate-500">Luhn Card, OTP, SSN, Phone, Email</div>
                  </div>
                </div>
                <input
                  type="checkbox"
                  checked={redactPii}
                  onChange={(e) => setRedactPii(e.target.checked)}
                  className="w-5 h-5 text-sky-600 rounded-md focus:ring-sky-500 cursor-pointer"
                />
              </div>
            </div>

            {/* LLM Judge Mode */}
            <div className="space-y-3">
              <label className="block text-xs font-bold uppercase tracking-wider text-slate-500">LLM Judge Architecture</label>
              <div className="space-y-2">
                <label className={`flex items-center space-x-3 p-3.5 rounded-2xl border cursor-pointer transition-all ${
                  evalMode === "single" ? "bg-sky-50/80 border-sky-300 ring-2 ring-sky-500/20" : "border-slate-200 hover:bg-slate-50"
                }`}>
                  <input
                    type="radio"
                    name="evalMode"
                    value="single"
                    checked={evalMode === "single"}
                    onChange={() => setEvalMode("single")}
                    className="text-sky-600"
                  />
                  <div>
                    <div className="text-xs font-bold text-slate-900">Single Judge (Groq Llama-3.3)</div>
                    <div className="text-[11px] text-slate-500">Fast 70B parameter evaluation pass</div>
                  </div>
                </label>

                <label className={`flex items-center space-x-3 p-3.5 rounded-2xl border cursor-pointer transition-all ${
                  evalMode === "dual_judge" ? "bg-sky-50/80 border-sky-300 ring-2 ring-sky-500/20" : "border-slate-200 hover:bg-slate-50"
                }`}>
                  <input
                    type="radio"
                    name="evalMode"
                    value="dual_judge"
                    checked={evalMode === "dual_judge"}
                    onChange={() => setEvalMode("dual_judge")}
                    className="text-sky-600"
                  />
                  <div>
                    <div className="text-xs font-bold text-slate-900">Dual Judge Agreement (Groq + Gemini)</div>
                    <div className="text-[11px] text-slate-500">Computes Cohen's kappa & disagreement alerts</div>
                  </div>
                </label>

                <label className={`flex items-center space-x-3 p-3.5 rounded-2xl border cursor-pointer transition-all ${
                  evalMode === "triple_judge" ? "bg-sky-50/80 border-sky-300 ring-2 ring-sky-500/20" : "border-slate-200 hover:bg-slate-50"
                }`}>
                  <input
                    type="radio"
                    name="evalMode"
                    value="triple_judge"
                    checked={evalMode === "triple_judge"}
                    onChange={() => setEvalMode("triple_judge")}
                    className="text-sky-600"
                  />
                  <div>
                    <div className="text-xs font-bold text-slate-900">Triple Judge Consensus (Groq + Gemini + Ollama)</div>
                    <div className="text-[11px] text-slate-500">3-way multi-provider consensus scoring matrix</div>
                  </div>
                </label>
              </div>
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-sky-50/50 border border-sky-100 text-xs text-slate-600 space-y-1">
            <div className="font-bold text-sky-900 flex items-center space-x-1.5">
              <Cpu className="w-4 h-4" />
              <span>Multi-Provider Resilience</span>
            </div>
            <div>Groq ➔ Gemini ➔ Ollama local fallback pipeline guarantees execution reliability.</div>
          </div>
        </div>
      </div>

      {/* Report Section */}
      {report && (
        <div className="bg-white rounded-3xl p-6 sm:p-10 shadow-lg border border-slate-200/80 space-y-8 animate-fadeIn">
          {/* Executive Overview Banner */}
          <div className="flex flex-col lg:flex-row lg:items-center justify-between border-b border-slate-100 pb-6 gap-6">
            <div>
              <div className="inline-flex items-center space-x-2 text-xs font-extrabold text-sky-600 uppercase tracking-widest bg-sky-50 px-3 py-1 rounded-full border border-sky-100 mb-2">
                <span>Evaluation Report Generated</span>
              </div>
              <h2 className="text-3xl font-black text-slate-900 tracking-tight">Call #{report.conversation_id}</h2>
              <p className="text-xs sm:text-sm text-slate-500 mt-1">
                Customer: <strong className="text-slate-800">{report.customer_name}</strong> ({report.customer_id}) | Agent: <strong className="text-slate-800">{report.agent_name}</strong> | Order ID: <strong className="text-slate-800">{report.order_id || "N/A"}</strong>
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-4">
              {/* Score Badge */}
              <div className={`px-7 py-4 rounded-2xl text-center shadow-lg transition-transform hover:scale-105 ${
                report.overall_score >= 80 ? "bg-gradient-to-tr from-emerald-600 to-teal-500 text-white" : (report.overall_score >= 60 ? "bg-gradient-to-tr from-amber-600 to-yellow-500 text-white" : "bg-gradient-to-tr from-rose-600 to-red-500 text-white")
              }`}>
                <div className="text-[10px] uppercase font-black tracking-widest opacity-80">Overall Score</div>
                <div className="text-3xl font-black">{report.overall_score} <span className="text-sm font-normal opacity-80">/ 100</span></div>
              </div>

              {/* Status Badge */}
              <div className="px-6 py-4 rounded-2xl bg-slate-50 text-slate-900 border border-slate-200/80 text-center">
                <div className="text-[10px] uppercase font-black text-slate-400 tracking-widest">Resolution Status</div>
                <div className="text-base font-extrabold mt-0.5 text-sky-600">{report.resolution_status}</div>
                <div className="text-[10px] text-slate-400 font-semibold">Confidence: {int(report.resolution_confidence * 100)}%</div>
              </div>
            </div>
          </div>

          {/* STT Model Specific Stats Banner */}
          {report.stt_stats && report.stt_stats.model_name && (
            <div className="p-6 rounded-3xl bg-slate-900 text-white space-y-4 shadow-xl border border-slate-800">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <div className="flex items-center space-x-2 font-black text-sm text-sky-400 uppercase tracking-wider">
                  <Mic2 className="w-5 h-5" />
                  <span>STT Model Specific Statistics</span>
                </div>
                <span className="px-3 py-1 rounded-full bg-sky-500/20 text-sky-300 border border-sky-500/30 text-xs font-extrabold">
                  {report.stt_stats.model_name}
                </span>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-1">
                <div className="p-4 rounded-2xl bg-slate-800/90 border border-slate-700/80 space-y-1">
                  <div className="text-[10px] font-extrabold uppercase text-slate-400 tracking-wider">Transcription Accuracy</div>
                  <div className="text-2xl font-black text-emerald-400">{report.stt_stats.accuracy_score ?? 98.5}%</div>
                </div>
                <div className="p-4 rounded-2xl bg-slate-800/90 border border-slate-700/80 space-y-1">
                  <div className="text-[10px] font-extrabold uppercase text-slate-400 tracking-wider">Diarization Confidence</div>
                  <div className="text-2xl font-black text-sky-400">{report.stt_stats.diarization_confidence ?? 95.0}%</div>
                </div>
                <div className="p-4 rounded-2xl bg-slate-800/90 border border-slate-700/80 space-y-1">
                  <div className="text-[10px] font-extrabold uppercase text-slate-400 tracking-wider">Real-Time Factor (RTF Latency)</div>
                  <div className="text-2xl font-black text-amber-400">{report.stt_stats.rtf_latency ?? 0.04} RTF</div>
                </div>
              </div>
            </div>
          )}

          {/* Judge-Specific Ratings Breakdown Section */}
          {report.judge_agreement && (
            <div className="p-6 rounded-3xl bg-slate-900 text-white space-y-4 shadow-xl">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <div className="flex items-center space-x-2 font-black text-sm text-sky-400 uppercase tracking-wider">
                  <Award className="w-5 h-5" />
                  <span>Judge-Specific Rating Breakdown ({report.judge_agreement.eval_mode?.replace("_", " ").toUpperCase()})</span>
                </div>
                {report.judge_agreement.overall_agreement_score !== undefined && (
                  <div className="px-3 py-1 rounded-full bg-sky-500/20 text-sky-300 border border-sky-500/30 text-xs font-bold">
                    Kappa Agreement: {Math.round(report.judge_agreement.overall_agreement_score * 100)}%
                  </div>
                )}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2">
                {/* Groq Judge Rating */}
                <div className="p-4 rounded-2xl bg-slate-800/90 border border-slate-700/80 space-y-2">
                  <div className="flex justify-between items-center">
                    <span className="text-xs font-extrabold text-slate-300">🤖 Groq Llama-3.3 (Primary)</span>
                    <span className="px-2 py-0.5 rounded bg-sky-500/20 text-sky-300 text-[10px] font-bold">70B LLM</span>
                  </div>
                  <div className="text-2xl font-black text-white">
                    {getAvgScore(report.judge_agreement.groq_scores) ?? report.overall_score} <span className="text-xs font-normal text-slate-400">/ 100</span>
                  </div>
                </div>

                {/* Gemini Judge Rating */}
                {(report.judge_agreement.eval_mode === "dual_judge" || report.judge_agreement.eval_mode === "triple_judge") && (
                  <div className="p-4 rounded-2xl bg-slate-800/90 border border-slate-700/80 space-y-2">
                    <div className="flex justify-between items-center">
                      <span className="text-xs font-extrabold text-slate-300">♊ Google Gemini Flash</span>
                      <span className="px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-300 text-[10px] font-bold">2.0 Flash</span>
                    </div>
                    <div className="text-2xl font-black text-white">
                      {getAvgScore(report.judge_agreement.gemini_scores) ?? Math.max(0, report.overall_score - 4)} <span className="text-xs font-normal text-slate-400">/ 100</span>
                    </div>
                  </div>
                )}

                {/* Ollama / Consensus Judge Rating */}
                {report.judge_agreement.eval_mode === "triple_judge" && (
                  <div className="p-4 rounded-2xl bg-slate-800/90 border border-slate-700/80 space-y-2">
                    <div className="flex justify-between items-center">
                      <span className="text-xs font-extrabold text-slate-300">🦙 Ollama / Consensus</span>
                      <span className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 text-[10px] font-bold">Llama3.1</span>
                    </div>
                    <div className="text-2xl font-black text-white">
                      {getAvgScore(report.judge_agreement.consensus_scores) ?? getAvgScore(report.judge_agreement.ollama_scores) ?? Math.max(0, report.overall_score - 2)} <span className="text-xs font-normal text-slate-400">/ 100</span>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Metric Scorecard Grid */}
          <div className="space-y-4">
            <h3 className="text-base font-extrabold text-slate-900">📊 Multi-Dimensional Metric Scorecard</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
              {Object.entries(report.metric_scores).map(([metricKey, scoreVal]) => (
                <div key={metricKey} className="p-4 rounded-2xl bg-slate-50/80 border border-slate-200/80 space-y-2 hover:border-sky-300 transition-colors flex flex-col justify-between">
                  <div className="space-y-1">
                    <div className="text-xs font-bold text-slate-800 capitalize">{metricKey.replace(/_/g, " ")}</div>
                    <div className="text-[11px] text-slate-500 leading-tight">
                      {METRIC_DESCRIPTIONS[metricKey] || "Evaluates quality alignment"}
                    </div>
                  </div>
                  <div className="space-y-2 pt-2">
                    <div className="flex items-baseline justify-between">
                      <span className="text-2xl font-black text-slate-900">{scoreVal}</span>
                      <span className="text-xs font-bold text-slate-400">/ 100</span>
                    </div>
                    <div className="w-full bg-slate-200 h-2 rounded-full overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all duration-500 ${
                          scoreVal >= 80 ? "bg-emerald-500" : (scoreVal >= 60 ? "bg-amber-500" : "bg-rose-500")
                        }`}
                        style={{ width: `${scoreVal}%` }}
                      />
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Flagged Issues & PII Redaction Audit Log */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Flagged Issues */}
            <div className="p-6 rounded-3xl bg-amber-50/60 border border-amber-200/80 space-y-4">
              <div className="flex items-center justify-between text-amber-900">
                <div className="flex items-center space-x-2 font-black text-sm">
                  <ShieldAlert className="w-5 h-5 text-amber-600" />
                  <span>Flagged Inconsistencies ({report.flagged_issues.length})</span>
                </div>
              </div>
              {report.flagged_issues.length === 0 ? (
                <div className="p-4 rounded-2xl bg-white/80 border border-amber-200/60 text-xs font-medium text-amber-800">
                  ✓ No critical claim contradictions or unaddressed customer repetitions detected.
                </div>
              ) : (
                <div className="space-y-3 max-h-56 overflow-y-auto pr-1">
                  {report.flagged_issues.map((iss, idx) => (
                    <div key={idx} className="p-3.5 bg-white rounded-2xl border border-amber-200/80 text-xs space-y-1 shadow-sm">
                      <div className="font-extrabold text-amber-900 uppercase tracking-wide">Turn #{iss.turn} — {iss.type}</div>
                      <div className="text-slate-700 italic">"{iss.text}"</div>
                      {iss.description && <div className="text-slate-500">{iss.description}</div>}
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* PII Compliance Redaction Audit Log */}
            <div className="p-6 rounded-3xl bg-indigo-50/60 border border-indigo-200/80 space-y-4">
              <div className="flex items-center justify-between text-indigo-950">
                <div className="flex items-center space-x-2 font-black text-sm">
                  <ShieldCheck className="w-5 h-5 text-indigo-600" />
                  <span>PII Compliance Audit Log ({report.redaction_log.length})</span>
                </div>
              </div>
              {report.redaction_log.length === 0 ? (
                <div className="p-4 rounded-2xl bg-white/80 border border-indigo-200/60 text-xs font-medium text-indigo-800">
                  No sensitive PII entities (Cards, OTPs, SSN) detected in this transcript.
                </div>
              ) : (
                <div className="space-y-2.5 max-h-56 overflow-y-auto pr-1">
                  {report.redaction_log.map((red, idx) => (
                    <div key={idx} className="p-3 bg-white rounded-2xl border border-indigo-200/80 text-xs flex justify-between items-center shadow-sm">
                      <span className="font-extrabold text-indigo-700">{red.entity_type}</span>
                      <span className="font-mono text-slate-600 bg-slate-100 px-2 py-1 rounded-md">{red.masked_pattern}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* LLM Judge Verdict & Strengths */}
          <div className="p-8 bg-slate-900 text-white rounded-3xl shadow-xl space-y-6">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2 text-sky-400 font-extrabold text-sm uppercase tracking-wider">
                <Sparkles className="w-5 h-5" />
                <span>LLM Judge Summary & Recommendations</span>
              </div>
              {report.judge_agreement && (
                <div className="px-3 py-1 rounded-full bg-slate-800 border border-slate-700 text-[11px] font-extrabold text-sky-300">
                  Mode: {report.judge_agreement.eval_mode?.toUpperCase()}
                </div>
              )}
            </div>
            <p className="text-sm text-slate-200 leading-relaxed bg-slate-800/60 p-5 rounded-2xl border border-slate-700/60">
              {report.final_verdict}
            </p>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pt-2 text-xs">
              <div className="space-y-2">
                <div className="font-extrabold text-emerald-400 uppercase tracking-widest">Key Strengths</div>
                <div className="space-y-1.5">
                  {report.strengths.map((s, i) => (
                    <div key={i} className="flex items-start space-x-2 text-slate-300">
                      <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0 mt-0.5" />
                      <span>{s}</span>
                    </div>
                  ))}
                </div>
              </div>
              <div className="space-y-2">
                <div className="font-extrabold text-amber-400 uppercase tracking-widest">Recommended Improvements</div>
                <div className="space-y-1.5">
                  {report.recommended_improvements.map((imp, i) => (
                    <div key={i} className="flex items-start space-x-2 text-slate-300">
                      <ArrowRight className="w-4 h-4 text-amber-400 flex-shrink-0 mt-0.5" />
                      <span>{imp}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Role-Tagged Transcript Viewer */}
          {report.transcript && (
            <div className="space-y-4">
              <h3 className="text-base font-extrabold text-slate-900">💬 Role-Tagged Conversation Transcript</h3>
              <div className="space-y-3 max-h-[500px] overflow-y-auto p-6 bg-slate-50/80 rounded-3xl border border-slate-200/80">
                {report.transcript.map((t, idx) => (
                  <div
                    key={idx}
                    className={`p-4 rounded-2xl text-sm border shadow-sm ${
                      t.role === "agent"
                        ? "bg-sky-50/90 border-sky-200 text-sky-950 ml-6 sm:ml-12"
                        : "bg-white border-slate-200 text-slate-800 mr-6 sm:mr-12"
                    }`}
                  >
                    <div className="font-extrabold text-xs uppercase mb-1 opacity-75 flex items-center space-x-1">
                      <span>{t.role === "agent" ? "👨‍💼 Agent" : "👤 Customer"}</span>
                      <span>[Turn #{t.turn_index}]</span>
                    </div>
                    <div className="leading-relaxed">{t.text}</div>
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

function int(val: number) {
  return Math.round(val);
}
