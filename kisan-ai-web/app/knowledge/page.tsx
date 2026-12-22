"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { ArrowLeft, BookOpen, LoaderCircle } from "lucide-react";

type Evidence = {
  source_title: string;
  publisher?: string | null;
  publication_year?: number | null;
  page?: number | null;
  source_url?: string | null;
};

type Recommendation = {
  answer: string;
  evidence: Evidence[];
  confidence?: string;
};

export default function KnowledgePage() {
  const [soil, setSoil] = useState("black");
  const [season, setSeason] = useState("rabi");
  const [language, setLanguage] = useState("en-IN");
  const [result, setResult] = useState<Recommendation | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function getGuidance(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const response = await fetch("/api/recommend", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ soil, season, language }),
      });
      const payload = await response.json();
      if (response.status === 401) {
        setError("Sign in to your farmer account to request crop guidance.");
      } else if (!response.ok || !payload.success) {
        setError(payload.error || "Crop guidance is temporarily unavailable.");
      } else {
        setResult(payload);
      }
    } catch {
      setError("Could not reach the AgroCare server. Check that the backend is running.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="min-h-screen bg-[#f5f8f3] px-4 py-6 text-gray-900 sm:px-6">
      <div className="mx-auto max-w-2xl">
        <Link href="/dashboard" className="inline-flex items-center gap-2 rounded-xl px-2 py-2 text-sm font-semibold text-[#176b3a] hover:bg-white">
          <ArrowLeft size={18} /> Dashboard
        </Link>
        <header className="mt-4 rounded-3xl bg-[#176b3a] p-6 text-white">
          <BookOpen size={26} />
          <h1 className="mt-3 text-2xl font-bold">Crop Knowledge</h1>
          <p className="mt-2 text-sm leading-6 text-green-50">
            Get crop suitability guidance for your soil and season, grounded in reviewed agricultural sources.
          </p>
        </header>

        <form onSubmit={(event) => void getGuidance(event)} className="mt-5 space-y-4 rounded-3xl border border-green-100 bg-white p-5 sm:p-6">
          <label className="block text-sm font-semibold">
            Soil type
            <select value={soil} onChange={(event) => setSoil(event.target.value)} className="mt-2 block w-full rounded-xl border border-gray-200 bg-white px-3 py-3 font-normal">
              <option value="red">Red soil</option>
              <option value="black">Black soil</option>
              <option value="clay">Clay soil</option>
              <option value="sandy">Sandy soil</option>
            </select>
          </label>
          <label className="block text-sm font-semibold">
            Growing season
            <select value={season} onChange={(event) => setSeason(event.target.value)} className="mt-2 block w-full rounded-xl border border-gray-200 bg-white px-3 py-3 font-normal">
              <option value="kharif">Kharif</option>
              <option value="rabi">Rabi</option>
              <option value="summer">Summer</option>
            </select>
          </label>
          <label className="block text-sm font-semibold">
            Answer language
            <select value={language} onChange={(event) => setLanguage(event.target.value)} className="mt-2 block w-full rounded-xl border border-gray-200 bg-white px-3 py-3 font-normal">
              <option value="en-IN">English</option>
              <option value="kn-IN">ಕನ್ನಡ</option>
              <option value="te-IN">తెలుగు</option>
            </select>
          </label>
          <button disabled={busy} className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#176b3a] px-4 py-3 font-semibold text-white hover:bg-green-800 disabled:opacity-60">
            {busy && <LoaderCircle size={18} className="animate-spin" />}
            {busy ? "Checking verified sources…" : "Get crop guidance"}
          </button>
        </form>

        {error && (
          <div role="alert" className="mt-4 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
            <p>{error}</p>
            {error.startsWith("Sign in") && (
              <a className="mt-2 inline-block font-bold underline" href="http://127.0.0.1:5000/login" target="_blank" rel="noreferrer">Sign in to AgroCare</a>
            )}
          </div>
        )}

        {result && (
          <section aria-live="polite" className="mt-5 rounded-3xl border border-green-100 bg-white p-5 sm:p-6">
            <h2 className="font-bold">Guidance</h2>
            <p className="mt-3 whitespace-pre-wrap text-sm leading-7 text-gray-700">{result.answer}</p>
            {result.evidence.length > 0 && (
              <div className="mt-5 border-t border-gray-100 pt-4">
                <h3 className="text-sm font-bold text-[#176b3a]">Verified sources</h3>
                <ul className="mt-2 space-y-2">
                  {result.evidence.map((source, index) => (
                    <li key={`${source.source_title}-${index}`} className="text-sm text-gray-600">
                      {source.source_url ? (
                        <a href={source.source_url} target="_blank" rel="noreferrer" className="font-semibold text-[#176b3a] underline">{source.source_title}</a>
                      ) : <span className="font-semibold">{source.source_title}</span>}
                      {source.publisher ? ` · ${source.publisher}` : ""}
                      {source.publication_year ? ` · ${source.publication_year}` : ""}
                      {source.page ? ` · p. ${source.page}` : ""}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </section>
        )}
      </div>
    </main>
  );
}
