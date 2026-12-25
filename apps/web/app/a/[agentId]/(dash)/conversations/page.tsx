"use client";

import { useEffect, useState } from "react";
import { useAgent } from "@/components/agent-context";
import { LinkIcon } from "@/components/icons";
import { api } from "@/lib/api";
import { when } from "@/lib/format";
import type { ConversationSummary, Message } from "@/lib/types";

export default function Conversations() {
  const { agent } = useAgent();
  const [list, setList] = useState<ConversationSummary[] | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[] | null>(null);

  useEffect(() => {
    api.get<ConversationSummary[]>(`/agents/${agent.id}/conversations`).then(setList, () => setList([]));
  }, [agent.id]);
  useEffect(() => {
    setMessages(null);
    if (open) api.get<Message[]>(`/agents/${agent.id}/conversations/${open}`).then(setMessages);
  }, [agent.id, open]);

  return (
    <div className="grid max-w-[1100px] gap-6">
      <h1 className="text-[32px]">Conversations</h1>
      {list?.length === 0 && (
        <div className="card text-muted">No conversations yet. They appear here once visitors (or you, in the test chat) ask questions.</div>
      )}
      {list && list.length > 0 && (
        <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)]">
          <ul className="card grid content-start gap-1 p-2">
            {list.map((c) => (
              <li key={c.id}>
                <button onClick={() => setOpen(c.id)} className={`w-full rounded-[12px] p-3 text-left ${open === c.id ? "bg-accent-soft" : "hover:bg-surface-2"}`}>
                  <div className="truncate font-semibold">{c.first_question ?? "(no question)"}</div>
                  <div className="helper">
                    {when(c.last_message_at)} · {c.questions} question{c.questions === 1 ? "" : "s"}
                    {c.not_sure > 0 && <span className="pill pill-neutral ml-2">{c.not_sure} not sure</span>}
                  </div>
                </button>
              </li>
            ))}
          </ul>
          <section className="card min-h-[300px]">
            {!open && <p className="text-muted">Pick a conversation to read it.</p>}
            {open && !messages && <p className="text-muted">Loading…</p>}
            <div className="grid gap-3">
              {messages?.map((m, i) =>
                m.role === "user" ? (
                  <div key={i} className="max-w-[85%] self-end justify-self-end rounded-[16px_16px_4px_16px] bg-accent px-3.5 py-2.5 text-on-accent">{m.content}</div>
                ) : (
                  <div key={i} className="max-w-[85%] whitespace-pre-wrap rounded-[16px_16px_16px_4px] bg-bot px-3.5 py-2.5">
                    {m.not_sure ? <em className="text-muted">Not sure: asked for the visitor's name and phone.</em> : m.content}
                    {m.sources.length > 0 && !m.not_sure && (
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {m.sources.map((s) => (
                          <a key={s.url} href={s.url} target="_blank" rel="noopener noreferrer" className="pill pill-neutral no-underline">
                            <LinkIcon size={12} /> {s.title || s.url}
                          </a>
                        ))}
                      </div>
                    )}
                  </div>
                ),
              )}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
