"use client";

import React, { useState } from "react";
import { X, KeyRound, CheckCircle2 } from "lucide-react";
import { useApp } from "@/context/AppContext";

export function LoginModal() {
  const { isLoginModalOpen, setLoginModalOpen, loginWithCode } = useApp();
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  if (!isLoginModalOpen) return null;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await loginWithCode(code.trim());
      setCode("");
      setLoginModalOpen(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid code. Try /weblogin again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs">
      <div className="w-full max-w-md rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 shadow-2xl">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--cobalt-soft)] text-[var(--cobalt)]">
              <KeyRound className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-[var(--ink)]">Sync with Telegram</h2>
              <p className="text-xs text-[var(--ink-muted)]">Save solved questions across web & bot</p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setLoginModalOpen(false)}
            className="rounded-lg p-1.5 text-[var(--ink-muted)] hover:bg-[var(--surface-muted)]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-5 rounded-xl border border-[var(--border)] bg-[var(--surface-muted)] p-4 text-sm text-[var(--ink)]">
          <ol className="list-inside list-decimal space-y-1.5 text-xs sm:text-sm">
            <li>Open the <strong>Russian Unlocked</strong> Telegram bot.</li>
            <li>
              Send the command <code className="rounded bg-[var(--surface)] px-1.5 py-0.5 font-mono font-semibold text-[var(--cobalt)]">/weblogin</code>.
            </li>
            <li>Enter the 6-digit code below.</li>
          </ol>
        </div>

        <form onSubmit={handleSubmit} className="mt-4 space-y-3">
          <input
            type="text"
            inputMode="numeric"
            maxLength={8}
            value={code}
            onChange={(e) => setCode(e.target.value)}
            placeholder="Enter 6-digit code (e.g. 482910)"
            className="w-full rounded-xl border border-[var(--border)] bg-[var(--bg)] px-4 py-3 text-center font-mono text-lg tracking-widest text-[var(--ink)] outline-none focus:border-[var(--cobalt)]"
            required
          />

          {error && (
            <p className="rounded-lg bg-[var(--red-soft)] px-3 py-2 text-xs font-medium text-[var(--red)]">
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={loading || code.trim().length < 4}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--cobalt)] px-4 py-3 text-sm font-bold text-white transition hover:opacity-95 disabled:opacity-50"
          >
            <CheckCircle2 className="h-4 w-4" />
            <span>{loading ? "Verifying..." : "Connect & Save Progress"}</span>
          </button>
        </form>
      </div>
    </div>
  );
}
