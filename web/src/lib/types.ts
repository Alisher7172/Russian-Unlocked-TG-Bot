export interface TelegramUser {
  telegram_id: number;
  username?: string | null;
  full_name?: string | null;
  is_admin?: boolean;
}

export interface AdminAnalyticsResponse {
  total_users: number;
  active_users_7d: number;
  total_questions: number;
  total_topics: number;
  total_quizzes: number;
  avg_quiz_accuracy: number;
  category_questions: Record<string, number>;
  total_visits: number;
  unique_visitors: number;
  visits_today: number;
  unique_today: number;
  visits_7d: number;
  source_breakdown: {
    web: number;
    mini_app: number;
  };
  daily_visits: {
    date: string;
    total: number;
    unique: number;
  }[];
  web_enabled: boolean;
}

export interface GrammarCategory {
  id: number;
  name: string;
  total: number;
  unsolved: number;
}

export interface AvailableSummary {
  total: number;
  unsolved: number;
  by_difficulty: {
    beginner: number;
    intermediate: number;
    advanced: number;
  };
  by_category: Record<
    string,
    {
      total: number;
      unsolved: number;
      beginner: number;
      intermediate: number;
      advanced: number;
    }
  >;
}

export interface OverviewResponse {
  authenticated: boolean;
  difficulty: string;
  categories: GrammarCategory[];
  summary: AvailableSummary;
}

export interface QuizQuestion {
  id: number;
  topic_id: number;
  category: string;
  difficulty: string;
  question_type: "mcq" | "text_input" | "audio_mcq" | "voice_input";
  question_text: string;
  option_a?: string | null;
  option_b?: string | null;
  option_c?: string | null;
  option_d?: string | null;
}

export interface AnswerResponse {
  question_id: number;
  is_correct: boolean;
  feedback: string;
  correct_answer: string;
  explanation?: string | null;
  saved_to_account: boolean;
}

export interface ProfileStats {
  telegram_id: number;
  total_quizzes: number;
  total_questions: number;
  total_correct: number;
  accuracy: number;
  categories: Record<string, { quizzes: number; avg_accuracy: number }>;
  grammar_progress: Record<string, { solved: number; total: number }>;
}
