// The visitor's chat, the same calls the widget makes: the answer streams back as
// server-sent events from POST /agents/{id}/chat.

import { API_URL } from "./api";

export type ChatEvent =
  | { type: "start"; conversationId: string }
  | { type: "token"; text: string }
  | { type: "sources"; sources: { url: string; title: string }[] }
  | { type: "not_sure" }
  | { type: "error"; message: string };

export const CHAT_ERRORS = {
  busy: "You've asked a lot of questions. Please try again in an hour.",
  notSetUp: "Answers aren't set up on this server yet (no model key).",
  failed: "Sorry, I couldn't answer just now. Please try again.",
};

export async function* ask(
  agentId: string,
  question: string,
  visitorId: string,
  conversationId: string | null,
): AsyncGenerator<ChatEvent> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}/agents/${agentId}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, visitor_id: visitorId, conversation_id: conversationId }),
    });
  } catch {
    yield { type: "error", message: CHAT_ERRORS.failed };
    return;
  }
  if (!response.ok || !response.body) {
    const message =
      response.status === 429 ? CHAT_ERRORS.busy : response.status === 503 ? CHAT_ERRORS.notSetUp : CHAT_ERRORS.failed;
    yield { type: "error", message };
    return;
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n?/g, "\n");
    let end: number;
    while ((end = buffer.indexOf("\n\n")) >= 0) {
      const block = buffer.slice(0, end);
      buffer = buffer.slice(end + 2);
      const name = /^event: ?(.*)$/m.exec(block)?.[1] ?? "message";
      const data = JSON.parse(/^data: ?(.*)$/m.exec(block)?.[1] ?? "{}");
      if (name === "start") yield { type: "start", conversationId: data.conversation_id };
      else if (name === "token") yield { type: "token", text: data.text };
      else if (name === "sources") yield { type: "sources", sources: data.sources };
      else if (name === "not_sure") yield { type: "not_sure" };
      else if (name === "error") yield { type: "error", message: data.message || CHAT_ERRORS.failed };
    }
  }
}

export async function sendLead(
  agentId: string,
  lead: { visitorId: string; conversationId: string | null; name: string; phone: string; question: string },
): Promise<boolean> {
  try {
    const response = await fetch(`${API_URL}/agents/${agentId}/leads`, {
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

// [1] and [2][3] cite sources; the source chips show them instead.
export function withoutMarkers(text: string): string {
  return text.replace(/\s*\[\d+(?:\s*,\s*\d+)*\]/g, "").replace(/\s*\[\d*$/, "");
}

export function visitorId(key = "openawn:visitor"): string {
  try {
    const saved = localStorage.getItem(key);
    if (saved) return saved;
    const id = crypto.randomUUID();
    localStorage.setItem(key, id);
    return id;
  } catch {
    return crypto.randomUUID();
  }
}
