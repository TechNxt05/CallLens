"use client";

import { useState } from "react";
import { saveRubric, RubricConfig } from "../../lib/api";
import { Sliders, Save, CheckCircle2, AlertCircle, PlusCircle } from "lucide-react";

export default function RubricsPage() {
  const [rubricName, setRubricName] = useState("Security & Sales Focused Rubric");
  const [rubricDesc, setRubricDesc] = useState("Custom QA Rubric for high-security verification support calls.");
  
  const [wIntent, setWIntent] = useState(10);
  const [wCoverage, setWCoverage] = useState(10);
  const [wResolution, setWResolution] = useState(20);
  const [wCommunication, setWCommunication] = useState(10);
  const [wRelevance, setWRelevance] = useState(10);
  const [wFlow, setWFlow] = useState(10);
  const [wSentiment, setWSentiment] = useState(10);
  const [wRepetition, setWRepetition] = useState(5);
  const [wConsistency, setWConsistency] = useState(5);
  const [wAlignment, setWAlignment] = useState(5);

  const [customName, setCustomName] = useState("Security Identity Check");
  const [customWeight, setCustomWeight] = useState(5);
  const [customPrompt, setCustomPrompt] = useState("Did the agent verify 2-factor OTP code or SSN last 4 digits before discussing account details?");

  const [msg, setMsg] = useState<{ type: "success" | "error"; text: string } | null>(null);

  const totalWeight = wIntent + wCoverage + wResolution + wCommunication + wRelevance + wFlow + wSentiment + wRepetition + wConsistency + wAlignment + customWeight;

  const handleSave = async () => {
    setMsg(null);
    if (totalWeight !== 100) {
      setMsg({ type: "error", text: `Metric weights must sum to exactly 100%. Current sum: ${totalWeight}%` });
      return;
    }

    const metrics: RubricConfig["metrics"] = [
      { id: "intent_recognition", name: "Intent Recognition", weight: wIntent, prompt_instruction: "Evaluate intent recognition accuracy.", is_custom: false },
      { id: "concern_coverage", name: "Concern Coverage", weight: wCoverage, prompt_instruction: "Evaluate concern coverage.", is_custom: false },
      { id: "resolution_quality", name: "Resolution Quality", weight: wResolution, prompt_instruction: "Evaluate resolution quality.", is_custom: false },
      { id: "communication_quality", name: "Communication Quality", weight: wCommunication, prompt_instruction: "Evaluate communication quality.", is_custom: false },
      { id: "response_relevance", name: "Response Relevance", weight: wRelevance, prompt_instruction: "Evaluate response relevance.", is_custom: false },
      { id: "flow_coherence", name: "Flow & Coherence", weight: wFlow, prompt_instruction: "Evaluate flow coherence.", is_custom: false },
      { id: "sentiment_trajectory", name: "Sentiment Trajectory", weight: wSentiment, prompt_instruction: "Evaluate customer sentiment trajectory.", is_custom: false },
      { id: "repetition_penalty", name: "Repetition Penalty", weight: wRepetition, prompt_instruction: "Evaluate absence of repeated unaddressed questions.", is_custom: false },
      { id: "correctness_consistency", name: "Correctness & Consistency", weight: wConsistency, prompt_instruction: "Evaluate absence of contradicting statements.", is_custom: false },
      { id: "semantic_alignment", name: "Semantic Alignment", weight: wAlignment, prompt_instruction: "Evaluate topic alignment.", is_custom: false },
    ];

    if (customWeight > 0 && customName.trim()) {
      metrics.push({
        id: customName.toLowerCase().replace(/\s+/g, "_"),
        name: customName,
        weight: customWeight,
        prompt_instruction: customPrompt,
        is_custom: true,
      });
    }

    const rubric: RubricConfig = {
      rubric_id: rubricName.toLowerCase().replace(/\s+/g, "_"),
      name: rubricName,
      description: rubricDesc,
      metrics,
    };

    try {
      await saveRubric(rubric);
      setMsg({ type: "success", text: `Rubric '${rubricName}' saved to Database successfully!` });
    } catch (err: any) {
      setMsg({ type: "error", text: err.message || "Failed to save rubric." });
    }
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      {/* Header Banner */}
      <div className="bg-slate-900 text-white rounded-3xl p-6 sm:p-8 shadow-xl border border-slate-800 space-y-4">
        <h1 className="text-3xl font-black tracking-tight flex items-center space-x-3">
          <Sliders className="w-8 h-8 text-sky-400" />
          <span>Custom QA Rubric Builder</span>
        </h1>
        <p className="text-slate-300 text-sm max-w-2xl">
          Customize metric weights and create domain-specific prompts tailored for sales, identity verification, or compliance evaluation.
        </p>

        {/* Live Weight Allocation Gauge */}
        <div className="pt-2">
          <div className="flex justify-between items-center text-xs font-bold mb-1.5">
            <span className="text-slate-300">Total Scorecard Allocation Weight</span>
            <span className={totalWeight === 100 ? "text-emerald-400" : "text-rose-400 font-extrabold"}>
              {totalWeight}% / 100%
            </span>
          </div>
          <div className="w-full bg-slate-800 h-3 rounded-full overflow-hidden p-0.5 border border-slate-700">
            <div
              className={`h-full rounded-full transition-all duration-300 ${
                totalWeight === 100 ? "bg-emerald-500" : (totalWeight < 100 ? "bg-amber-500" : "bg-rose-500")
              }`}
              style={{ width: `${Math.min(totalWeight, 100)}%` }}
            />
          </div>
        </div>
      </div>

      <div className="bg-white rounded-3xl p-6 sm:p-8 shadow-sm border border-slate-200/80 space-y-8">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1">Rubric Name</label>
            <input
              type="text"
              value={rubricName}
              onChange={(e) => setRubricName(e.target.value)}
              className="w-full px-4 py-3 rounded-2xl border border-slate-200 text-sm font-extrabold focus:ring-2 focus:ring-sky-500"
            />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1">Description</label>
            <input
              type="text"
              value={rubricDesc}
              onChange={(e) => setRubricDesc(e.target.value)}
              className="w-full px-4 py-3 rounded-2xl border border-slate-200 text-sm focus:ring-2 focus:ring-sky-500"
            />
          </div>
        </div>

        {/* Metric Sliders Grid */}
        <div className="space-y-6">
          <h2 className="text-base font-extrabold text-slate-900 border-b border-slate-100 pb-3">Standard Evaluation Metrics</h2>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200/80 space-y-2">
              <div className="flex justify-between items-center text-xs font-extrabold text-slate-800">
                <span>Intent Recognition</span>
                <span className="px-2 py-0.5 bg-sky-100 text-sky-800 rounded-md">{wIntent}%</span>
              </div>
              <input type="range" min="0" max="40" value={wIntent} onChange={(e) => setWIntent(Number(e.target.value))} className="w-full accent-sky-600 cursor-pointer" />
            </div>

            <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200/80 space-y-2">
              <div className="flex justify-between items-center text-xs font-extrabold text-slate-800">
                <span>Concern Coverage</span>
                <span className="px-2 py-0.5 bg-sky-100 text-sky-800 rounded-md">{wCoverage}%</span>
              </div>
              <input type="range" min="0" max="40" value={wCoverage} onChange={(e) => setWCoverage(Number(e.target.value))} className="w-full accent-sky-600 cursor-pointer" />
            </div>

            <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200/80 space-y-2">
              <div className="flex justify-between items-center text-xs font-extrabold text-slate-800">
                <span>Resolution Quality</span>
                <span className="px-2 py-0.5 bg-sky-100 text-sky-800 rounded-md">{wResolution}%</span>
              </div>
              <input type="range" min="0" max="40" value={wResolution} onChange={(e) => setWResolution(Number(e.target.value))} className="w-full accent-sky-600 cursor-pointer" />
            </div>

            <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200/80 space-y-2">
              <div className="flex justify-between items-center text-xs font-extrabold text-slate-800">
                <span>Communication Quality</span>
                <span className="px-2 py-0.5 bg-sky-100 text-sky-800 rounded-md">{wCommunication}%</span>
              </div>
              <input type="range" min="0" max="40" value={wCommunication} onChange={(e) => setWCommunication(Number(e.target.value))} className="w-full accent-sky-600 cursor-pointer" />
            </div>

            <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200/80 space-y-2">
              <div className="flex justify-between items-center text-xs font-extrabold text-slate-800">
                <span>Response Relevance</span>
                <span className="px-2 py-0.5 bg-sky-100 text-sky-800 rounded-md">{wRelevance}%</span>
              </div>
              <input type="range" min="0" max="40" value={wRelevance} onChange={(e) => setWRelevance(Number(e.target.value))} className="w-full accent-sky-600 cursor-pointer" />
            </div>

            <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200/80 space-y-2">
              <div className="flex justify-between items-center text-xs font-extrabold text-slate-800">
                <span>Flow & Coherence</span>
                <span className="px-2 py-0.5 bg-sky-100 text-sky-800 rounded-md">{wFlow}%</span>
              </div>
              <input type="range" min="0" max="40" value={wFlow} onChange={(e) => setWFlow(Number(e.target.value))} className="w-full accent-sky-600 cursor-pointer" />
            </div>
          </div>
        </div>

        {/* Custom Domain Metric Card */}
        <div className="p-6 bg-slate-50 rounded-3xl border border-slate-200 space-y-4">
          <div className="flex items-center space-x-2 text-slate-900 font-extrabold text-sm">
            <PlusCircle className="w-5 h-5 text-sky-600" />
            <span>Add Domain-Specific Custom Metric</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold text-slate-600 mb-1">Custom Metric Name</label>
              <input type="text" value={customName} onChange={(e) => setCustomName(e.target.value)} className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm font-semibold" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Weight (%)</label>
              <input type="number" min="0" max="40" value={customWeight} onChange={(e) => setCustomWeight(Number(e.target.value))} className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm font-semibold" />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Natural Language Scoring Prompt</label>
            <textarea value={customPrompt} onChange={(e) => setCustomPrompt(e.target.value)} rows={2} className="w-full p-3.5 rounded-xl border border-slate-200 text-xs text-slate-800 font-medium" />
          </div>
        </div>

        <button
          onClick={handleSave}
          className="w-full py-4 px-6 rounded-2xl bg-sky-600 hover:bg-sky-500 text-white font-extrabold text-sm shadow-xl transition-all flex items-center justify-center space-x-2 cursor-pointer"
        >
          <Save className="w-5 h-5" />
          <span>Save Rubric Configuration to Database</span>
        </button>

        {msg && (
          <div className={`p-4 rounded-2xl text-xs font-bold border ${
            msg.type === "success" ? "bg-emerald-50 text-emerald-800 border-emerald-200" : "bg-rose-50 text-rose-800 border-rose-200"
          }`}>
            {msg.text}
          </div>
        )}
      </div>
    </div>
  );
}
