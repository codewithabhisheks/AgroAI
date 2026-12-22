"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowLeft, MessageCircle } from "lucide-react";

type HistoryItem = {
  question: string;
  answer: string;
  createdAt: string;
};

export default function HistoryPage() {
  const [history, setHistory] = useState<HistoryItem[]>([]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      try {
        const saved: unknown = JSON.parse(localStorage.getItem("kisan-ai-history") || "[]");
        if (Array.isArray(saved)) setHistory(saved as HistoryItem[]);
      } catch {
        setHistory([]);
      }
    }, 0);
    return () => window.clearTimeout(timer);
  }, []);

  function clearHistory() {
    localStorage.removeItem("kisan-ai-history");
    setHistory([]);
  }

  return (
    <main className="min-h-screen bg-[#f5f8f3] px-4 py-6 text-gray-900 sm:px-6">
      <div className="mx-auto max-w-2xl">
        <Link href="/dashboard" className="inline-flex items-center gap-2 rounded-xl px-2 py-2 text-sm font-semibold text-[#176b3a] hover:bg-white">
          <ArrowLeft size={18} /> Dashboard
        </Link>
        <header className="mt-4 flex items-center justify-between rounded-3xl bg-white p-5">
          <div>
            <h1 className="text-2xl font-bold">Recent questions</h1>
            <p className="mt-1 text-sm text-gray-500">Saved only in this browser.</p>
          </div>
          {history.length > 0 && (
            <button type="button" onClick={clearHistory} className="rounded-lg px-3 py-2 text-sm font-semibold text-red-700 hover:bg-red-50">
              Clear
            </button>
          )}
        </header>

        {history.length === 0 ? (
          <section className="mt-5 rounded-3xl border border-green-100 bg-white p-8 text-center">
            <MessageCircle className="mx-auto text-[#176b3a]" size={30} />
            <p className="mt-3 font-semibold">No saved questions yet</p>
            <p className="mt-1 text-sm text-gray-500">Your completed Plant Doctor questions will appear here.</p>
            <Link href="/plant-doctor" className="mt-4 inline-block rounded-xl bg-[#176b3a] px-4 py-2 font-semibold text-white">Ask Kisan AI</Link>
          </section>
        ) : (
          <ul className="mt-5 space-y-3">
            {history.map((item, index) => (
              <li key={`${item.createdAt}-${index}`} className="rounded-2xl border border-green-100 bg-white p-5">
                <p className="text-xs text-gray-500">{new Date(item.createdAt).toLocaleString()}</p>
                <h2 className="mt-2 font-semibold">{item.question}</h2>
                <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-gray-600">{item.answer}</p>
              </li>
            ))}
          </ul>
        )}
      </div>
    </main>
  );
}
