"use client";

import { useState } from "react";
import { API_BASE_URL } from "../../lib/api";
import { Activity, Zap, Play, FileText, CheckCircle2, Award } from "lucide-react";

export default function BenchmarkPage() {
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [referenceText, setReferenceText] = useState("");
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<any | null>(null);
  const [error, setError] = useState<string | null>(null);

  const sampleRef = "Thank you for calling SwiftCare Support, my name is Alex. How can I help you today with your order refund?";

  const handleBenchmark = async () => {
    if (!audioFile || !referenceText.trim()) {
      setError("Please upload an audio file and provide reference ground-truth text.");
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const formData = new FormData();
      formData.append("file", audioFile);
      formData.append("reference_text", referenceText);

      const res = await fetch(`${API_BASE_URL}/benchmark`, {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const err = await res.text();
        throw new Error(err);
      }

      const data = await res.json();
      setResults(data);
    } catch (err: any) {
      setError(err.message || "Failed to execute STT benchmark.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      {/* Header Banner */}
      <div className="bg-slate-900 text-white rounded-3xl p-6 sm:p-8 shadow-xl border border-slate-800 space-y-3">
        <h1 className="text-3xl font-black tracking-tight flex items-center space-x-3">
          <Activity className="w-8 h-8 text-sky-400" />
          <span>Multi-Engine STT Benchmarking</span>
        </h1>
        <p className="text-slate-300 text-sm max-w-2xl leading-relaxed">
          Benchmark Word Error Rate (WER), Character Error Rate (CER), Real-Time Factor (RTF), Semantic Similarity, and NER-F1 across <code className="text-sky-300 font-mono">faster-whisper</code> and <code className="text-sky-300 font-mono">whisper.cpp</code>.
        </p>
      </div>

      <div className="bg-white rounded-3xl p-6 sm:p-8 shadow-sm border border-slate-200/80 space-y-6">
        <div className="space-y-4">
          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1.5">1. Benchmark Audio File (.wav, .mp3)</label>
            <input
              type="file"
              accept="audio/*"
              onChange={(e) => setAudioFile(e.target.files?.[0] || null)}
              className="w-full text-xs text-slate-600 file:mr-4 file:py-2.5 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-extrabold file:bg-sky-50 file:text-sky-700 hover:file:bg-sky-100"
            />
          </div>

          <div>
            <div className="flex justify-between items-center mb-1.5">
              <label className="block text-xs font-bold text-slate-700">2. Ground-Truth Reference Transcript</label>
              <button onClick={() => setReferenceText(sampleRef)} className="text-xs font-bold text-sky-600 hover:underline">
                Load Sample Reference
              </button>
            </div>
            <textarea
              value={referenceText}
              onChange={(e) => setReferenceText(e.target.value)}
              rows={4}
              placeholder="Enter exact ground-truth transcript text here..."
              className="w-full p-4 rounded-2xl border border-slate-200 text-xs sm:text-sm font-mono text-slate-800 focus:ring-2 focus:ring-sky-500"
            />
          </div>

          <button
            onClick={handleBenchmark}
            disabled={loading}
            className="w-full py-4 px-6 rounded-2xl bg-sky-600 hover:bg-sky-500 text-white font-extrabold text-sm shadow-xl hover:shadow-2xl transition-all flex items-center justify-center space-x-2 disabled:opacity-50 cursor-pointer"
          >
            <Zap className="w-5 h-5 fill-current" />
            <span>{loading ? "Running Multi-Engine Comparison Pass..." : "Run Multi-Engine STT Benchmark"}</span>
          </button>
          {error && <div className="p-4 rounded-2xl bg-rose-50 text-rose-700 text-xs font-bold border border-rose-200">{error}</div>}
        </div>

        {results && (
          <div className="pt-6 border-t border-slate-100 space-y-6">
            <div className="flex justify-between items-center">
              <h2 className="text-lg font-black text-slate-900">Benchmark Metric Results</h2>
              <span className="px-3 py-1 bg-slate-100 text-slate-700 rounded-full text-xs font-bold">
                Audio Duration: {results.audio_duration_sec}s
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
              {results.results?.map((res: any, idx: number) => (
                <div key={idx} className="p-6 rounded-3xl bg-slate-50 border border-slate-200/80 space-y-4 shadow-sm hover:border-sky-300 transition-colors">
                  <div className="flex items-center justify-between">
                    <span className="font-black text-sky-700 text-lg">{res.model_name}</span>
                    <span className="p-2 rounded-xl bg-sky-100 text-sky-700"><Award className="w-4 h-4" /></span>
                  </div>

                  <div className="grid grid-cols-2 gap-3 text-xs">
                    <div className="p-3 bg-white rounded-xl border border-slate-200/60">
                      <div className="text-[10px] text-slate-400 font-bold uppercase">WER (Lower better)</div>
                      <div className="text-base font-black text-slate-900 mt-0.5">{res.wer}</div>
                    </div>
                    <div className="p-3 bg-white rounded-xl border border-slate-200/60">
                      <div className="text-[10px] text-slate-400 font-bold uppercase">CER</div>
                      <div className="text-base font-black text-slate-900 mt-0.5">{res.cer}</div>
                    </div>
                    <div className="p-3 bg-white rounded-xl border border-slate-200/60">
                      <div className="text-[10px] text-slate-400 font-bold uppercase">RTF Speed</div>
                      <div className="text-base font-black text-slate-900 mt-0.5">{res.rtf}</div>
                    </div>
                    <div className="p-3 bg-white rounded-xl border border-slate-200/60">
                      <div className="text-[10px] text-slate-400 font-bold uppercase">NER F1 Score</div>
                      <div className="text-base font-black text-slate-900 mt-0.5">{res.ner_f1}</div>
                    </div>
                  </div>

                  <div className="pt-2 text-xs italic text-slate-600 bg-white p-3 rounded-xl border border-slate-200/60 font-mono">
                    "{res.transcription_text}"
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
