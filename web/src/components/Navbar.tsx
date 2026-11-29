"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BookOpen, Moon, Sun, User, Sparkles, LogOut, ExternalLink, ShieldCheck } from "lucide-react";
import { useApp } from "@/context/AppContext";

export function Navbar() {
  const pathname = usePathname();
  const { theme, toggleTheme, user, apiStatus, setLoginModalOpen, logout } = useApp();
  const botUsername = process.env.NEXT_PUBLIC_BOT_USERNAME;

  const statusBadge = {
    checking: { label: "Connecting...", dot: "bg-amber-500", box: "bg-[var(--amber-soft)] text-[var(--amber)]" },
    connected: { label: "Local API Connected", dot: "bg-emerald-500", box: "bg-[var(--green-soft)] text-[var(--green)]" },
    paused: { label: "Web Access Paused", dot: "bg-amber-500", box: "bg-[var(--amber-soft)] text-[var(--amber)]" },
    offline: { label: "Laptop API Offline", dot: "bg-red-500", box: "bg-[var(--red-soft)] text-[var(--red)]" },
  }[apiStatus];

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-[var(--border)] bg-[var(--bg)]/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <Link href="/" className="flex items-baseline gap-2.5 group">
              <span className="font-serif text-2xl tracking-tight text-[var(--ink)] sm:text-[26px]">
                Russian Unlocked
              </span>
              <span className="hidden text-xs font-medium text-[var(--ink-muted)] md:inline">
                Русский без границ
              </span>
            </Link>
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            {/* Connection status pill */}
            <div
              className={`hidden items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold sm:inline-flex ${statusBadge.box}`}
            >
              <span className={`h-2 w-2 rounded-full ${statusBadge.dot}`} />
              {statusBadge.label}
            </div>

            {/* Desktop Nav links */}
            <nav className="hidden items-center gap-5 px-2 md:flex">
              <Link
                href="/"
                className={`text-sm font-semibold transition-colors ${
                  pathname === "/" || pathname.startsWith("/quiz")
                    ? "text-[var(--ink)]"
                    : "text-[var(--ink-muted)] hover:text-[var(--ink)]"
                }`}
              >
                Grammar
              </Link>
              <Link
                href="/profile"
                className={`text-sm font-semibold transition-colors ${
                  pathname === "/profile"
                    ? "text-[var(--ink)]"
                    : "text-[var(--ink-muted)] hover:text-[var(--ink)]"
                }`}
              >
                My Profile
              </Link>
              {user?.is_admin && (
                <Link
                  href="/admin"
                  className={`inline-flex items-center gap-1 text-sm font-semibold transition-colors ${
                    pathname === "/admin"
                      ? "text-[var(--cobalt)]"
                      : "text-[var(--ink-muted)] hover:text-[var(--ink)]"
                  }`}
                >
                  <ShieldCheck className="h-4 w-4" />
                  Admin
                </Link>
              )}
            </nav>

            {/* Dark / Light Mode Toggle */}
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Toggle color theme"
              className="inline-flex h-9 w-9 items-center justify-center rounded-full border border-[var(--border)] bg-[var(--surface)] text-[var(--ink)] transition hover:bg-[var(--surface-muted)]"
            >
              {theme === "light" ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            </button>

            {/* Sync / Auth button */}
            {user ? (
              <div className="flex items-center gap-1.5">
                <Link
                  href="/profile"
                  className="inline-flex items-center gap-1.5 rounded-full border border-[var(--border)] bg-[var(--surface)] px-3 py-1.5 text-xs font-semibold text-[var(--ink)] hover:bg-[var(--surface-muted)]"
                >
                  <User className="h-3.5 w-3.5 text-[var(--cobalt)]" />
                  <span className="max-w-[100px] truncate">
                    {user.username ? `@${user.username}` : user.full_name || "Synced"}
                  </span>
                </Link>
                <button
                  type="button"
                  onClick={logout}
                  title="Disconnect Telegram sync"
                  className="inline-flex h-8 w-8 items-center justify-center rounded-full border border-[var(--border)] bg-[var(--surface)] text-[var(--ink-muted)] hover:text-[var(--red)]"
                >
                  <LogOut className="h-3.5 w-3.5" />
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={() => setLoginModalOpen(true)}
                className="inline-flex items-center gap-1.5 rounded-full bg-[var(--ink)] px-3.5 py-1.5 text-xs font-semibold text-[var(--surface)] transition hover:opacity-90"
              >
                <span>Sync Telegram</span>
              </button>
            )}

            {botUsername ? (
              <a
                href={`https://t.me/${botUsername}`}
                target="_blank"
                rel="noopener noreferrer"
                className="hidden items-center gap-1 rounded-full border border-[var(--border)] bg-[var(--surface)] px-3 py-1.5 text-xs font-semibold text-[var(--ink)] hover:bg-[var(--surface-muted)] lg:inline-flex"
              >
                <span>Bot</span>
                <ExternalLink className="h-3 w-3" />
              </a>
            ) : null}
          </div>
        </div>
      </header>

      {/* Mobile & Telegram Mini App Bottom Navigation */}
      <nav className="fixed bottom-3 left-4 right-4 z-40 mx-auto flex max-w-md items-center justify-around rounded-2xl border border-[var(--border)] bg-[var(--surface)]/95 px-4 py-2.5 shadow-lg backdrop-blur-md md:hidden">
        <Link
          href="/"
          className={`flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
            pathname === "/" || pathname.startsWith("/quiz")
              ? "bg-[var(--cobalt-soft)] text-[var(--cobalt)]"
              : "text-[var(--ink-muted)]"
          }`}
        >
          <BookOpen className="h-4 w-4" />
          <span>Grammar</span>
        </Link>
        <Link
          href="/profile"
          className={`flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
            pathname === "/profile"
              ? "bg-[var(--cobalt-soft)] text-[var(--cobalt)]"
              : "text-[var(--ink-muted)]"
          }`}
        >
          <User className="h-4 w-4" />
          <span>Profile</span>
        </Link>
        <Link
          href="/#roadmap"
          className="flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold text-[var(--ink-muted)]"
        >
          <Sparkles className="h-4 w-4" />
          <span>Soon</span>
        </Link>
        {user?.is_admin && (
          <Link
            href="/admin"
            className={`flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
              pathname === "/admin"
                ? "bg-[var(--cobalt-soft)] text-[var(--cobalt)]"
                : "text-[var(--ink-muted)]"
            }`}
          >
            <ShieldCheck className="h-4 w-4" />
            <span>Admin</span>
          </Link>
        )}
      </nav>
    </>
  );
}
