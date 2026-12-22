"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { ArrowLeft, Leaf, LoaderCircle, Paperclip, Send } from "lucide-react";

type Evidence = {
  source_title: string;
  publisher?: string | null;
  publication_year?: number | null;
  page?: number | null;
  source_url?: string | null;
};

type ChatMessage = {
  role: "farmer" | "assistant";
  text: string;
  evidence?: Evidence[];
  attachment?: string;
  confidence?: string;
};

const languageOptions = [
  { value: "en-IN", label: "English" },
  { value: "kn-IN", label: "ಕನ್ನಡ" },
  { value: "te-IN", label: "తెలుగు" },
];
const loginUrl =
  process.env.NEXT_PUBLIC_KISAN_LOGIN_URL ?? "http://127.0.0.1:5000/login";

const quickQuestions = [
  "My tomato leaves are turning yellow",
  "How can I identify pests on my crop?",
  "What should I check before applying fertilizer?",
];

export default function PlantDoctorPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [question, setQuestion] = useState("");
  const [language, setLanguage] = useState("en-IN");
  const [image, setImage] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [needsSignIn, setNeedsSignIn] = useState(false);

  async function sendQuestion(event?: FormEvent<HTMLFormElement>, suggested?: string) {
    event?.preventDefault();
    const text = (suggested ?? question).trim();
    if ((!text && !image) || busy) return;

    setError("");
    setNeedsSignIn(false);
    setBusy(true);

    const formData = new FormData();
    formData.set("message", text);
    formData.set("language", language);
    if (image) formData.set("image", image);

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        body: formData,
      });
      const result = await response.json();

      if (response.status === 401) {
        setNeedsSignIn(true);
        setError("Sign in to your farmer account before asking Kisan AI.");
        return;
      }
      if (!response.ok || !result.success) {
        setError(result.error || result.reply || "Your question could not be answered. Please try again.");
        return;
      }

      const answer = String(result.answer ?? result.reply ?? "");
      const nextMessages: ChatMessage[] = [
        ...messages,
        { role: "farmer", text, attachment: image?.name },
        {
          role: "assistant",
          text: answer,
          evidence: Array.isArray(result.evidence) ? result.evidence : [],
          confidence: result.confidence,
        },
      ];
      setMessages(nextMessages);
      setQuestion("");
      setImage(null);
      const historyItem = {
        question: text || "Crop photo diagnosis",
        answer,
        createdAt: new Date().toISOString(),
      };
      try {
        const saved = JSON.parse(localStorage.getItem("kisan-ai-history") || "[]");
        const history = Array.isArray(saved) ? saved : [];
        localStorage.setItem(
          "kisan-ai-history",
          JSON.stringify([historyItem, ...history].slice(0, 30)),
        );
      } catch {
        setError("Your answer is ready, but this browser could not save it to local history.");
      }
    } catch {
      setError("Could not reach the AgroCare server. Check that the backend is running, then retry.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="min-h-screen bg-[#f5f8f3] px-4 pb-8 pt-5 text-gray-900 sm:px-6">
      <div className="mx-auto flex min-h-[calc(100vh-3.25rem)] w-full max-w-3xl flex-col">
        <header className="mb-5 flex items-center justify-between">
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-2 rounded-xl px-2 py-2 text-sm font-semibold text-[#176b3a] hover:bg-white"
          >
            <ArrowLeft size={18} />
            Dashboard
          </Link>
          <label className="flex items-center gap-2 rounded-xl border border-green-100 bg-white px-3 py-2 text-sm">
            <span className="sr-only">Answer language</span>
            <select
              aria-label="Answer language"
              className="bg-transparent font-medium outline-none"
              value={language}
              onChange={(event) => setLanguage(event.target.value)}
            >
              {languageOptions.map((option) => (
                <option key={option.value} value={option.value}>{option.label}</option>
              ))}
            </select>
          </label>
        </header>

        <section className="rounded-3xl bg-[#176b3a] p-5 text-white shadow-sm sm:p-7">
          <div className="flex items-center gap-3">
            <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-white/15">
              <Leaf size={23} />
            </span>
            <div>
              <h1 className="text-xl font-bold">Plant Doctor</h1>
              <p className="text-sm text-green-100">Ask about crop symptoms and farming questions</p>
            </div>
          </div>
          <p className="mt-4 max-w-2xl text-sm leading-6 text-green-50">
            Answers use reviewed agricultural sources. If no verified evidence is available, Kisan AI will say so rather than guess.
          </p>
        </section>

        <section
          aria-live="polite"
          aria-label="Conversation"
          className="mt-5 flex-1 space-y-4 rounded-3xl border border-green-100 bg-white p-4 sm:p-6"
        >
          {messages.length === 0 ? (
            <div className="py-3">
              <h2 className="font-semibold">What would you like help with?</h2>
              <p className="mt-1 text-sm text-gray-500">Choose a prompt or type your question below.</p>
              <div className="mt-4 flex flex-wrap gap-2">
                {quickQuestions.map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    disabled={busy}
                    onClick={() => void sendQuestion(undefined, prompt)}
                    className="rounded-full border border-green-100 bg-green-50 px-3 py-2 text-left text-sm text-[#176b3a] hover:bg-green-100 disabled:opacity-50"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((message, index) => (
              <article
                key={`${index}-${message.role}`}
                className={`max-w-[90%] rounded-2xl p-4 ${
                  message.role === "farmer"
                    ? "ml-auto bg-[#176b3a] text-white"
                    : "bg-[#f5f8f3] text-gray-800"
                }`}
              >
                <p className="whitespace-pre-wrap text-sm leading-6">{message.text}</p>
                {message.attachment && (
                  <p className="mt-2 text-xs opacity-80">Image: {message.attachment}</p>
                )}
                {message.role === "assistant" && message.evidence && message.evidence.length > 0 && (
                  <div className="mt-4 border-t border-gray-200 pt-3">
                    <h2 className="text-xs font-bold uppercase tracking-wide text-[#176b3a]">Sources</h2>
                    <ul className="mt-2 space-y-2">
                      {message.evidence.map((source, sourceIndex) => (
                        <li key={`${source.source_title}-${sourceIndex}`} className="text-xs text-gray-600">
                          {source.source_url ? (
                            <a
                              className="font-semibold text-[#176b3a] underline"
                              href={source.source_url}
                              target="_blank"
                              rel="noreferrer"
                            >
                              {source.source_title}
                            </a>
                          ) : (
                            <span className="font-semibold">{source.source_title}</span>
                          )}
                          {source.publisher ? ` · ${source.publisher}` : ""}
                          {source.publication_year ? ` · ${source.publication_year}` : ""}
                          {source.page ? ` · p. ${source.page}` : ""}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </article>
            ))
          )}
          {busy && (
            <div className="flex items-center gap-2 text-sm text-gray-500">
              <LoaderCircle className="animate-spin" size={17} />
              Checking verified agricultural sources…
            </div>
          )}
          {error && (
            <div role="alert" className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
              <p>{error}</p>
              {needsSignIn && (
                <a
                  className="mt-2 inline-block font-bold underline"
                  href={loginUrl}
                  target="_blank"
                  rel="noreferrer"
                >
                  Sign in to AgroCare
                </a>
              )}
            </div>
          )}
        </section>

        <form onSubmit={(event) => void sendQuestion(event)} className="mt-4 rounded-2xl border border-green-100 bg-white p-3 shadow-sm">
          {image && (
            <div className="mb-2 flex items-center justify-between rounded-lg bg-green-50 px-3 py-2 text-sm text-[#176b3a]">
              <span className="truncate">{image.name}</span>
              <button type="button" onClick={() => setImage(null)} className="ml-3 font-semibold" aria-label="Remove image">Remove</button>
            </div>
          )}
          <div className="flex items-end gap-2">
            <label className="flex h-11 w-11 shrink-0 cursor-pointer items-center justify-center rounded-xl text-[#176b3a] hover:bg-green-50" title="Attach crop image">
              <Paperclip size={20} />
              <span className="sr-only">Attach crop image</span>
              <input
                type="file"
                accept="image/*"
                className="sr-only"
                onChange={(event) => {
                  const file = event.target.files?.[0] ?? null;
                  if (file && file.size > 10 * 1024 * 1024) {
                    setError("Images must be 10 MB or smaller.");
                    event.target.value = "";
                    return;
                  }
                  setError("");
                  setImage(file);
                }}
              />
            </label>
            <label className="sr-only" htmlFor="question">Your crop question</label>
            <textarea
              id="question"
              rows={1}
              maxLength={4000}
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Describe the crop problem…"
              className="max-h-32 min-h-11 flex-1 resize-y rounded-xl border-0 px-3 py-3 text-sm outline-none placeholder:text-gray-400 focus:ring-2 focus:ring-green-200"
            />
            <button
              type="submit"
              disabled={busy || (!question.trim() && !image)}
              className="flex h-11 shrink-0 items-center gap-2 rounded-xl bg-[#176b3a] px-4 font-semibold text-white hover:bg-green-800 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Send size={17} />
              <span className="hidden sm:inline">Ask</span>
            </button>
          </div>
        </form>
        <p className="mt-2 text-center text-xs text-gray-500">
          Do not rely on an AI response as a substitute for local agricultural or emergency advice.
        </p>
      </div>
    </main>
  );
}
