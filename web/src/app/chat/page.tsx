"use client";

import { useState } from "react";
import { queryRAG, RAGResponse } from "../../lib/api";
import { MessageSquare, Send, Sparkles, BookOpen, Bot, User, Cpu, ChevronRight } from "lucide-react";

interface Message {
  role: "user" | "assistant";
  content: string;
  retrieved?: RAGResponse["retrieved_calls"];
}

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      content: "Hello! I am CallLens AI RAG Intelligence Engine. Ask me anything about your stored customer calls, refund policy complaints, customer resolution history, or agent compliance.",
    },
  ]);
  const [inputQuery, setInputQuery] = useState("");
  const [loading, setLoading] = useState(false);

  const presets = [
    "Summarize common customer complaints regarding refund delays.",
    "Show me calls where the agent contradicted refund policy timelines.",
    "Find calls for customer 555-0198 or Sarah Jenkins and summarize their resolution status.",
  ];

  const handleSend = async (queryText?: string) => {
    const q = queryText || inputQuery;
    if (!q.trim() || loading) return;

    const userMsg: Message = { role: "user", content: q };
    setMessages((prev) => [...prev, userMsg]);
    if (!queryText) setInputQuery("");
    setLoading(true);

    try {
      const res = await queryRAG(q);
      const botMsg: Message = {
        role: "assistant",
        content: res.answer,
        retrieved: res.retrieved_calls,
      };
      setMessages((prev) => [...prev, botMsg]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: `Failed to query RAG Engine: ${err.message}` },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Banner */}
      <div className="bg-slate-900 text-white rounded-3xl p-6 sm:p-8 shadow-xl border border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-sky-500/10 border border-sky-500/20 text-sky-400 text-xs font-extrabold uppercase tracking-widest mb-2">
            <Sparkles className="w-3.5 h-3.5" />
            <span>Semantic Vector Search & Synthesis</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-black tracking-tight flex items-center space-x-2">
            <span>RAG Call Intelligence AI Chatbot</span>
          </h1>
          <p className="text-slate-300 mt-1 text-xs sm:text-sm max-w-2xl">
            Query stored customer calls, transcripts, sentiment trends, and policy compliance using BAAI/bge-small-en-v1.5 embeddings & LLMs.
          </p>
        </div>
      </div>

      {/* Preset Suggestion Chips */}
      <div className="space-y-2">
        <div className="text-xs font-extrabold uppercase tracking-wider text-slate-500">Analytics Prompts</div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          {presets.map((p, idx) => (
            <button
              key={idx}
              onClick={() => handleSend(p)}
              className="p-3.5 rounded-2xl bg-white border border-slate-200/80 text-slate-700 hover:border-sky-500 hover:text-sky-700 hover:shadow-md transition-all text-xs font-bold text-left flex items-start space-x-2 group"
            >
              <ChevronRight className="w-4 h-4 text-sky-500 group-hover:translate-x-1 transition-transform flex-shrink-0 mt-0.5" />
              <span>{p}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Chat Messages Window */}
      <div className="bg-white rounded-3xl p-6 sm:p-8 shadow-sm border border-slate-200/80 min-h-[500px] flex flex-col justify-between space-y-6">
        <div className="space-y-6 overflow-y-auto max-h-[550px] pr-2">
          {messages.map((m, idx) => (
            <div key={idx} className={`flex space-x-3.5 ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              {m.role === "assistant" && (
                <div className="w-9 h-9 rounded-2xl bg-gradient-to-tr from-sky-600 to-indigo-600 flex items-center justify-center text-white shadow-md flex-shrink-0 mt-1">
                  <Bot className="w-5 h-5" />
                </div>
              )}
              <div
                className={`max-w-[85%] p-5 rounded-3xl text-sm leading-relaxed ${
                  m.role === "user"
                    ? "bg-sky-600 text-white rounded-tr-none shadow-md font-medium"
                    : "bg-slate-50/90 border border-slate-200/80 text-slate-900 rounded-tl-none space-y-4 shadow-sm"
                }`}
              >
                <div>{m.content}</div>

                {m.retrieved && m.retrieved.length > 0 && (
                  <div className="pt-4 border-t border-slate-200/80 space-y-3">
                    <div className="text-xs font-extrabold text-slate-500 uppercase tracking-wider flex items-center space-x-1.5">
                      <BookOpen className="w-4 h-4 text-sky-600" />
                      <span>Retrieved Source Call References</span>
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                      {m.retrieved.map((r, i) => (
                        <div key={i} className="p-3 bg-white rounded-2xl border border-slate-200/80 text-xs shadow-sm space-y-1">
                          <div className="font-extrabold text-sky-700 flex justify-between items-center">
                            <span>Call #{r.conversation_id}</span>
                            <span className="px-2 py-0.5 bg-emerald-100 text-emerald-800 rounded-md text-[10px]">{r.overall_score}/100</span>
                          </div>
                          <div className="text-slate-600">
                            Customer: <strong>{r.customer_name || "Valued Customer"}</strong> ({r.customer_id})
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
              {m.role === "user" && (
                <div className="w-9 h-9 rounded-2xl bg-slate-900 flex items-center justify-center text-white shadow-md flex-shrink-0 mt-1">
                  <User className="w-5 h-5" />
                </div>
              )}
            </div>
          ))}
          {loading && (
            <div className="flex items-center space-x-3 text-slate-500 text-xs font-bold italic p-3 bg-slate-50 rounded-2xl border border-slate-200/60 max-w-md">
              <Bot className="w-5 h-5 animate-spin text-sky-600" />
              <span>RAG Engine searching vector index & synthesizing answer...</span>
            </div>
          )}
        </div>

        {/* Input Bar */}
        <div className="pt-4 border-t border-slate-100 flex space-x-3">
          <input
            type="text"
            value={inputQuery}
            onChange={(e) => setInputQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSend()}
            placeholder="Ask a question about customer call records or policy compliance..."
            className="flex-1 px-5 py-3.5 rounded-2xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-sky-500 shadow-inner"
          />
          <button
            onClick={() => handleSend()}
            disabled={loading || !inputQuery.trim()}
            className="px-6 py-3.5 rounded-2xl bg-sky-600 hover:bg-sky-500 text-white font-extrabold text-sm shadow-lg hover:shadow-xl disabled:opacity-50 transition-all flex items-center space-x-2"
          >
            <Send className="w-4 h-4" />
            <span className="hidden sm:inline">Ask CallLens AI</span>
          </button>
        </div>
      </div>
    </div>
  );
}
