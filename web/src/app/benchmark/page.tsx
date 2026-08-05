"use client";

import { useState } from "react";
import { API_BASE_URL } from "@/lib/api";
import { Activity, Zap, Play, FileText } from "lucide-react";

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
    <div className="space-y-8 max-w-4xl mx-auto">
      <div className="bg-slate-900 text-white rounded-2xl p-6 sm:p-8 shadow-xl">
        <h1 className="text-3xl font-extrabold tracking-tight flex items-center space-x-3">
          <Activity className="w-8 h-8 text-sky-400" />
          <span>Multi-Engine STT Benchmarking</span>
        </h1>
        <p className="text-slate-300 mt-2 text-sm">
          Compare Word Error Rate (WER), Character Error Rate (CER), Real-Time Factor (RTF), Semantic Similarity, and NER-F1 across <code className="text-sky-300">faster-whisper</code> and <code className="text-sky-300">whisper.cpp</code> engines.
        </p>
      </div>

      <div className="bg-white rounded-2xl p-6 sm:p-8 shadow-sm border border-slate-200 space-y-6">
        <div className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">1. Benchmark Audio File (.wav, .mp3)</label>
            <input
              type="file"
              accept="audio/*"
              onChange={(e) => setAudioFile(e.target.files?.[0] || null)}
              className="w-full text-sm text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-sky-50 file:text-sky-700 hover:file:bg-sky-100"
            />
          </div>

          <div>
            <div className="flex justify-between items-center mb-1">
              <label className="block text-xs font-semibold text-slate-600">2. Ground-Truth Reference Transcript</label>
              <button onClick={() => setReferenceText(sampleRef)} className="text-xs text-sky-600 hover:underline font-medium">
                Load Sample Reference
              </button>
            </div>
            <textarea
              value={referenceText}
              onChange={(e) => setReferenceText(e.target.value)}
              rows={4}
              placeholder="Enter exact ground-truth transcript text here to evaluate STT candidates against..."
              className="w-full p-4 rounded-xl border border-slate-200 text-sm font-mono"
            />
          </div>

          <button
            onClick={handleBenchmark}
            disabled={loading}
            className="w-full py-3.5 px-6 rounded-xl bg-sky-600 hover:bg-sky-500 text-white font-bold text-sm shadow-md transition-all flex items-center justify-center space-x-2 disabled:opacity-50"
          >
            <Zap className="w-4 h-4 fill-current" />
            <span>{loading ? "Running Multi-Engine Comparison..." : "Run Multi-Engine STT Benchmark"}</span>
          </button>
          {error && <div className="p-4 rounded-xl bg-rose-50 text-rose-700 text-sm font-semibold border border-rose-200">{error}</div>}
        </div>

        {results && (
          <div className="pt-6 border-t border-slate-100 space-y-6">
            <h2 className="text-lg font-bold text-slate-900">Benchmark Metric Results (Audio Duration: {results.audio_duration_sec}s)</h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {results.results?.map((res: any, idx: number) => (
                <div key={idx} className="p-5 rounded-2xl bg-slate-50 border border-slate-200 space-y-3">
                  <div className="font-extrabold text-sky-700 text-base">{res.model_name}</div>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    <div>WER (Lower better): <strong className="text-slate-900">{res.wer}</strong></div>
                    <div>CER: <strong className="text-slate-900">{res.cer}</strong></div>
                    <div>RTF (Lower faster): <strong className="text-slate-900">{res.rtf}</strong></div>
                    <div>NER F1 Score: <strong className="text-slate-900">{res.ner_f1}</strong></div>
                  </div>
                  <div className="pt-2 text-xs italic text-slate-500 border-t border-slate-200">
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
