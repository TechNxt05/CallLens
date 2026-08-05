"use client";

import { useState } from "react";
import { saveRubric, RubricConfig } from "@/lib/api";
import { Sliders, Save, CheckCircle2, AlertCircle } from "lucide-react";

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
    <div className="space-y-8 max-w-4xl mx-auto">
      <div className="bg-slate-900 text-white rounded-2xl p-6 sm:p-8 shadow-xl">
        <h1 className="text-3xl font-extrabold tracking-tight flex items-center space-x-3">
          <Sliders className="w-8 h-8 text-sky-400" />
          <span>Custom QA Rubric Builder</span>
        </h1>
        <p className="text-slate-300 mt-2 text-sm">
          Customize metric scoring weights and define domain-specific custom evaluation metrics for sales, healthcare, or security calls.
        </p>
      </div>

      <div className="bg-white rounded-2xl p-6 sm:p-8 shadow-sm border border-slate-200 space-y-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Rubric Name</label>
            <input
              type="text"
              value={rubricName}
              onChange={(e) => setRubricName(e.target.value)}
              className="w-full px-4 py-2.5 rounded-xl border border-slate-200 text-sm font-semibold"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Description</label>
            <input
              type="text"
              value={rubricDesc}
              onChange={(e) => setRubricDesc(e.target.value)}
              className="w-full px-4 py-2.5 rounded-xl border border-slate-200 text-sm"
            />
          </div>
        </div>

        {/* Total Weight Status Bar */}
        <div className={`p-4 rounded-xl flex items-center justify-between font-bold text-sm ${
          totalWeight === 100 ? "bg-emerald-50 text-emerald-800 border border-emerald-200" : "bg-rose-50 text-rose-800 border border-rose-200"
        }`}>
          <div className="flex items-center space-x-2">
            {totalWeight === 100 ? <CheckCircle2 className="w-5 h-5" /> : <AlertCircle className="w-5 h-5" />}
            <span>Total Metric Weight Sum: {totalWeight}%</span>
          </div>
          <span>{totalWeight === 100 ? "✓ Ready to Save" : "Must equal exactly 100%"}</span>
        </div>

        {/* Sliders Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pt-4 border-t border-slate-100">
          <div>
            <label className="text-xs font-bold text-slate-700">Intent Recognition ({wIntent}%)</label>
            <input type="range" min="0" max="40" value={wIntent} onChange={(e) => setWIntent(Number(e.target.value))} className="w-full accent-sky-600" />
          </div>
          <div>
            <label className="text-xs font-bold text-slate-700">Concern Coverage ({wCoverage}%)</label>
            <input type="range" min="0" max="40" value={wCoverage} onChange={(e) => setWCoverage(Number(e.target.value))} className="w-full accent-sky-600" />
          </div>
          <div>
            <label className="text-xs font-bold text-slate-700">Resolution Quality ({wResolution}%)</label>
            <input type="range" min="0" max="40" value={wResolution} onChange={(e) => setWResolution(Number(e.target.value))} className="w-full accent-sky-600" />
          </div>
          <div>
            <label className="text-xs font-bold text-slate-700">Communication Quality ({wCommunication}%)</label>
            <input type="range" min="0" max="40" value={wCommunication} onChange={(e) => setWCommunication(Number(e.target.value))} className="w-full accent-sky-600" />
          </div>
          <div>
            <label className="text-xs font-bold text-slate-700">Response Relevance ({wRelevance}%)</label>
            <input type="range" min="0" max="40" value={wRelevance} onChange={(e) => setWRelevance(Number(e.target.value))} className="w-full accent-sky-600" />
          </div>
          <div>
            <label className="text-xs font-bold text-slate-700">Flow & Coherence ({wFlow}%)</label>
            <input type="range" min="0" max="40" value={wFlow} onChange={(e) => setWFlow(Number(e.target.value))} className="w-full accent-sky-600" />
          </div>
        </div>

        {/* Custom Domain Metric */}
        <div className="p-5 bg-slate-50 rounded-2xl border border-slate-200 space-y-4">
          <h3 className="text-sm font-bold text-slate-800">Add Domain-Specific Custom Metric</h3>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold text-slate-600 mb-1">Custom Metric Name</label>
              <input type="text" value={customName} onChange={(e) => setCustomName(e.target.value)} className="w-full px-3 py-2 rounded-lg border border-slate-200 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Weight (%)</label>
              <input type="number" min="0" max="40" value={customWeight} onChange={(e) => setCustomWeight(Number(e.target.value))} className="w-full px-3 py-2 rounded-lg border border-slate-200 text-sm" />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Natural Language Scoring Prompt</label>
            <textarea value={customPrompt} onChange={(e) => setCustomPrompt(e.target.value)} rows={2} className="w-full p-3 rounded-lg border border-slate-200 text-xs" />
          </div>
        </div>

        <button
          onClick={handleSave}
          className="w-full py-3.5 px-6 rounded-xl bg-sky-600 hover:bg-sky-500 text-white font-bold text-sm shadow-md transition-all flex items-center justify-center space-x-2"
        >
          <Save className="w-4 h-4" />
          <span>Save Rubric to Database</span>
        </button>

        {msg && (
          <div className={`p-4 rounded-xl text-sm font-semibold border ${
            msg.type === "success" ? "bg-emerald-50 text-emerald-800 border-emerald-200" : "bg-rose-50 text-rose-800 border-rose-200"
          }`}>
            {msg.text}
          </div>
        )}
      </div>
    </div>
  );
}
