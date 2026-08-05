"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, useEffect } from "react";
import { checkHealth, API_BASE_URL } from "../lib/api";
import { Mic, History, MessageSquare, Sliders, Activity, ActivityIcon, CheckCircle2, AlertCircle } from "lucide-react";

export function Navbar() {
  const pathname = usePathname();
  const [isHealthy, setIsHealthy] = useState<boolean | null>(null);

  useEffect(() => {
    async function verify() {
      try {
        const data = await checkHealth();
        setIsHealthy(data.status === "healthy");
      } catch {
        setIsHealthy(false);
      }
    }
    verify();
    const timer = setInterval(verify, 15000);
    return () => clearInterval(timer);
  }, []);

  const navItems = [
    { href: "/", label: "Evaluation Dashboard", icon: Mic },
    { href: "/history", label: "Customer History", icon: History },
    { href: "/chat", label: "RAG AI Chatbot", icon: MessageSquare },
    { href: "/rubrics", label: "QA Rubrics", icon: Sliders },
    { href: "/benchmark", label: "STT Benchmark", icon: Activity },
  ];

  return (
    <header className="sticky top-0 z-50 bg-slate-900/90 backdrop-blur-md border-b border-slate-800 shadow-lg">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        {/* Brand Logo */}
        <Link href="/" className="flex items-center space-x-3 group">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-sky-500 via-indigo-500 to-sky-400 flex items-center justify-center shadow-lg shadow-sky-500/20 group-hover:scale-105 transition-transform duration-200">
            <Mic className="w-5 h-5 text-white" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <span className="font-black text-xl tracking-tight bg-gradient-to-r from-white via-slate-100 to-sky-300 bg-clip-text text-transparent">
                CallLens
              </span>
              <span className="px-2 py-0.5 rounded-full text-[10px] font-extrabold uppercase bg-sky-500/10 text-sky-400 border border-sky-500/20">
                PRO
              </span>
            </div>
            <span className="text-[11px] block text-slate-400 font-medium tracking-wide">
              CS Intelligence & Quality Scoring
            </span>
          </div>
        </Link>

        {/* Nav Items */}
        <nav className="flex items-center space-x-1 sm:space-x-2">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center space-x-2 px-3.5 py-2 rounded-xl text-xs font-bold transition-all duration-200 ${
                  isActive
                    ? "bg-sky-600 text-white shadow-md shadow-sky-600/30"
                    : "text-slate-300 hover:bg-slate-800/80 hover:text-white"
                }`}
              >
                <Icon className={`w-4 h-4 ${isActive ? "text-white" : "text-slate-400"}`} />
                <span className="hidden lg:inline">{item.label}</span>
              </Link>
            );
          })}
        </nav>

        {/* Backend Status Dot */}
        <div className="hidden sm:flex items-center space-x-2 px-3 py-1.5 rounded-full bg-slate-800/80 border border-slate-700/60 text-xs">
          <span className="relative flex h-2 w-2">
            <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${
              isHealthy ? "bg-emerald-400" : (isHealthy === false ? "bg-rose-400" : "bg-amber-400")
            }`} />
            <span className={`relative inline-flex rounded-full h-2 w-2 ${
              isHealthy ? "bg-emerald-500" : (isHealthy === false ? "bg-rose-500" : "bg-amber-500")
            }`} />
          </span>
          <span className="text-[11px] font-semibold text-slate-300">
            {isHealthy ? "API Ready" : (isHealthy === false ? "API Offline" : "Connecting...")}
          </span>
        </div>
      </div>
    </header>
  );
}
