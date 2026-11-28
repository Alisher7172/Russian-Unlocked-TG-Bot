"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { RotateCcw, User, BookOpen, KeyRound } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { fetchProfile, resetSolvedQuestions } from "@/lib/api";
import { ProfileStats } from "@/lib/types";

export default function ProfilePage() {
  const {
    token,
    user,
    setLoginModalOpen,
    guestSolvedIds,
    clearGuestSolvedIds,
  } = useApp();

  const [stats, setStats] = useState<ProfileStats | null>(null);
  const [loading, setLoading] = useState(false);
  const [resetConfirm, setResetConfirm] = useState(false);

  const loadStats = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    try {
      const data = await fetchProfile(token);
      setStats(data);
    } catch {
      // ignore if offline
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    loadStats();
  }, [loadStats]);

  async function handleReset() {
    if (!token) return;
    await resetSolvedQuestions(token);
    setResetConfirm(false);
    loadStats();
  }

  if (!user || !token) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-12">
        <div className="rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-8 text-center shadow-sm">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[var(--cobalt-soft)] text-[var(--cobalt)]">
            <KeyRound className="h-6 w-6" />
          </div>
          <h1 className="mt-4 font-serif text-3xl text-[var(--ink)]">Sync Your Profile</h1>
          <p className="mt-2 text-sm text-[var(--ink-muted)]">
            You are currently practicing in Guest Mode ({guestSolvedIds.length} question(s) solved
            locally in this browser). Connect your Telegram account to save progress across devices.
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <button
              type="button"
              onClick={() => setLoginModalOpen(true)}
              className="rounded-xl bg-[var(--cobalt)] px-5 py-2.5 text-sm font-bold text-white"
            >
              Login via /weblogin
            </button>
            {guestSolvedIds.length > 0 && (
              <button
                type="button"
                onClick={clearGuestSolvedIds}
                className="rounded-xl border border-[var(--border)] bg-[var(--surface-muted)] px-5 py-2.5 text-sm font-semibold text-[var(--ink)]"
              >
                Clear Local Guest Progress
              </button>
            )}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[var(--cobalt-soft)] text-[var(--cobalt)]">
            <User className="h-6 w-6" />
          </div>
          <div>
            <h1 className="font-serif text-3xl text-[var(--ink)]">
              {user.full_name || user.username || "Learner Profile"}
            </h1>
            <p className="text-xs text-[var(--ink-muted)]">
              Synced with Telegram ID {user.telegram_id}
            </p>
          </div>
        </div>

        <Link
          href="/"
          className="inline-flex items-center gap-2 rounded-xl bg-[var(--cobalt)] px-4 py-2.5 text-xs font-bold text-white"
        >
          <BookOpen className="h-4 w-4" />
          Practice Grammar
        </Link>
      </div>

      {loading || !stats ? (
        <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-28 animate-pulse rounded-2xl bg-[var(--surface)]" />
          ))}
        </div>
      ) : (
        <>
          {/* Summary Stats */}
          <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5">
              <div className="text-xs font-semibold text-[var(--ink-muted)]">Quizzes Completed</div>
              <div className="mt-1 text-3xl font-bold text-[var(--ink)]">
                {stats.total_quizzes}
              </div>
            </div>
            <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5">
              <div className="text-xs font-semibold text-[var(--ink-muted)]">
                Questions Answered
              </div>
              <div className="mt-1 text-3xl font-bold text-[var(--ink)]">
                {stats.total_questions}
              </div>
            </div>
            <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5">
              <div className="text-xs font-semibold text-[var(--ink-muted)]">Overall Accuracy</div>
              <div className="mt-1 text-3xl font-bold text-[var(--cobalt)]">
                {stats.accuracy}%
              </div>
            </div>
          </div>

          {/* Grammar Mastery by Level */}
          <div className="mt-6 rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-lg font-bold text-[var(--ink)]">Grammar Mastery by Level</h2>
              {!resetConfirm ? (
                <button
                  type="button"
                  onClick={() => setResetConfirm(true)}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border)] px-3 py-1.5 text-xs font-semibold text-[var(--ink-muted)] hover:text-[var(--red)]"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                  Reset Solved Questions
                </button>
              ) : (
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={handleReset}
                    className="rounded-xl bg-[var(--red)] px-3 py-1.5 text-xs font-bold text-white"
                  >
                    Confirm Reset
                  </button>
                  <button
                    type="button"
                    onClick={() => setResetConfirm(false)}
                    className="rounded-xl border border-[var(--border)] px-3 py-1.5 text-xs font-semibold text-[var(--ink)]"
                  >
                    Cancel
                  </button>
                </div>
              )}
            </div>

            <div className="mt-5 space-y-4">
              {(["beginner", "intermediate", "advanced"] as const).map((lvl) => {
                const info = stats.grammar_progress[lvl] || { solved: 0, total: 0 };
                const pct = info.total > 0 ? Math.round((info.solved / info.total) * 100) : 0;
                return (
                  <div key={lvl} className="space-y-1.5">
                    <div className="flex justify-between text-xs font-semibold">
                      <span className="capitalize text-[var(--ink)]">{lvl}</span>
                      <span className="text-[var(--ink-muted)]">
                        {info.solved} / {info.total} solved ({pct}%)
                      </span>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-[var(--surface-muted)]">
                      <div
                        className="h-full rounded-full bg-[var(--cobalt)] transition-all"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
