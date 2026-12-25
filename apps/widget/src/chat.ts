// One conversation: send a question, show the answer as it streams.

import { ask, ERRORS, sendLead, type Settings } from "./api";
import type { Config } from "./config";
import { withoutMarkers } from "./text";
import type { View } from "./view";
import { visitorId } from "./visitor";

export function startChat(view: View, config: Config, settings: Settings): void {
  // Kept for this page only: a reload starts a new conversation.
  let conversationId: string | null = null;
  let busy = false;
  const visitor = visitorId();

  const askQuestion = async (question: string) => {
    if (busy) return;
    busy = true;
    view.setBusy(true);
    view.addUser(question);
    const bubble = view.addBot();
    let text = "";
    let ended = false;
    try {
      const events = ask(config.apiUrl, config.agentId, { question, visitorId: visitor, conversationId });
      for await (const event of events) {
        if (event.type === "start") conversationId = event.conversationId;
        else if (event.type === "token") {
          text += event.text;
          bubble.setText(withoutMarkers(text));
        } else if (event.type === "sources") {
          bubble.addSources(event.sources);
          ended = true;
        } else if (event.type === "not_sure") {
          bubble.setNotice(notSureText(settings));
          bubble.askForContact((name, phone) =>
            sendLead(config.apiUrl, config.agentId, { visitorId: visitor, conversationId, name, phone, question }),
          );
          ended = true;
        } else if (event.type === "error") {
          bubble.setNotice(event.message, true);
          ended = true;
        }
      }
    } catch {
      // A dropped connection: handled below like any answer that never finished.
    }
    if (!ended) bubble.setNotice(text ? withoutMarkers(text) : ERRORS.failed, !text);
    busy = false;
    view.setBusy(false);
  };
  view.onAsk(askQuestion);
  view.showStarters(settings.starter_questions ?? [], (question) => void askQuestion(question));
}

// Then the form asks for the visitor's name and phone, for the owner to call back.
export function notSureText(settings: Settings): string {
  return `I'm not sure about that, and I don't want to guess. Leave your name and number and someone from ${settings.site_host} will call you.`;
}
