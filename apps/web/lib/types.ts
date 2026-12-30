// The API's response shapes (apps/api/app/features/*/app/schemas.py).

export interface Agent {
  id: string;
  site_url: string;
  name: string | null;
  status: "importing" | "ready" | "failed";
  page_limit: number;
  last_synced_at: string | null;
  created_at: string;
  pages: { indexed: number; skipped: number; failed: number; chunks: number };
  claimed: boolean;
  yours: boolean;
  color: string | null;
  greeting: string | null;
  position: "right" | "left";
  starter_questions: string[];
  live_at: string | null;
  install_snippet: string;
}

export interface Job {
  id: number;
  status: "queued" | "running" | "done" | "failed";
  error: string | null;
  progress: {
    stage?: string;
    pages_done?: number;
    pages_total?: number;
    pages_indexed?: number;
    home_page_done?: boolean;
  };
}

export interface WidgetSettings {
  name: string;
  site_host: string;
  greeting: string;
  color: string;
  position: "right" | "left";
  starter_questions: string[];
}

export interface PageRow {
  url: string;
  title: string | null;
  status: "indexed" | "skipped" | "failed";
  reason: string | null;
  chunk_count: number;
  fetched_at: string | null;
}

export interface Lead {
  id: string;
  conversation_id: string | null;
  name: string;
  phone: string | null;
  email: string | null;
  question: string | null;
  created_at: string;
  emailed_at: string | null;
}

export interface ConversationSummary {
  id: string;
  started_at: string;
  last_message_at: string;
  questions: number;
  not_sure: number;
  first_question: string | null;
}

export interface Message {
  role: "user" | "assistant";
  content: string;
  sources: { url: string; title: string }[];
  not_sure: boolean;
  created_at: string;
}

export interface Stats {
  conversations: number;
  questions: number;
  answered_with_source: number;
  not_sure: number;
}

export interface User {
  id: string;
  email: string;
  name: string | null;
}
