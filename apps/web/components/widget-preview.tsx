// The widget as it looks on the customer's site: always light, in the agent's colour
// (the real one is apps/widget). Used on the landing, building and Customize pages.

import { textOn } from "@/lib/colors";
import { Chat, LinkIcon } from "./icons";

export interface PreviewMessage {
  role: "user" | "bot";
  text: string;
  source?: string;
}

export function WidgetPreview({
  name,
  host,
  color,
  greeting,
  messages = [],
  suggestions = [],
  leadForm = false,
}: {
  name: string;
  host: string;
  color: string;
  greeting: string;
  messages?: PreviewMessage[];
  suggestions?: string[];
  leadForm?: boolean;
}) {
  const on = textOn(color);
  return (
    <div
      className="w-full max-w-[360px] overflow-hidden rounded-[18px] border border-[#E2E7E4] bg-white text-[14px] text-[#17201B]"
      style={{ boxShadow: "0 16px 40px rgba(10,20,16,0.18)" }}
    >
      <div className="flex items-center gap-2.5 px-4 py-3.5" style={{ background: color, color: on }}>
        <span className="grid h-[34px] w-[34px] place-items-center rounded-full bg-white/35"><Chat /></span>
        <div className="min-w-0">
          <div className="truncate text-[15px] font-bold">{name}</div>
          <div className="text-[12px] opacity-80">Answers from {host}</div>
        </div>
      </div>
      <div className="flex flex-col gap-2.5 p-4">
        <div className="max-w-[85%] self-start rounded-[16px_16px_16px_4px] bg-[#F0F3F1] px-3 py-2.5">{greeting}</div>
        {messages.map((m, i) =>
          m.role === "user" ? (
            <div key={i} className="max-w-[85%] self-end rounded-[16px_16px_4px_16px] px-3 py-2.5" style={{ background: color, color: on }}>
              {m.text}
            </div>
          ) : (
            <div key={i} className="max-w-[85%] self-start rounded-[16px_16px_16px_4px] bg-[#F0F3F1] px-3 py-2.5">
              {m.text}
              {m.source && (
                <div className="mt-2">
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-[#E2E7E4] bg-white px-2.5 py-1 text-[12px] font-semibold">
                    <LinkIcon size={13} /> Source: {m.source}
                  </span>
                </div>
              )}
            </div>
          ),
        )}
        {leadForm && (
          <div className="grid max-w-[85%] gap-1.5 self-start rounded-[16px_16px_16px_4px] bg-[#F0F3F1] px-3 py-2.5">
            <span>I'm not sure about that, and I don't want to guess. Leave your number and we'll call you.</span>
            <span className="h-[38px] rounded-[10px] border border-[#E2E7E4] bg-white px-3 leading-[38px] text-[#8A938E]">Your name</span>
            <span className="h-[38px] rounded-[10px] border border-[#E2E7E4] bg-white px-3 leading-[38px] text-[#8A938E]">Phone number</span>
            <span className="h-[38px] rounded-[10px] text-center font-semibold leading-[38px]" style={{ background: color, color: on }}>
              Request a call
            </span>
          </div>
        )}
        {suggestions.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {suggestions.map((s) => (
              <span key={s} className="rounded-full border border-[#E2E7E4] bg-white px-3 py-1.5 text-[13px]">{s}</span>
            ))}
          </div>
        )}
      </div>
      <div className="flex gap-2 border-t border-[#E2E7E4] px-3 py-2.5">
        <span className="h-10 flex-1 rounded-full border border-[#E2E7E4] px-3.5 leading-10 text-[#8A938E]">Ask a question…</span>
        <span className="h-10 w-10 rounded-full" style={{ background: color }} />
      </div>
      <div className="pb-2 text-center text-[11px] text-[#56615B]">Powered by OpenAwn</div>
    </div>
  );
}
