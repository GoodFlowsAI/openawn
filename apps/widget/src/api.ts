// Talks to the OpenAwn API: the widget's settings, and a question's streamed answer.

import { SseParser } from "./sse";

export interface Settings {
  name: string;
  site_host: string;
  greeting: string;
  color: string;
  position?: "right" | "left";
  starter_questions?: string[];
}

export interface Source {
  url: string;
  title: string;
}

export type ChatEvent =
  | { type: "start"; conversationId: string }
  | { type: "token"; text: string }
  | { type: "sources"; sources: Source[] }
  | { type: "not_sure" }
  | { type: "error"; message: string };

export interface Question {
  question: string;
  visitorId: string;
  conversationId: string | null;
}

export const ERRORS = {
  busy: "You've asked a lot of questions. Please try again in an hour.",
  notSetUp: "This assistant isn't set up yet.",
  failed: "Sorry, I couldn't answer just now. Please try again.",
};

export async function getSettings(apiUrl: string, agentId: string): Promise<Settings> {
  const response = await fetch(`${apiUrl}/agents/${encodeURIComponent(agentId)}/widget`);
  if (!response.ok) throw new Error(`widget settings: HTTP ${response.status}`);
  return response.json();
}

export interface Lead {
  visitorId: string;
  conversationId: string | null;
  name: string;
  phone: string;
  question: string;
}

// The not-sure form: the visitor's name and phone go to the owner. True when saved.
export async function sendLead(apiUrl: string, agentId: string, lead: Lead): Promise<boolean> {
  try {
    const response = await fetch(`${apiUrl}/agents/${encodeURIComponent(agentId)}/leads`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        visitor_id: lead.visitorId,
        conversation_id: lead.conversationId,
        name: lead.name,
        phone: lead.phone,
        question: lead.question,
      }),
    });
    return response.ok;
  } catch {
    return false;
  }
}

export async function* ask(apiUrl: string, agentId: string, q: Question): AsyncGenerator<ChatEvent> {
  let response: Response;
  try {
    response = await fetch(`${apiUrl}/agents/${encodeURIComponent(agentId)}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question: q.question,
        visitor_id: q.visitorId,
        conversation_id: q.conversationId,
      }),
    });
  } catch {
    yield { type: "error", message: ERRORS.failed };
    return;
  }
  if (!response.ok || !response.body) {
    yield { type: "error", message: errorFor(response.status) };
    return;
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  const parser = new SseParser();
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    for (const event of parser.feed(decoder.decode(value, { stream: true }))) {
      const parsed = toChatEvent(event.name, event.data);
      if (parsed) yield parsed;
    }
  }
}

function errorFor(status: number): string {
  if (status === 429) return ERRORS.busy;
  if (status === 503) return ERRORS.notSetUp;
  return ERRORS.failed;
}

function toChatEvent(name: string, data: string): ChatEvent | null {
  const body = JSON.parse(data);
  switch (name) {
    case "start":
      return { type: "start", conversationId: body.conversation_id };
    case "token":
      return { type: "token", text: body.text };
    case "sources":
      return { type: "sources", sources: body.sources };
    case "not_sure":
      return { type: "not_sure" };
    case "error":
      return { type: "error", message: body.message || ERRORS.failed };
    default:
      return null; // "done", and events added later
  }
}
