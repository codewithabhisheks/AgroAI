"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowLeft, LoaderCircle, UserRound } from "lucide-react";

type SessionInfo = {
  authenticated: boolean;
  username?: string;
};
const loginUrl =
  process.env.NEXT_PUBLIC_KISAN_LOGIN_URL ?? "http://127.0.0.1:5000/login";

export default function ProfilePage() {
  const [session, setSession] = useState<SessionInfo | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetch("/api/session")
      .then(async (response) => {
        const payload = await response.json();
        if (response.status !== 401 && !response.ok) {
          throw new Error(payload.error || "Could not check the sign-in status.");
        }
        setSession(payload);
      })
      .catch(() => setError("Could not reach the AgroCare server. Check that the backend is running."));
  }, []);

  async function signOut() {
    setBusy(true);
    setError("");
    try {
      const response = await fetch("/api/logout", { method: "POST" });
      const payload = await response.json();
      if (!response.ok || !payload.success) throw new Error(payload.error || "Sign out failed.");
      setSession({ authenticated: false });
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Sign out failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="min-h-screen bg-[#f5f8f3] px-4 py-6 text-gray-900 sm:px-6">
      <div className="mx-auto max-w-xl">
        <Link href="/dashboard" className="inline-flex items-center gap-2 rounded-xl px-2 py-2 text-sm font-semibold text-[#176b3a] hover:bg-white">
          <ArrowLeft size={18} /> Dashboard
        </Link>
        <section className="mt-4 rounded-3xl border border-green-100 bg-white p-6 sm:p-8">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-green-50 text-[#176b3a]">
            <UserRound size={28} />
          </div>
          <h1 className="mt-4 text-2xl font-bold">Your profile</h1>
          {session === null && !error ? (
            <p className="mt-3 flex items-center gap-2 text-sm text-gray-500"><LoaderCircle size={16} className="animate-spin" /> Checking sign-in…</p>
          ) : session?.authenticated ? (
            <>
              <p className="mt-3 text-sm text-gray-600">Signed in as <strong>{session.username || "farmer"}</strong>.</p>
              <button
                type="button"
                onClick={() => void signOut()}
                disabled={busy}
                className="mt-5 rounded-xl border border-gray-200 px-4 py-2 text-sm font-semibold hover:bg-gray-50 disabled:opacity-60"
              >
                {busy ? "Signing out…" : "Sign out"}
              </button>
            </>
          ) : (
            <>
              <p className="mt-3 text-sm leading-6 text-gray-600">Sign in to use the Plant Doctor and crop guidance services.</p>
              <a href={loginUrl} className="mt-5 inline-block rounded-xl bg-[#176b3a] px-4 py-3 font-semibold text-white hover:bg-green-800">
                Sign in to AgroCare
              </a>
              <p className="mt-3 text-xs text-gray-500">After signing in, return to this app tab.</p>
            </>
          )}
          {error && <p role="alert" className="mt-4 text-sm text-red-700">{error}</p>}
        </section>
      </div>
    </main>
  );
}
