"use client";

import { useState } from "react";
import { queryRAG, RAGResponse } from "@/lib/api";
import { MessageSquare, Send, Sparkles, BookOpen, Bot, User } from "lucide-react";

interface Message {
  role: "user" | "assistant";
  content: string;
  retrieved?: RAGResponse["retrieved_calls"];
}

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      content: "Hello! I am CallLens AI RAG Engine. Ask me anything about your stored customer calls, refund policy complaints, customer resolution history, or agent compliance.",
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
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Banner */}
      <div className="bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 text-white rounded-2xl p-6 shadow-xl flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight flex items-center space-x-2">
            <Sparkles className="w-6 h-6 text-sky-400" />
            <span>RAG Call Intelligence AI Chatbot</span>
          </h1>
          <p className="text-slate-300 mt-1 text-xs sm:text-sm">
            Semantic Vector Search (BAAI/bge-small-en-v1.5) & Multi-Provider LLM RAG Synthesis over MongoDB / SQLite database.
          </p>
        </div>
      </div>

      {/* Preset Suggestion Chips */}
      <div className="space-y-2">
        <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">Preset Query Suggestions</div>
        <div className="flex flex-wrap gap-2">
          {presets.map((p, idx) => (
            <button
              key={idx}
              onClick={() => handleSend(p)}
              className="text-xs px-3.5 py-2 rounded-xl bg-white border border-slate-200 text-slate-700 hover:border-sky-500 hover:text-sky-700 shadow-sm transition-all font-medium text-left"
            >
              💬 {p}
            </button>
          ))}
        </div>
      </div>

      {/* Chat Messages */}
      <div className="bg-white rounded-2xl p-6 shadow-sm border border-slate-200 min-h-[450px] flex flex-col justify-between">
        <div className="space-y-6 overflow-y-auto max-h-[500px] pr-2">
          {messages.map((m, idx) => (
            <div key={idx} className={`flex space-x-3 ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              {m.role === "assistant" && (
                <div className="w-8 h-8 rounded-full bg-sky-600 flex items-center justify-center text-white flex-shrink-0">
                  <Bot className="w-4 h-4" />
                </div>
              )}
              <div
                className={`max-w-[85%] p-4 rounded-2xl text-sm leading-relaxed ${
                  m.role === "user"
                    ? "bg-sky-600 text-white rounded-br-none shadow-md"
                    : "bg-slate-50 border border-slate-200 text-slate-800 rounded-bl-none space-y-3"
                }`}
              >
                <div>{m.content}</div>

                {m.retrieved && m.retrieved.length > 0 && (
                  <div className="pt-3 border-t border-slate-200/80 space-y-2">
                    <div className="text-xs font-bold text-slate-500 flex items-center space-x-1">
                      <BookOpen className="w-3.5 h-3.5" />
                      <span>Retrieved Source Call References</span>
                    </div>
                    <div className="grid grid-cols-1 gap-2">
                      {m.retrieved.map((r, i) => (
                        <div key={i} className="p-2.5 bg-white rounded-xl border border-slate-200 text-xs">
                          <div className="font-bold text-sky-700">Call #{r.conversation_id}</div>
                          <div className="text-slate-600">
                            Customer: <strong>{r.customer_name || "Valued Customer"}</strong> ({r.customer_id}) | Score: <strong>{r.overall_score}/100</strong>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
              {m.role === "user" && (
                <div className="w-8 h-8 rounded-full bg-slate-800 flex items-center justify-center text-white flex-shrink-0">
                  <User className="w-4 h-4" />
                </div>
              )}
            </div>
          ))}
          {loading && (
            <div className="flex items-center space-x-3 text-slate-500 text-xs italic">
              <Bot className="w-4 h-4 animate-spin text-sky-600" />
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
            placeholder="Ask a question about your call database..."
            className="flex-1 px-4 py-3 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-sky-500"
          />
          <button
            onClick={() => handleSend()}
            disabled={loading || !inputQuery.trim()}
            className="px-5 py-3 rounded-xl bg-sky-600 hover:bg-sky-500 text-white font-bold text-sm shadow-md disabled:opacity-50 transition-all flex items-center space-x-2"
          >
            <Send className="w-4 h-4" />
            <span className="hidden sm:inline">Ask AI</span>
          </button>
        </div>
      </div>
    </div>
  );
}
