"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  RotateCcw,
  Trophy,
  XCircle,
} from "lucide-react";
import { useApp } from "@/context/AppContext";
import {
  completeQuiz,
  markQuestionDone,
  startQuiz,
  submitQuizAnswer,
} from "@/lib/api";
import { AnswerResponse, QuizQuestion } from "@/lib/types";

function QuizContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { token, user, guestSolvedIds, addGuestSolvedId, setLoginModalOpen } = useApp();

  const difficulty = searchParams.get("difficulty") || "beginner";
  const topicIdParam = searchParams.get("topicId") || "mix";
  const limit = Number(searchParams.get("limit") || "5");
  const includeSolved = searchParams.get("includeSolved") === "1";
  const label = searchParams.get("label") || "Grammar";

  const [questions, setQuestions] = useState<QuizQuestion[]>([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [textInput, setTextInput] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [answerResult, setAnswerResult] = useState<AnswerResponse | null>(null);
  const [selectedOption, setSelectedOption] = useState<string | null>(null);
  const [markedDone, setMarkedDone] = useState(false);

  const [correctCount, setCorrectCount] = useState(0);
  const [answersLog, setAnswersLog] = useState<
    { question_id: number; submitted_answer: string; is_correct: boolean }[]
  >([]);
  const [startTime, setStartTime] = useState<number>(Date.now());
  const [completed, setCompleted] = useState(false);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);

  const loadQuiz = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const topicId = topicIdParam === "mix" ? null : Number(topicIdParam);
      const res = await startQuiz(
        {
          difficulty,
          topic_id: topicId,
          limit: Number.isFinite(limit) && limit > 0 ? limit : 5,
          include_solved: includeSolved,
          guest_excluded_ids: guestSolvedIds,
        },
        token
      );
      setQuestions(res.questions);
      setCurrentIndex(0);
      setCorrectCount(0);
      setAnswersLog([]);
      setAnswerResult(null);
      setSelectedOption(null);
      setTextInput("");
      setMarkedDone(false);
      setCompleted(false);
      setStartTime(Date.now());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load quiz.");
    } finally {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [difficulty, topicIdParam, limit, includeSolved, token]);

  useEffect(() => {
    loadQuiz();
  }, [loadQuiz]);

  const currentQuestion = questions[currentIndex];

  async function handleSubmitAnswer(value: string) {
    if (!currentQuestion || submitting || answerResult) return;
    setSubmitting(true);
    setSelectedOption(value);
    try {
      const res = await submitQuizAnswer(currentQuestion.id, value, token);
      setAnswerResult(res);
      if (res.is_correct) {
        setCorrectCount((c) => c + 1);
        setMarkedDone(true);
        if (!user) {
          addGuestSolvedId(currentQuestion.id);
        }
      }
      setAnswersLog((prev) => [
        ...prev,
        {
          question_id: currentQuestion.id,
          submitted_answer: value,
          is_correct: res.is_correct,
        },
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit answer.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleManualMarkDone() {
    if (!currentQuestion) return;
    if (token) {
      await markQuestionDone(currentQuestion.id, token);
    } else {
      addGuestSolvedId(currentQuestion.id);
    }
    setMarkedDone(true);
  }

  async function handleNext() {
    if (currentIndex + 1 < questions.length) {
      setCurrentIndex((i) => i + 1);
      setAnswerResult(null);
      setSelectedOption(null);
      setTextInput("");
      setMarkedDone(false);
    } else {
      const elapsed = Math.max(1, (Date.now() - startTime) / 1000);
      setElapsedSeconds(elapsed);
      setCompleted(true);
      try {
        await completeQuiz(
          {
            topic_id: topicIdParam === "mix" ? null : Number(topicIdParam),
            category: label,
            difficulty,
            total_questions: questions.length,
            correct_answers: correctCount,
            time_elapsed_seconds: elapsed,
            answers_data: answersLog,
          },
          token
        );
      } catch {
        // Non-blocking
      }
    }
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12">
        <div className="h-72 animate-pulse rounded-3xl border border-[var(--border)] bg-[var(--surface)]" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-12 text-center">
        <div className="rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-8">
          <p className="text-sm font-medium text-[var(--red)]">{error}</p>
          <Link
            href="/"
            className="mt-5 inline-flex items-center gap-2 rounded-xl bg-[var(--cobalt)] px-5 py-2.5 text-sm font-bold text-white"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to Grammar Studio
          </Link>
        </div>
      </div>
    );
  }

  if (questions.length === 0) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-12 text-center">
        <div className="rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-8">
          <h2 className="font-serif text-3xl text-[var(--ink)]">All caught up!</h2>
          <p className="mt-2 text-sm text-[var(--ink-muted)]">
            No unsolved questions remain in this selection.
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <button
              type="button"
              onClick={() => {
                const p = new URLSearchParams(searchParams.toString());
                p.set("includeSolved", "1");
                router.replace(`/quiz?${p.toString()}`);
              }}
              className="inline-flex items-center gap-2 rounded-xl bg-[var(--cobalt)] px-5 py-2.5 text-sm font-bold text-white"
            >
              <RotateCcw className="h-4 w-4" />
              Practice Solved Again
            </button>
            <Link
              href="/"
              className="inline-flex items-center gap-2 rounded-xl border border-[var(--border)] bg-[var(--surface-muted)] px-5 py-2.5 text-sm font-semibold text-[var(--ink)]"
            >
              Back to Studio
            </Link>
          </div>
        </div>
      </div>
    );
  }

  if (completed) {
    const accuracy = Math.round((correctCount / questions.length) * 100);
    return (
      <div className="mx-auto max-w-2xl px-4 py-10">
        <div className="rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-7 shadow-sm sm:p-10">
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[var(--cobalt-soft)] text-[var(--cobalt)]">
              <Trophy className="h-6 w-6" />
            </div>
            <div>
              <h1 className="font-serif text-3xl text-[var(--ink)]">Quiz Completed!</h1>
              <p className="text-xs font-medium text-[var(--ink-muted)]">
                {label} • {difficulty.charAt(0).toUpperCase() + difficulty.slice(1)}
              </p>
            </div>
          </div>

          <div className="mt-6 grid grid-cols-3 gap-3">
            <div className="rounded-2xl bg-[var(--surface-muted)] p-4 text-center">
              <div className="text-xs text-[var(--ink-muted)]">Score</div>
              <div className="mt-1 text-2xl font-bold text-[var(--ink)]">
                {correctCount}/{questions.length}
              </div>
            </div>
            <div className="rounded-2xl bg-[var(--surface-muted)] p-4 text-center">
              <div className="text-xs text-[var(--ink-muted)]">Accuracy</div>
              <div className="mt-1 text-2xl font-bold text-[var(--cobalt)]">{accuracy}%</div>
            </div>
            <div className="rounded-2xl bg-[var(--surface-muted)] p-4 text-center">
              <div className="text-xs text-[var(--ink-muted)]">Time</div>
              <div className="mt-1 text-2xl font-bold text-[var(--ink)]">
                {Math.round(elapsedSeconds)}s
              </div>
            </div>
          </div>

          {!user && (
            <div className="mt-6 flex flex-col items-start justify-between gap-3 rounded-2xl border border-[var(--border)] bg-[var(--cobalt-soft)] p-4 sm:flex-row sm:items-center">
              <p className="text-xs font-medium text-[var(--ink)]">
                Want to save this score and sync solved questions with your Telegram bot?
              </p>
              <button
                type="button"
                onClick={() => setLoginModalOpen(true)}
                className="shrink-0 rounded-xl bg-[var(--cobalt)] px-4 py-2 text-xs font-bold text-white"
              >
                Sync via /weblogin
              </button>
            </div>
          )}

          <div className="mt-7 flex flex-wrap gap-3">
            <button
              type="button"
              onClick={loadQuiz}
              className="inline-flex flex-1 items-center justify-center gap-2 rounded-2xl bg-[var(--cobalt)] px-5 py-3 text-sm font-bold text-white"
            >
              <RotateCcw className="h-4 w-4" />
              New Quiz
            </button>
            <Link
              href="/"
              className="inline-flex flex-1 items-center justify-center gap-2 rounded-2xl border border-[var(--border)] bg-[var(--surface-muted)] px-5 py-3 text-sm font-bold text-[var(--ink)]"
            >
              Back to Studio
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const options = [
    { key: "A", value: currentQuestion.option_a },
    { key: "B", value: currentQuestion.option_b },
    { key: "C", value: currentQuestion.option_c },
    { key: "D", value: currentQuestion.option_d },
  ].filter((o) => Boolean(o.value));

  const isMcq =
    currentQuestion.question_type === "mcq" || currentQuestion.question_type === "audio_mcq";

  const progressPct = Math.round(((currentIndex + (answerResult ? 1 : 0)) / questions.length) * 100);

  return (
    <div className="mx-auto max-w-3xl px-4 py-6 sm:px-6 sm:py-10">
      {/* Top Quiz Header */}
      <div className="mb-5 flex items-center justify-between gap-2">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 rounded-full border border-[var(--border)] bg-[var(--surface)] px-3.5 py-1.5 text-xs font-semibold text-[var(--ink)] hover:bg-[var(--surface-muted)]"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Exit
        </Link>
        <div className="text-center text-xs font-semibold text-[var(--ink-muted)] sm:text-sm">
          {currentQuestion.category} •{" "}
          {currentQuestion.difficulty.charAt(0).toUpperCase() + currentQuestion.difficulty.slice(1)}
        </div>
        <span className="rounded-full bg-[var(--cobalt-soft)] px-3.5 py-1.5 text-xs font-bold text-[var(--cobalt)]">
          {currentIndex + 1} / {questions.length}
        </span>
      </div>

      {/* Progress Bar */}
      <div className="mb-6 h-1.5 w-full overflow-hidden rounded-full bg-[var(--surface-muted)]">
        <div
          className="h-full rounded-full bg-[var(--cobalt)] transition-all duration-300"
          style={{ width: `${progressPct}%` }}
        />
      </div>

      {/* Question Card */}
      <div className="rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-6 shadow-sm sm:p-9">
        <p className="text-xs font-semibold uppercase tracking-wider text-[var(--ink-muted)]">
          {isMcq ? "Choose the correct option" : "Type your answer in Russian"}
        </p>

        <h2 className="mt-3 font-serif text-2xl leading-snug text-[var(--ink)] sm:text-4xl">
          {currentQuestion.question_text}
        </h2>

        {/* MCQ Options */}
        {isMcq ? (
          <div className="mt-6 space-y-3">
            {options.map((opt) => {
              const isSelected = selectedOption === opt.key;
              const isCorrectOption =
                answerResult &&
                answerResult.correct_answer.trim().toUpperCase() === opt.key;
              const isWrongSelection =
                answerResult && isSelected && !answerResult.is_correct;

              let cardClass =
                "border-[var(--border)] bg-[var(--surface-muted)] hover:border-[var(--cobalt)]";
              if (isCorrectOption) {
                cardClass = "border-2 border-[var(--green)] bg-[var(--green-soft)]";
              } else if (isWrongSelection) {
                cardClass = "border-2 border-[var(--red)] bg-[var(--red-soft)]";
              }

              return (
                <button
                  key={opt.key}
                  type="button"
                  disabled={Boolean(answerResult) || submitting}
                  onClick={() => handleSubmitAnswer(opt.key)}
                  className={`flex w-full items-center gap-3.5 rounded-2xl border px-4 py-3.5 text-left transition ${cardClass}`}
                >
                  <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-[var(--border)] bg-[var(--surface)] text-xs font-bold text-[var(--ink)]">
                    {opt.key}
                  </span>
                  <span className="text-sm font-semibold text-[var(--ink)] sm:text-base">
                    {opt.value}
                  </span>
                </button>
              );
            })}
          </div>
        ) : (
          /* Free-Text Russian Input */
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (textInput.trim()) handleSubmitAnswer(textInput.trim());
            }}
            className="mt-6 space-y-3"
          >
            <input
              type="text"
              value={textInput}
              disabled={Boolean(answerResult) || submitting}
              onChange={(e) => setTextInput(e.target.value)}
              placeholder="Type your Russian answer..."
              className="w-full rounded-2xl border border-[var(--border)] bg-[var(--bg)] px-4 py-3.5 text-base text-[var(--ink)] outline-none focus:border-[var(--cobalt)]"
              autoFocus
            />
            {!answerResult && (
              <button
                type="submit"
                disabled={submitting || !textInput.trim()}
                className="w-full rounded-2xl bg-[var(--cobalt)] px-5 py-3 text-sm font-bold text-white transition hover:bg-[var(--cobalt-hover)] disabled:opacity-50"
              >
                {submitting ? "Checking..." : "Check Answer"}
              </button>
            )}
          </form>
        )}

        {/* Instant Feedback & Explanation */}
        {answerResult && (
          <div className="mt-6 space-y-4">
            <div
              className={`rounded-2xl p-4 ${
                answerResult.is_correct
                  ? "bg-[var(--green-soft)] text-[var(--green)]"
                  : "bg-[var(--red-soft)] text-[var(--red)]"
              }`}
            >
              <div className="flex items-center gap-2 text-sm font-bold">
                {answerResult.is_correct ? (
                  <CheckCircle2 className="h-4 w-4 shrink-0" />
                ) : (
                  <XCircle className="h-4 w-4 shrink-0" />
                )}
                <span>{answerResult.feedback}</span>
              </div>
              {answerResult.explanation && (
                <p className="mt-2 text-xs leading-relaxed text-[var(--ink)] sm:text-sm">
                  {answerResult.explanation}
                </p>
              )}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3">
              <button
                type="button"
                disabled={markedDone}
                onClick={handleManualMarkDone}
                className={`inline-flex items-center gap-1.5 rounded-xl border px-4 py-2.5 text-xs font-bold transition ${
                  markedDone
                    ? "border-transparent bg-[var(--surface-muted)] text-[var(--ink-muted)]"
                    : "border-[var(--border)] bg-[var(--surface)] text-[var(--ink)] hover:bg-[var(--surface-muted)]"
                }`}
              >
                <CheckCircle2 className="h-4 w-4" />
                {markedDone ? "Marked as Done" : "Mark as Done"}
              </button>

              <button
                type="button"
                onClick={handleNext}
                className="inline-flex items-center gap-2 rounded-xl bg-[var(--cobalt)] px-5 py-2.5 text-sm font-bold text-white transition hover:bg-[var(--cobalt-hover)]"
              >
                <span>
                  {currentIndex + 1 >= questions.length ? "Finish Quiz" : "Next Question"}
                </span>
                <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default function QuizPage() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-3xl px-4 py-12">
          <div className="h-72 animate-pulse rounded-3xl border border-[var(--border)] bg-[var(--surface)]" />
        </div>
      }
    >
      <QuizContent />
    </Suspense>
  );
}
