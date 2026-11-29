"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import { authWithBotCode, authWithTelegram, checkHealth, fetchMe, recordVisit } from "@/lib/api";
import { TelegramUser } from "@/lib/types";

type Theme = "light" | "dark";
type ApiStatus = "checking" | "connected" | "paused" | "offline";

interface TelegramWebApp {
  initData?: string;
  colorScheme?: "light" | "dark";
  ready: () => void;
  expand: () => void;
}

declare global {
  interface Window {
    Telegram?: {
      WebApp?: TelegramWebApp;
    };
  }
}

interface AppContextValue {
  theme: Theme;
  toggleTheme: () => void;
  user: TelegramUser | null;
  token: string | null;
  isMiniApp: boolean;
  apiStatus: ApiStatus;
  refreshHealth: () => Promise<void>;
  loginWithCode: (code: string) => Promise<void>;
  logout: () => void;
  guestSolvedIds: number[];
  addGuestSolvedId: (id: number) => void;
  clearGuestSolvedIds: () => void;
  isLoginModalOpen: boolean;
  setLoginModalOpen: (open: boolean) => void;
}

const AppContext = createContext<AppContextValue | undefined>(undefined);

const TOKEN_KEY = "ru_unlocked_token";
const USER_KEY = "ru_unlocked_user";
const THEME_KEY = "ru_unlocked_theme";
const GUEST_SOLVED_KEY = "ru_unlocked_guest_solved";
const VISITOR_ID_KEY = "ru_unlocked_visitor_id";

function getOrCreateVisitorId(): string {
  try {
    const existing = localStorage.getItem(VISITOR_ID_KEY);
    if (existing) return existing;
    const created =
      typeof crypto !== "undefined" && crypto.randomUUID
        ? crypto.randomUUID()
        : `v_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`;
    localStorage.setItem(VISITOR_ID_KEY, created);
    return created;
  } catch {
    return "anon_visitor";
  }
}

export function AppProvider({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [theme, setTheme] = useState<Theme>("light");
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<TelegramUser | null>(null);
  const [isMiniApp, setIsMiniApp] = useState(false);
  const [apiStatus, setApiStatus] = useState<ApiStatus>("checking");
  const [guestSolvedIds, setGuestSolvedIds] = useState<number[]>([]);
  const [isLoginModalOpen, setLoginModalOpen] = useState(false);

  // Apply theme class to <html>
  const applyTheme = useCallback((next: Theme) => {
    setTheme(next);
    if (typeof document !== "undefined") {
      document.documentElement.classList.toggle("dark", next === "dark");
    }
    try {
      localStorage.setItem(THEME_KEY, next);
    } catch {
      // ignore storage errors
    }
  }, []);

  const toggleTheme = useCallback(() => {
    applyTheme(theme === "light" ? "dark" : "light");
  }, [theme, applyTheme]);

  const refreshHealth = useCallback(async () => {
    try {
      const h = await checkHealth();
      setApiStatus(h.web_enabled ? "connected" : "paused");
    } catch {
      setApiStatus("offline");
    }
  }, []);

  // Initialize theme, guest solved IDs, saved auth, and Telegram Mini App SDK
  useEffect(() => {
    const tg = typeof window !== "undefined" ? window.Telegram?.WebApp : undefined;

    // 1. Theme initialization
    let initialTheme: Theme = "light";
    try {
      const savedTheme = localStorage.getItem(THEME_KEY) as Theme | null;
      if (savedTheme === "light" || savedTheme === "dark") {
        initialTheme = savedTheme;
      } else if (tg?.colorScheme === "dark" || tg?.colorScheme === "light") {
        initialTheme = tg.colorScheme;
      } else if (window.matchMedia?.("(prefers-color-scheme: dark)").matches) {
        initialTheme = "dark";
      }
    } catch {
      // ignore
    }
    applyTheme(initialTheme);

    // 2. Guest solved IDs
    try {
      const rawGuest = localStorage.getItem(GUEST_SOLVED_KEY);
      if (rawGuest) {
        const parsed = JSON.parse(rawGuest);
        if (Array.isArray(parsed)) setGuestSolvedIds(parsed);
      }
    } catch {
      // ignore
    }

    // 3. Saved token or Telegram Mini App initData
    if (tg?.initData) {
      setIsMiniApp(true);
      tg.ready();
      tg.expand();
      authWithTelegram(tg.initData)
        .then((res) => {
          setToken(res.token);
          setUser(res.user);
          localStorage.setItem(TOKEN_KEY, res.token);
          localStorage.setItem(USER_KEY, JSON.stringify(res.user));
        })
        .catch(() => {
          // Fall back cleanly if API is offline or paused
        });
    } else {
      try {
        const savedToken = localStorage.getItem(TOKEN_KEY);
        const savedUser = localStorage.getItem(USER_KEY);
        if (savedToken && savedUser) {
          setToken(savedToken);
          setUser(JSON.parse(savedUser));
          fetchMe(savedToken)
            .then((freshUser) => {
              setUser(freshUser);
              localStorage.setItem(USER_KEY, JSON.stringify(freshUser));
            })
            .catch(() => {
              // Keep cached user if offline
            });
        }
      } catch {
        // ignore
      }
    }

    refreshHealth();
  }, [applyTheme, refreshHealth]);

  // Track page visits for Admin Analytics
  useEffect(() => {
    if (typeof window === "undefined") return;
    const visitorId = getOrCreateVisitorId();
    const source: "web" | "mini_app" = window.Telegram?.WebApp?.initData ? "mini_app" : "web";
    recordVisit({ visitor_id: visitorId, path: pathname || "/", source }, token);
  }, [pathname, token]);

  const loginWithCode = useCallback(async (code: string) => {
    const res = await authWithBotCode(code);
    setToken(res.token);
    setUser(res.user);
    try {
      localStorage.setItem(TOKEN_KEY, res.token);
      localStorage.setItem(USER_KEY, JSON.stringify(res.user));
    } catch {
      // ignore
    }
  }, []);

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
    try {
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(USER_KEY);
    } catch {
      // ignore
    }
  }, []);

  const addGuestSolvedId = useCallback((id: number) => {
    setGuestSolvedIds((prev) => {
      if (prev.includes(id)) return prev;
      const next = [...prev, id];
      try {
        localStorage.setItem(GUEST_SOLVED_KEY, JSON.stringify(next));
      } catch {
        // ignore
      }
      return next;
    });
  }, []);

  const clearGuestSolvedIds = useCallback(() => {
    setGuestSolvedIds([]);
    try {
      localStorage.removeItem(GUEST_SOLVED_KEY);
    } catch {
      // ignore
    }
  }, []);

  return (
    <AppContext.Provider
      value={{
        theme,
        toggleTheme,
        user,
        token,
        isMiniApp,
        apiStatus,
        refreshHealth,
        loginWithCode,
        logout,
        guestSolvedIds,
        addGuestSolvedId,
        clearGuestSolvedIds,
        isLoginModalOpen,
        setLoginModalOpen,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used inside AppProvider");
  return ctx;
}
