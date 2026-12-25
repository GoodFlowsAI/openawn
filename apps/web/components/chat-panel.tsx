"use client";

// A full-size chat with the widget's look, for the test chat and the share page.
// Same calls as the widget: answers stream in, sources show as chips, and when the
// agent isn't sure it asks for a name and phone number.

import { useEffect, useRef, useState } from "react";
import { CHAT_ERRORS, ask, sendLead, visitorId, withoutMarkers } from "@/lib/chat";
import { textOn } from "@/lib/colors";
import { Arrow, Chat, LinkIcon } from "./icons";

interface Turn {
  role: "user" | "bot";
  text: string;
  sources?: { url: string; title: string }[];
  notSure?: boolean;
  error?: boolean;
  question?: string;
}

export function notSureText(host: string) {
  return `I'm not sure about that, and I don't want to guess. Leave your name and number and someone from ${host} will call you.`;
}

export function ChatPanel({
  agentId,
  name,
  host,
  color,
  greeting,
  suggestions,
  test = false,
  className = "",
}: {
  agentId: string;
  name: string;
  host: string;
  color: string;
  greeting: string;
  suggestions: string[];
  test?: boolean; // the owner's private test chat: leads aren't saved
  className?: string;
}) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const conversation = useRef<string | null>(null);
  const list = useRef<HTMLDivElement>(null);
  const on = textOn(color);

  useEffect(() => {
    list.current?.scrollTo({ top: list.current.scrollHeight });
  }, [turns]);

  const update = (change: (last: Turn) => Turn) =>
    setTurns((all) => [...all.slice(0, -1), change(all[all.length - 1])]);

  async function send(question: string) {
    question = question.trim();
    if (!question || busy) return;
    setBusy(true);
    setInput("");
    setTurns((all) => [...all, { role: "user", text: question }, { role: "bot", text: "", question }]);
    let text = "";
    const visitor = visitorId(test ? "openawn:test-visitor" : "openawn:visitor");
    for await (const event of ask(agentId, question, visitor, conversation.current)) {
      if (event.type === "start") conversation.current = event.conversationId;
      else if (event.type === "token") {
        text += event.text;
        const shown = withoutMarkers(text);
        update((last) => ({ ...last, text: shown }));
      } else if (event.type === "sources") update((last) => ({ ...last, sources: event.sources }));
      else if (event.type === "not_sure") update((last) => ({ ...last, text: notSureText(host), notSure: true }));
      else if (event.type === "error") update((last) => ({ ...last, text: event.message, error: true }));
    }
    update((last) => (last.text ? last : { ...last, text: CHAT_ERRORS.failed, error: true }));
    setBusy(false);
  }

  return (
    <div
      className={`flex min-h-0 flex-col overflow-hidden rounded-[18px] border border-[#E2E7E4] bg-white text-[15px] text-[#17201B] ${className}`}
    >
      <div className="flex items-center gap-3 px-5 py-4" style={{ background: color, color: on }}>
        <span className="grid h-9 w-9 place-items-center rounded-full bg-white/35"><Chat /></span>
        <div className="min-w-0">
          <div className="truncate font-bold">{name}</div>
          <div className="text-[12px] opacity-80">Answers from {host}</div>
        </div>
      </div>

      <div ref={list} className="flex min-h-[260px] flex-1 flex-col gap-3 overflow-y-auto p-5" aria-live="polite">
        <Bubble>{greeting}</Bubble>
        {turns.map((turn, i) =>
          turn.role === "user" ? (
            <div key={i} className="max-w-[80%] self-end rounded-[16px_16px_4px_16px] px-3.5 py-2.5" style={{ background: color, color: on }}>
              {turn.text}
            </div>
          ) : (
            <Bubble key={i} error={turn.error} typing={!turn.text}>
              {turn.text}
              {turn.sources && turn.sources.length > 0 && !turn.notSure && (
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {turn.sources.map((s) => (
                    <a key={s.url} href={s.url} target="_blank" rel="noopener noreferrer"
                      className="inline-flex items-center gap-1.5 rounded-full border border-[#E2E7E4] bg-white px-2.5 py-1 text-[12px] font-semibold no-underline">
                      <LinkIcon size={13} /> Source: {s.title || s.url}
                    </a>
                  ))}
                </div>
              )}
              {turn.notSure && (
                <LeadForm color={color} host={host} test={test}
                  send={(n, p) => sendLead(agentId, { visitorId: visitorId("openawn:visitor"), conversationId: conversation.current, name: n, phone: p, question: turn.question ?? "" })} />
              )}
            </Bubble>
          ),
        )}
        {turns.length === 0 && suggestions.length > 0 && (
          <div className="mt-1">
            <div className="mb-2 text-[13px] text-[#56615B]">Try asking:</div>
            <div className="flex flex-wrap gap-2">
              {suggestions.map((s) => (
                <button key={s} type="button" onClick={() => send(s)}
                  className="rounded-full border border-[#E2E7E4] bg-white px-3.5 py-1.5 text-[14px] hover:bg-[#F0F3F1]">
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      <form className="flex gap-2 border-t border-[#E2E7E4] p-3" onSubmit={(e) => { e.preventDefault(); send(input); }}>
        <label className="sr-only" htmlFor={`ask-${agentId}`}>Ask a question</label>
        <input id={`ask-${agentId}`} value={input} onChange={(e) => setInput(e.target.value)} maxLength={1000}
          placeholder="Ask a question…" autoComplete="off"
          className="h-11 flex-1 rounded-full border border-[#E2E7E4] bg-white px-4 text-[15px] outline-none focus:border-[#8A938E]" />
        <button type="submit" disabled={busy || !input.trim()} aria-label="Send"
          className="grid h-11 w-11 place-items-center rounded-full disabled:opacity-50" style={{ background: color, color: on }}>
          <Arrow />
        </button>
      </form>
      <div className="pb-2 text-center text-[11px] text-[#56615B]">Powered by OpenAwn</div>
    </div>
  );
}

function Bubble({ children, error, typing }: { children: React.ReactNode; error?: boolean; typing?: boolean }) {
  return (
    <div className={`max-w-[85%] self-start whitespace-pre-wrap rounded-[16px_16px_16px_4px] px-3.5 py-2.5 ${error ? "bg-[#FBEAE7] text-[#8A2A1F]" : "bg-[#F0F3F1]"}`}>
      {typing ? <span className="pulse" aria-label="Thinking">•••</span> : children}
    </div>
  );
}

function LeadForm({ color, host, test, send }: {
  color: string;
  host: string;
  test: boolean;
  send: (name: string, phone: string) => Promise<boolean>;
}) {
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [state, setState] = useState<"idle" | "sending" | "sent" | "error">("idle");
  if (state === "sent")
    return (
      <p className="mt-2 font-semibold">
        {test ? "That's how it works. On your site, this lead goes to your Leads list and your inbox." : `Thanks, ${name}! Someone from ${host} will call you soon.`}
      </p>
    );
  return (
    <form className="mt-2.5 grid gap-1.5 whitespace-normal" onSubmit={async (e) => {
      e.preventDefault();
      setState("sending");
      setState(test || (await send(name.trim(), phone.trim())) ? "sent" : "error");
    }}>
      <input required maxLength={100} placeholder="Your name" aria-label="Your name" value={name} onChange={(e) => setName(e.target.value)}
        className="h-[38px] rounded-[10px] border border-[#E2E7E4] bg-white px-3" autoComplete="name" />
      <input required type="tel" maxLength={40} placeholder="Phone number" aria-label="Phone number" value={phone} onChange={(e) => setPhone(e.target.value)}
        className="h-[38px] rounded-[10px] border border-[#E2E7E4] bg-white px-3" autoComplete="tel" />
      <button disabled={state === "sending"} className="h-[38px] rounded-[10px] font-semibold" style={{ background: color, color: textOn(color) }}>
        Request a call
      </button>
      {test && <small className="text-[12px] text-[#56615B]">On your site, this lead is emailed to you.</small>}
      {state === "error" && <small className="text-[12px] text-[#8A2A1F]">Please check your name and number, then try again.</small>}
    </form>
  );
}
