"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  BookOpen,
  Eye,
  FileSpreadsheet,
  Globe,
  KeyRound,
  Megaphone,
  Power,
  RefreshCw,
  Send,
  ShieldAlert,
  ShieldCheck,
  Users,
} from "lucide-react";
import { useApp } from "@/context/AppContext";
import {
  ApiError,
  fetchAdminAnalytics,
  sendAdminBroadcast,
  toggleAdminWebApi,
  uploadAdminExcel,
} from "@/lib/api";
import { AdminAnalyticsResponse } from "@/lib/types";

export default function AdminPage() {
  const { token, user, setLoginModalOpen, refreshHealth } = useApp();

  const [analytics, setAnalytics] = useState<AdminAnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [togglingWeb, setTogglingWeb] = useState(false);

  const [excelFile, setExcelFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadReport, setUploadReport] = useState<{
    added: number;
    updated: number;
    skipped: number;
    errors: string[];
  } | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const [broadcastText, setBroadcastText] = useState("");
  const [broadcasting, setBroadcasting] = useState(false);
  const [broadcastResult, setBroadcastResult] = useState<{
    sent: number;
    failed: number;
    total: number;
  } | null>(null);
  const [broadcastError, setBroadcastError] = useState<string | null>(null);

  const loadAnalytics = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const data = await fetchAdminAnalytics(token);
      setAnalytics(data);
    } catch (err) {
      if (err instanceof ApiError && err.status === 403) {
        setError("Access Denied: Your Telegram ID is not in ADMIN_IDS.");
      } else {
        setError(err instanceof Error ? err.message : "Failed to load admin analytics.");
      }
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    if (token && user?.is_admin) {
      loadAnalytics();
    }
  }, [token, user?.is_admin, loadAnalytics]);

  async function handleToggleWeb() {
    if (!token) return;
    setTogglingWeb(true);
    try {
      const res = await toggleAdminWebApi(token);
      setAnalytics((prev) => (prev ? { ...prev, web_enabled: res.web_enabled } : prev));
      await refreshHealth();
    } finally {
      setTogglingWeb(false);
    }
  }

  async function handleExcelUpload(e: React.FormEvent) {
    e.preventDefault();
    if (!token || !excelFile) return;
    setUploading(true);
    setUploadError(null);
    setUploadReport(null);
    try {
      const res = await uploadAdminExcel(token, excelFile);
      setUploadReport(res);
      setExcelFile(null);
      loadAnalytics();
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  }

  async function handleBroadcast(e: React.FormEvent) {
    e.preventDefault();
    if (!token || !broadcastText.trim()) return;
    setBroadcasting(true);
    setBroadcastError(null);
    setBroadcastResult(null);
    try {
      const res = await sendAdminBroadcast(token, broadcastText.trim());
      setBroadcastResult(res);
      setBroadcastText("");
    } catch (err) {
      setBroadcastError(err instanceof Error ? err.message : "Broadcast failed.");
    } finally {
      setBroadcasting(false);
    }
  }

  if (!user || !token) {
    return (
      <div className="mx-auto max-w-xl px-4 py-14">
        <div className="rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-8 text-center shadow-sm">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[var(--cobalt-soft)] text-[var(--cobalt)]">
            <KeyRound className="h-6 w-6" />
          </div>
          <h1 className="mt-4 font-serif text-3xl text-[var(--ink)]">Administrator Sign-In</h1>
          <p className="mt-2 text-sm text-[var(--ink-muted)]">
            Sign in with an administrator Telegram account via <code className="font-mono">/weblogin</code> or open inside Telegram Mini App.
          </p>
          <button
            type="button"
            onClick={() => setLoginModalOpen(true)}
            className="mt-6 rounded-xl bg-[var(--cobalt)] px-5 py-2.5 text-sm font-bold text-white"
          >
            Login via /weblogin
          </button>
        </div>
      </div>
    );
  }

  if (!user.is_admin || error?.startsWith("Access Denied")) {
    return (
      <div className="mx-auto max-w-xl px-4 py-14">
        <div className="rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-8 text-center shadow-sm">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[var(--red-soft)] text-[var(--red)]">
            <ShieldAlert className="h-6 w-6" />
          </div>
          <h1 className="mt-4 font-serif text-3xl text-[var(--ink)]">Access Denied</h1>
          <p className="mt-2 text-sm text-[var(--ink-muted)]">
            Telegram ID <span className="font-mono font-semibold">{user.telegram_id}</span> does not have administrator permissions.
          </p>
        </div>
      </div>
    );
  }

  const maxDailyTotal = Math.max(
    1,
    ...(analytics?.daily_visits.map((d) => d.total) ?? [1])
  );
  const totalSourceVisits =
    (analytics?.source_breakdown.web ?? 0) + (analytics?.source_breakdown.mini_app ?? 0);
  const webPct =
    totalSourceVisits > 0
      ? Math.round(((analytics?.source_breakdown.web ?? 0) / totalSourceVisits) * 100)
      : 0;
  const miniAppPct = totalSourceVisits > 0 ? 100 - webPct : 0;

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[var(--cobalt-soft)] text-[var(--cobalt)]">
            <ShieldCheck className="h-6 w-6" />
          </div>
          <div>
            <h1 className="font-serif text-3xl text-[var(--ink)] sm:text-4xl">
              Admin Control Center
            </h1>
            <p className="text-xs text-[var(--ink-muted)]">
              Visitor analytics, question bank management &amp; Telegram broadcast
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          {analytics && (
            <button
              type="button"
              disabled={togglingWeb}
              onClick={handleToggleWeb}
              className={`inline-flex items-center gap-2 rounded-full border px-4 py-2 text-xs font-bold transition ${
                analytics.web_enabled
                  ? "border-[var(--green)] bg-[var(--green-soft)] text-[var(--green)]"
                  : "border-[var(--red)] bg-[var(--red-soft)] text-[var(--red)]"
              }`}
            >
              <Power className="h-3.5 w-3.5" />
              <span>Web API: {analytics.web_enabled ? "ON" : "OFF"}</span>
            </button>
          )}
          <button
            type="button"
            onClick={loadAnalytics}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-full border border-[var(--border)] bg-[var(--surface)] px-4 py-2 text-xs font-semibold text-[var(--ink)] hover:bg-[var(--surface-muted)]"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="mt-6 rounded-2xl bg-[var(--red-soft)] px-4 py-3 text-sm font-medium text-[var(--red)]">
          {error}
        </div>
      )}

      {!analytics && loading ? (
        <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 animate-pulse rounded-2xl bg-[var(--surface)]" />
          ))}
        </div>
      ) : analytics ? (
        <>
          {/* KPI Grid */}
          <div className="mt-7 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5">
              <div className="flex items-center justify-between text-xs font-semibold text-[var(--ink-muted)]">
                <span>Unique Visitors</span>
                <Globe className="h-4 w-4 text-[var(--cobalt)]" />
              </div>
              <div className="mt-2 text-3xl font-bold text-[var(--ink)]">
                {analytics.unique_visitors}
              </div>
              <div className="mt-1 text-xs text-[var(--ink-muted)]">
                {analytics.unique_today} unique today
              </div>
            </div>

            <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5">
              <div className="flex items-center justify-between text-xs font-semibold text-[var(--ink-muted)]">
                <span>Total Page Visits</span>
                <Eye className="h-4 w-4 text-[var(--cobalt)]" />
              </div>
              <div className="mt-2 text-3xl font-bold text-[var(--ink)]">
                {analytics.total_visits}
              </div>
              <div className="mt-1 text-xs text-[var(--ink-muted)]">
                {analytics.visits_today} today • {analytics.visits_7d} in 7d
              </div>
            </div>

            <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5">
              <div className="flex items-center justify-between text-xs font-semibold text-[var(--ink-muted)]">
                <span>Registered Users</span>
                <Users className="h-4 w-4 text-[var(--cobalt)]" />
              </div>
              <div className="mt-2 text-3xl font-bold text-[var(--ink)]">
                {analytics.total_users}
              </div>
              <div className="mt-1 text-xs text-[var(--ink-muted)]">
                {analytics.active_users_7d} active in last 7 days
              </div>
            </div>

            <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5">
              <div className="flex items-center justify-between text-xs font-semibold text-[var(--ink-muted)]">
                <span>Quizzes &amp; Questions</span>
                <Activity className="h-4 w-4 text-[var(--cobalt)]" />
              </div>
              <div className="mt-2 text-3xl font-bold text-[var(--ink)]">
                {analytics.total_quizzes}
              </div>
              <div className="mt-1 text-xs text-[var(--ink-muted)]">
                Avg {analytics.avg_quiz_accuracy}% • {analytics.total_questions} questions
              </div>
            </div>
          </div>

          {/* Traffic Chart + Source Split */}
          <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-12">
            <div className="rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-6 lg:col-span-8">
              <div className="flex items-center justify-between">
                <h2 className="flex items-center gap-2 text-base font-bold text-[var(--ink)]">
                  <BarChart3 className="h-4 w-4 text-[var(--cobalt)]" />
                  Last 7 Days Visitor Traffic
                </h2>
                <span className="text-xs text-[var(--ink-muted)]">Total / Unique</span>
              </div>

              <div className="mt-6 flex h-44 items-end gap-3">
                {analytics.daily_visits.map((day) => {
                  const pct = Math.max(8, Math.round((day.total / maxDailyTotal) * 100));
                  return (
                    <div key={day.date} className="flex flex-1 flex-col items-center gap-2">
                      <div className="text-[11px] font-semibold text-[var(--ink-muted)]">
                        {day.total}/{day.unique}
                      </div>
                      <div className="flex h-28 w-full items-end justify-center rounded-xl bg-[var(--surface-muted)] p-1">
                        <div
                          className="w-full rounded-lg bg-[var(--cobalt)] transition-all"
                          style={{ height: `${day.total === 0 ? 4 : pct}%` }}
                        />
                      </div>
                      <div className="text-[10px] font-medium text-[var(--ink-muted)]">
                        {day.date.slice(5)}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-6 lg:col-span-4">
              <h2 className="flex items-center gap-2 text-base font-bold text-[var(--ink)]">
                <BookOpen className="h-4 w-4 text-[var(--cobalt)]" />
                Traffic &amp; Categories
              </h2>

              <div className="mt-4 space-y-3">
                <div className="rounded-2xl bg-[var(--surface-muted)] p-3.5">
                  <div className="flex justify-between text-xs font-semibold text-[var(--ink)]">
                    <span>Browser Web</span>
                    <span>{analytics.source_breakdown.web} ({webPct}%)</span>
                  </div>
                  <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-[var(--surface)]">
                    <div className="h-full bg-[var(--cobalt)]" style={{ width: `${webPct}%` }} />
                  </div>
                  <div className="mt-3 flex justify-between text-xs font-semibold text-[var(--ink)]">
                    <span>Telegram Mini App</span>
                    <span>{analytics.source_breakdown.mini_app} ({miniAppPct}%)</span>
                  </div>
                  <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-[var(--surface)]">
                    <div className="h-full bg-[var(--green)]" style={{ width: `${miniAppPct}%` }} />
                  </div>
                </div>

                <div className="max-h-36 space-y-1.5 overflow-y-auto pr-1">
                  {Object.entries(analytics.category_questions).map(([cat, count]) => (
                    <div
                      key={cat}
                      className="flex items-center justify-between rounded-xl border border-[var(--border)] px-3 py-2 text-xs"
                    >
                      <span className="font-semibold text-[var(--ink)]">{cat}</span>
                      <span className="font-mono text-[var(--cobalt)]">{count}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Excel Upload + Broadcast */}
          <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
            {/* Excel Uploader */}
            <form
              onSubmit={handleExcelUpload}
              className="rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-6"
            >
              <h2 className="flex items-center gap-2 text-base font-bold text-[var(--ink)]">
                <FileSpreadsheet className="h-4 w-4 text-[var(--cobalt)]" />
                Upload Grammar Questions (.xlsx)
              </h2>
              <p className="mt-1 text-xs text-[var(--ink-muted)]">
                Upload a spreadsheet with <code className="font-mono">category</code>,{" "}
                <code className="font-mono">difficulty</code>,{" "}
                <code className="font-mono">question_text</code>, and{" "}
                <code className="font-mono">correct_option</code>.
              </p>

              <input
                type="file"
                accept=".xlsx,.xls"
                onChange={(e) => setExcelFile(e.target.files?.[0] || null)}
                className="mt-4 block w-full rounded-xl border border-[var(--border)] bg-[var(--surface-muted)] p-2.5 text-xs text-[var(--ink)] file:mr-3 file:rounded-lg file:border-0 file:bg-[var(--cobalt)] file:px-3 file:py-1.5 file:text-xs file:font-bold file:text-white"
              />

              {uploadError && (
                <p className="mt-3 rounded-xl bg-[var(--red-soft)] px-3 py-2 text-xs font-medium text-[var(--red)]">
                  {uploadError}
                </p>
              )}
              {uploadReport && (
                <div className="mt-3 rounded-xl bg-[var(--green-soft)] px-3 py-2 text-xs font-semibold text-[var(--green)]">
                  Added: {uploadReport.added} • Updated: {uploadReport.updated} • Skipped:{" "}
                  {uploadReport.skipped}
                </div>
              )}

              <button
                type="submit"
                disabled={!excelFile || uploading}
                className="mt-4 inline-flex items-center gap-2 rounded-xl bg-[var(--cobalt)] px-4 py-2.5 text-xs font-bold text-white disabled:opacity-50"
              >
                <FileSpreadsheet className="h-4 w-4" />
                <span>{uploading ? "Importing..." : "Import Question Bank"}</span>
              </button>
            </form>

            {/* Broadcast Notification */}
            <form
              onSubmit={handleBroadcast}
              className="rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-6"
            >
              <h2 className="flex items-center gap-2 text-base font-bold text-[var(--ink)]">
                <Megaphone className="h-4 w-4 text-[var(--cobalt)]" />
                Broadcast to Telegram Users
              </h2>
              <p className="mt-1 text-xs text-[var(--ink-muted)]">
                Send a notification message directly to all {analytics.total_users} registered bot
                user(s).
              </p>

              <textarea
                rows={3}
                value={broadcastText}
                onChange={(e) => setBroadcastText(e.target.value)}
                placeholder="Write your announcement..."
                className="mt-4 w-full rounded-xl border border-[var(--border)] bg-[var(--bg)] p-3 text-sm text-[var(--ink)] outline-none focus:border-[var(--cobalt)]"
              />

              {broadcastError && (
                <p className="mt-2 rounded-xl bg-[var(--red-soft)] px-3 py-2 text-xs font-medium text-[var(--red)]">
                  {broadcastError}
                </p>
              )}
              {broadcastResult && (
                <div className="mt-2 rounded-xl bg-[var(--green-soft)] px-3 py-2 text-xs font-semibold text-[var(--green)]">
                  Delivered: {broadcastResult.sent} / {broadcastResult.total} (Failed/Blocked:{" "}
                  {broadcastResult.failed})
                </div>
              )}

              <button
                type="submit"
                disabled={broadcasting || !broadcastText.trim()}
                className="mt-3 inline-flex items-center gap-2 rounded-xl bg-[var(--ink)] px-4 py-2.5 text-xs font-bold text-[var(--surface)] disabled:opacity-50"
              >
                <Send className="h-3.5 w-3.5" />
                <span>{broadcasting ? "Sending..." : "Send Broadcast"}</span>
              </button>
            </form>
          </div>
        </>
      ) : null}
    </div>
  );
}
