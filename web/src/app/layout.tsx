import "./globals.css";
import { Navbar } from "@/components/Navbar";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "CallLens — CS Conversation & STT Evaluation Platform",
  description: "Automated Call Quality Scoring, PII Redaction, Customer History, RAG Analytics Chatbot & STT Benchmarking",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen flex flex-col bg-slate-50 text-slate-900 antialiased">
        <Navbar />
        <main className="flex-1 max-w-7xl w-full mx-auto p-4 sm:p-6 lg:p-8">
          {children}
        </main>
        <footer className="bg-slate-900 text-slate-400 py-6 text-center text-sm border-t border-slate-800">
          CallLens CS Conversation & STT Evaluation Platform — Ready for Render & Vercel
        </footer>
      </body>
    </html>
  );
}
