import {
  AdminAnalyticsResponse,
  AnswerResponse,
  OverviewResponse,
  ProfileStats,
  QuizQuestion,
  TelegramUser,
} from "./types";

const BASE_URL = (process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 12000);

  try {
    const res = await fetch(`${BASE_URL}${path}`, {
      ...options,
      headers,
      signal: controller.signal,
    });

    if (!res.ok) {
      let detail = `Request failed (${res.status})`;
      try {
        const body = await res.json();
        if (body?.detail) detail = body.detail;
      } catch {
        // ignore JSON parse error
      }
      throw new ApiError(detail, res.status);
    }

    return (await res.json()) as T;
  } catch (err) {
    if (err instanceof ApiError) throw err;
    throw new ApiError("Local laptop backend is currently unreachable.", 0);
  } finally {
    clearTimeout(timeout);
  }
}

export async function checkHealth(): Promise<{ status: "ok" | "paused"; web_enabled: boolean }> {
  return request("/api/health", { method: "GET" });
}

export async function authWithTelegram(
  initData: string
): Promise<{ token: string; user: TelegramUser }> {
  return request("/api/auth/telegram", {
    method: "POST",
    body: JSON.stringify({ init_data: initData }),
  });
}

export async function authWithBotCode(
  code: string
): Promise<{ token: string; user: TelegramUser }> {
  return request("/api/auth/code", {
    method: "POST",
    body: JSON.stringify({ code }),
  });
}

export async function fetchGrammarOverview(
  difficulty: string,
  token?: string | null
): Promise<OverviewResponse> {
  const query = difficulty && difficulty !== "all" ? `?difficulty=${encodeURIComponent(difficulty)}` : "";
  return request(`/api/grammar/overview${query}`, { method: "GET" }, token);
}

export async function startQuiz(
  params: {
    difficulty: string;
    topic_id: number | null;
    limit: number;
    include_solved: boolean;
    guest_excluded_ids: number[];
  },
  token?: string | null
): Promise<{ authenticated: boolean; questions: QuizQuestion[] }> {
  return request(
    "/api/grammar/quiz/start",
    {
      method: "POST",
      body: JSON.stringify(params),
    },
    token
  );
}

export async function submitQuizAnswer(
  questionId: number,
  submittedAnswer: string,
  token?: string | null
): Promise<AnswerResponse> {
  return request(
    "/api/grammar/quiz/answer",
    {
      method: "POST",
      body: JSON.stringify({
        question_id: questionId,
        submitted_answer: submittedAnswer,
      }),
    },
    token
  );
}

export async function markQuestionDone(
  questionId: number,
  token: string
): Promise<{ status: string }> {
  return request(
    "/api/grammar/quiz/mark-done",
    {
      method: "POST",
      body: JSON.stringify({ question_id: questionId }),
    },
    token
  );
}

export async function completeQuiz(
  payload: {
    topic_id: number | null;
    category: string;
    difficulty: string;
    total_questions: number;
    correct_answers: number;
    time_elapsed_seconds: number;
    answers_data: { question_id: number; submitted_answer: string; is_correct: boolean }[];
  },
  token?: string | null
): Promise<{ saved: boolean }> {
  return request(
    "/api/grammar/quiz/complete",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    token
  );
}

export async function fetchProfile(token: string): Promise<ProfileStats> {
  return request("/api/profile", { method: "GET" }, token);
}

export async function resetSolvedQuestions(
  token: string,
  difficulty?: string,
  topicId?: number | null
): Promise<{ cleared: number }> {
  return request(
    "/api/profile/reset-solved",
    {
      method: "POST",
      body: JSON.stringify({ difficulty: difficulty ?? null, topic_id: topicId ?? null }),
    },
    token
  );
}

export async function fetchMe(token: string): Promise<TelegramUser> {
  return request("/api/auth/me", { method: "GET" }, token);
}

export async function recordVisit(
  payload: { visitor_id: string; path: string; source: "web" | "mini_app" },
  token?: string | null
): Promise<void> {
  try {
    await request(
      "/api/analytics/visit",
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      token
    );
  } catch {
    // Non-blocking analytics
  }
}

export async function fetchAdminAnalytics(token: string): Promise<AdminAnalyticsResponse> {
  return request("/api/admin/analytics", { method: "GET" }, token);
}

export async function toggleAdminWebApi(token: string): Promise<{ web_enabled: boolean }> {
  return request("/api/admin/toggle-web", { method: "POST" }, token);
}

export async function uploadAdminExcel(
  token: string,
  file: File
): Promise<{ added: number; updated: number; skipped: number; errors: string[] }> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${BASE_URL}/api/admin/upload-excel`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
    body: formData,
  });

  if (!res.ok) {
    let detail = `Upload failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = body.detail;
    } catch {
      // ignore
    }
    throw new ApiError(detail, res.status);
  }
  return res.json();
}

export async function sendAdminBroadcast(
  token: string,
  message: string
): Promise<{ sent: number; failed: number; total: number }> {
  return request(
    "/api/admin/broadcast",
    {
      method: "POST",
      body: JSON.stringify({ message }),
    },
    token
  );
}
