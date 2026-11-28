"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  BarChart3,
  CheckCircle2,
  RefreshCw,
  Shuffle,
  WifiOff,
  PauseCircle,
  X,
} from "lucide-react";
import { useApp } from "@/context/AppContext";
import { ApiError, fetchGrammarOverview } from "@/lib/api";
import { OverviewResponse } from "@/lib/types";

const LEVELS = [
  { id: "beginner", label: "Beginner", sub: "A1–A2" },
  { id: "intermediate", label: "Intermediate", sub: "B1–B2" },
  { id: "advanced", label: "Advanced", sub: "C1+" },
  { id: "all", label: "All Levels", sub: "Mixed" },
] as const;

const COUNTS = [5, 10, 15, 20] as const;

const ROADMAP = [
  { title: "Grammar", state: "Active Now", active: true },
  { title: "Speaking", state: "Coming Soon", active: false },
  { title: "Writing", state: "Coming Soon", active: false },
  { title: "Reading", state: "Coming Soon", active: false },
  { title: "Listening", state: "Coming Soon", active: false },
  { title: "Books", state: "Coming Soon", active: false },
];

export default function HomePage() {
  const router = useRouter();
  const { token, user, apiStatus, refreshHealth, guestSolvedIds, setLoginModalOpen } = useApp();

  const [difficulty, setDifficulty] = useState<string>("beginner");
  const [selectedTopic, setSelectedTopic] = useState<string>("mix");
  const [questionLimit, setQuestionLimit] = useState<number>(5);
  const [includeSolved, setIncludeSolved] = useState<boolean>(false);

  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [showSummaryModal, setShowSummaryModal] = useState<boolean>(false);

  const loadOverview = useCallback(async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const data = await fetchGrammarOverview(difficulty, token);
      setOverview(data);
    } catch (err) {
      if (err instanceof ApiError && err.status === 503) {
        setErrorMsg("Web access is currently paused by the administrator. The Telegram bot remains online.");
      } else {
        setErrorMsg("Cannot reach your local laptop backend. Make sure the bot & Cloudflare Tunnel are running.");
      }
    } finally {
      setLoading(false);
    }
  }, [difficulty, token]);

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  const categories = useMemo(() => overview?.categories ?? [], [overview]);

  // Ensure selectedTopic remains valid when switching difficulty
  useEffect(() => {
    if (selectedTopic !== "mix" && categories.length > 0) {
      const exists = categories.some((c) => String(c.id) === selectedTopic);
      if (!exists) setSelectedTopic("mix");
    }
  }, [categories, selectedTopic]);

  const totalUnsolved = useMemo(
    () => categories.reduce((acc, c) => acc + c.unsolved, 0),
    [categories]
  );
  const totalAll = useMemo(
    () => categories.reduce((acc, c) => acc + c.total, 0),
    [categories]
  );

  const selectedCategoryInfo = useMemo(() => {
    if (selectedTopic === "mix") {
      return { name: "Mix All Categories", unsolved: totalUnsolved, total: totalAll };
    }
    const found = categories.find((c) => String(c.id) === selectedTopic);
    return found
      ? { name: found.name, unsolved: found.unsolved, total: found.total }
      : { name: "Mix All Categories", unsolved: totalUnsolved, total: totalAll };
  }, [selectedTopic, categories, totalUnsolved, totalAll]);

  const maxAvailable = includeSolved
    ? selectedCategoryInfo.total
    : selectedCategoryInfo.unsolved;

  function handleStartQuiz() {
    const effectiveLimit =
      questionLimit === 0 ? Math.max(maxAvailable, 1) : Math.min(questionLimit, Math.max(maxAvailable, 1));
    const params = new URLSearchParams({
      difficulty,
      topicId: selectedTopic,
      limit: String(effectiveLimit),
      includeSolved: includeSolved ? "1" : "0",
      label: selectedCategoryInfo.name,
    });
    router.push(`/quiz?${params.toString()}`);
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6 sm:py-10 lg:px-8">
      {/* Guest Notice Banner */}
      {!user && (
        <div className="mb-6 flex flex-col items-start justify-between gap-3 rounded-2xl border border-[var(--border)] bg-[var(--surface)] px-4 py-3 sm:flex-row sm:items-center">
          <div className="text-xs sm:text-sm text-[var(--ink-muted)]">
            <strong className="text-[var(--ink)]">Guest Mode:</strong> Practice freely right here.
            {guestSolvedIds.length > 0 && (
              <span> ({guestSolvedIds.length} solved locally in this browser.)</span>
            )}{" "}
            Sync with Telegram to save your progress permanently.
          </div>
          <button
            type="button"
            onClick={() => setLoginModalOpen(true)}
            className="shrink-0 rounded-full bg-[var(--cobalt-soft)] px-3.5 py-1.5 text-xs font-bold text-[var(--cobalt)] hover:opacity-90"
          >
            Sync via /weblogin
          </button>
        </div>
      )}

      {/* Offline / Paused Alert */}
      {(errorMsg || apiStatus === "offline" || apiStatus === "paused") && (
        <div className="mb-6 flex flex-col items-start justify-between gap-3 rounded-2xl border border-[var(--border)] bg-[var(--amber-soft)] px-4 py-3.5 text-[var(--amber)] sm:flex-row sm:items-center">
          <div className="flex items-center gap-2.5 text-xs sm:text-sm font-medium">
            {apiStatus === "paused" ? (
              <PauseCircle className="h-5 w-5 shrink-0" />
            ) : (
              <WifiOff className="h-5 w-5 shrink-0" />
            )}
            <span>{errorMsg || "Local laptop backend is offline or paused."}</span>
          </div>
          <button
            type="button"
            onClick={() => {
              refreshHealth();
              loadOverview();
            }}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-full bg-[var(--surface)] px-3.5 py-1.5 text-xs font-bold text-[var(--ink)] border border-[var(--border)]"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Retry
          </button>
        </div>
      )}

      {/* Main Split Workspace */}
      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12 lg:items-start lg:gap-12">
        {/* Left Column: Editorial Intro + Level & Count Controls */}
        <div className="space-y-7 lg:col-span-6">
          <div className="space-y-4">
            <span className="inline-flex items-center rounded-full bg-[var(--cobalt-soft)] px-3.5 py-1 text-[11px] font-bold tracking-wider uppercase text-[var(--cobalt)]">
              Grammar Studio • Synced with Bot
            </span>
            <h1 className="font-serif text-4xl leading-[1.08] tracking-tight text-[var(--ink)] sm:text-5xl lg:text-[54px]">
              Master Russian grammar, one case at a time.
            </h1>
            <p className="max-w-lg text-sm leading-relaxed text-[var(--ink-muted)] sm:text-base">
              Practice curated grammar drills by level and category. Solved questions are tracked
              automatically so you never repeat what you already know.
            </p>
          </div>

          {/* 1. Select Level */}
          <div className="space-y-2.5">
            <div className="text-[11px] font-bold tracking-wider uppercase text-[var(--ink-muted)]">
              1. Select Your Level
            </div>
            <div className="flex flex-wrap gap-2">
              {LEVELS.map((lvl) => {
                const active = difficulty === lvl.id;
                return (
                  <button
                    key={lvl.id}
                    type="button"
                    onClick={() => setDifficulty(lvl.id)}
                    className={`rounded-full px-4 py-2 text-xs sm:text-sm font-semibold transition border ${
                      active
                        ? "border-[var(--cobalt)] bg-[var(--cobalt)] text-white shadow-sm"
                        : "border-[var(--border)] bg-[var(--surface)] text-[var(--ink)] hover:bg-[var(--surface-muted)]"
                    }`}
                  >
                    {lvl.label}{" "}
                    <span className={active ? "opacity-80" : "text-[var(--ink-muted)]"}>
                      ({lvl.sub})
                    </span>
                  </button>
                );
              })}
            </div>
          </div>

          {/* 2. Questions Per Session */}
          <div className="space-y-2.5">
            <div className="text-[11px] font-bold tracking-wider uppercase text-[var(--ink-muted)]">
              2. Questions Per Session
            </div>
            <div className="flex flex-wrap gap-2">
              {COUNTS.map((n) => {
                const active = questionLimit === n;
                return (
                  <button
                    key={n}
                    type="button"
                    onClick={() => setQuestionLimit(n)}
                    className={`rounded-full px-4 py-2 text-xs sm:text-sm font-semibold transition border ${
                      active
                        ? "border-[var(--ink)] bg-[var(--ink)] text-[var(--surface)]"
                        : "border-[var(--border)] bg-[var(--surface)] text-[var(--ink)] hover:bg-[var(--surface-muted)]"
                    }`}
                  >
                    {n} Questions
                  </button>
                );
              })}
              <button
                type="button"
                onClick={() => setQuestionLimit(0)}
                className={`rounded-full px-4 py-2 text-xs sm:text-sm font-semibold transition border ${
                  questionLimit === 0
                    ? "border-[var(--ink)] bg-[var(--ink)] text-[var(--surface)]"
                    : "border-[var(--border)] bg-[var(--surface)] text-[var(--ink)] hover:bg-[var(--surface-muted)]"
                }`}
              >
                All Available
              </button>
            </div>
          </div>

          {/* Available Questions Trigger */}
          <div>
            <button
              type="button"
              onClick={() => setShowSummaryModal(true)}
              className="inline-flex items-center gap-2 rounded-xl border border-[var(--border)] bg-[var(--surface)] px-4 py-2.5 text-xs sm:text-sm font-semibold text-[var(--ink)] transition hover:bg-[var(--surface-muted)]"
            >
              <BarChart3 className="h-4 w-4 text-[var(--cobalt)]" />
              <span>Available Questions Breakdown</span>
            </button>
          </div>
        </div>

        {/* Right Column: Category Deck Card */}
        <div className="lg:col-span-6">
          <div className="rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-5 shadow-sm sm:p-7">
            <div className="mb-4 flex items-center justify-between gap-2">
              <h2 className="text-lg font-bold text-[var(--ink)] sm:text-xl">
                Choose a Grammar Category
              </h2>
              <span className="text-xs font-semibold text-[var(--cobalt)]">
                {totalUnsolved} new / {totalAll} total
              </span>
            </div>

            {loading ? (
              <div className="space-y-3 py-4">
                {[1, 2, 3, 4].map((i) => (
                  <div
                    key={i}
                    className="h-16 animate-pulse rounded-2xl bg-[var(--surface-muted)]"
                  />
                ))}
              </div>
            ) : categories.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-[var(--border)] bg-[var(--surface-muted)] p-6 text-center text-sm text-[var(--ink-muted)]">
                No questions found for this level yet. Try another level or upload questions in the
                bot&apos;s Admin Panel.
              </div>
            ) : (
              <div className="space-y-2.5">
                {categories.map((cat) => {
                  const active = selectedTopic === String(cat.id);
                  return (
                    <button
                      key={cat.id}
                      type="button"
                      onClick={() => setSelectedTopic(String(cat.id))}
                      className={`flex w-full items-center justify-between rounded-2xl border px-4 py-3.5 text-left transition ${
                        active
                          ? "border-[var(--cobalt)] bg-[var(--cobalt-soft)]"
                          : "border-transparent bg-[var(--surface-muted)] hover:border-[var(--border)]"
                      }`}
                    >
                      <div>
                        <div className="text-sm font-bold text-[var(--ink)] sm:text-base">
                          {cat.name}
                        </div>
                        <div className="text-xs text-[var(--ink-muted)]">
                          {cat.unsolved} unsolved • {cat.total} total
                        </div>
                      </div>
                      <span
                        className={`rounded-full border px-3 py-1 text-xs font-semibold ${
                          active
                            ? "border-[var(--cobalt)] bg-[var(--surface)] text-[var(--cobalt)]"
                            : "border-[var(--border)] bg-[var(--surface)] text-[var(--ink)]"
                        }`}
                      >
                        {cat.unsolved} new
                      </span>
                    </button>
                  );
                })}

                {/* Mix All Categories */}
                <button
                  type="button"
                  onClick={() => setSelectedTopic("mix")}
                  className={`flex w-full items-center justify-between rounded-2xl border px-4 py-3.5 text-left transition ${
                    selectedTopic === "mix"
                      ? "border-[var(--cobalt)] bg-[var(--cobalt-soft)]"
                      : "border-transparent bg-[var(--surface-muted)] hover:border-[var(--border)]"
                  }`}
                >
                  <div className="flex items-center gap-2.5">
                    <Shuffle className="h-4 w-4 text-[var(--cobalt)]" />
                    <div>
                      <div className="text-sm font-bold text-[var(--ink)] sm:text-base">
                        Mix All Categories
                      </div>
                      <div className="text-xs text-[var(--ink-muted)]">
                        Randomized cross-category drill
                      </div>
                    </div>
                  </div>
                  <span
                    className={`rounded-full border px-3 py-1 text-xs font-semibold ${
                      selectedTopic === "mix"
                        ? "border-[var(--cobalt)] bg-[var(--surface)] text-[var(--cobalt)]"
                        : "border-[var(--border)] bg-[var(--surface)] text-[var(--ink)]"
                    }`}
                  >
                    {totalUnsolved} new
                  </span>
                </button>
              </div>
            )}

            {/* Practice Solved Toggle */}
            {selectedCategoryInfo.total > 0 && selectedCategoryInfo.unsolved === 0 && (
              <div className="mt-4 flex items-center justify-between rounded-xl bg-[var(--green-soft)] px-4 py-3 text-xs text-[var(--green)]">
                <span className="flex items-center gap-1.5 font-semibold">
                  <CheckCircle2 className="h-4 w-4" />
                  All questions solved here!
                </span>
                <label className="flex cursor-pointer items-center gap-1.5 font-bold">
                  <input
                    type="checkbox"
                    checked={includeSolved}
                    onChange={(e) => setIncludeSolved(e.target.checked)}
                    className="accent-[var(--green)]"
                  />
                  Practice again
                </label>
              </div>
            )}

            {selectedCategoryInfo.unsolved > 0 && selectedCategoryInfo.unsolved < selectedCategoryInfo.total && (
              <label className="mt-4 flex cursor-pointer items-center gap-2 text-xs font-medium text-[var(--ink-muted)]">
                <input
                  type="checkbox"
                  checked={includeSolved}
                  onChange={(e) => setIncludeSolved(e.target.checked)}
                  className="accent-[var(--cobalt)]"
                />
                Include already solved questions ({selectedCategoryInfo.total} total)
              </label>
            )}

            {/* Start Quiz CTA */}
            <button
              type="button"
              disabled={loading || maxAvailable === 0}
              onClick={handleStartQuiz}
              className="mt-5 flex w-full items-center justify-center gap-2 rounded-2xl bg-[var(--cobalt)] px-5 py-3.5 text-sm font-bold text-white shadow-sm transition hover:bg-[var(--cobalt-hover)] disabled:cursor-not-allowed disabled:opacity-50"
            >
              <span>
                Start{" "}
                {questionLimit === 0
                  ? `${maxAvailable}-Question`
                  : `${Math.min(questionLimit, maxAvailable)}-Question`}{" "}
                Quiz
              </span>
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Bottom Module Roadmap */}
      <section id="roadmap" className="mt-12">
        <h3 className="mb-3 text-[11px] font-bold tracking-wider uppercase text-[var(--ink-muted)]">
          Learning Modules Roadmap
        </h3>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
          {ROADMAP.map((mod) => (
            <div
              key={mod.title}
              className={`rounded-2xl border px-4 py-3.5 transition ${
                mod.active
                  ? "border-[var(--cobalt)] bg-[var(--surface)]"
                  : "border-[var(--border)] bg-[var(--surface-muted)] opacity-80"
              }`}
            >
              <div
                className={`text-sm font-bold ${
                  mod.active ? "text-[var(--ink)]" : "text-[var(--ink-muted)]"
                }`}
              >
                {mod.title}
              </div>
              <div
                className={`mt-0.5 text-xs font-medium ${
                  mod.active ? "text-[var(--cobalt)]" : "text-[var(--ink-muted)]"
                }`}
              >
                {mod.state}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Available Questions Modal */}
      {showSummaryModal && overview?.summary && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs">
          <div className="w-full max-w-lg rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 shadow-2xl">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-[var(--ink)]">Available Grammar Questions</h3>
              <button
                type="button"
                onClick={() => setShowSummaryModal(false)}
                className="rounded-lg p-1.5 text-[var(--ink-muted)] hover:bg-[var(--surface-muted)]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="mt-4 grid grid-cols-3 gap-2.5 text-center">
              <div className="rounded-xl bg-[var(--surface-muted)] p-3">
                <div className="text-xs text-[var(--ink-muted)]">Beginner</div>
                <div className="text-lg font-bold text-[var(--ink)]">
                  {overview.summary.by_difficulty.beginner}
                </div>
              </div>
              <div className="rounded-xl bg-[var(--surface-muted)] p-3">
                <div className="text-xs text-[var(--ink-muted)]">Intermediate</div>
                <div className="text-lg font-bold text-[var(--ink)]">
                  {overview.summary.by_difficulty.intermediate}
                </div>
              </div>
              <div className="rounded-xl bg-[var(--surface-muted)] p-3">
                <div className="text-xs text-[var(--ink-muted)]">Advanced</div>
                <div className="text-lg font-bold text-[var(--ink)]">
                  {overview.summary.by_difficulty.advanced}
                </div>
              </div>
            </div>

            <div className="mt-4 max-h-64 space-y-2 overflow-y-auto pr-1">
              {Object.entries(overview.summary.by_category).map(([catName, info]) => (
                <div
                  key={catName}
                  className="flex items-center justify-between rounded-xl border border-[var(--border)] px-3.5 py-2.5 text-sm"
                >
                  <span className="font-semibold text-[var(--ink)]">{catName}</span>
                  <span className="text-xs text-[var(--ink-muted)]">
                    <strong className="text-[var(--cobalt)]">{info.unsolved}</strong> new /{" "}
                    {info.total} total
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
