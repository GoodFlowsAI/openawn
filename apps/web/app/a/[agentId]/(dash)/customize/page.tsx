"use client";

// Customize: changes save as you go (each change is sent half a second after typing stops).

import Link from "next/link";
import { useRef, useState } from "react";
import { useAgent } from "@/components/agent-context";
import { WidgetPreview } from "@/components/widget-preview";
import { ApiError, api, hostOf } from "@/lib/api";
import { DEFAULT_COLOR, SWATCHES } from "@/lib/colors";
import type { Agent } from "@/lib/types";

type Change = Partial<Pick<Agent, "name" | "color" | "greeting" | "position" | "starter_questions">>;
const HEX = /^#[0-9a-f]{6}$/i;

export default function Customize() {
  const { agent, setAgent } = useAgent();
  const host = hostOf(agent.site_url);
  const [name, setName] = useState(agent.name ?? host);
  const [color, setColor] = useState(agent.color ?? DEFAULT_COLOR);
  const [greeting, setGreeting] = useState(agent.greeting ?? `Hi! Ask me anything about ${agent.name ?? host}.`);
  const [position, setPosition] = useState(agent.position);
  const [starters, setStarters] = useState(agent.starter_questions);
  const [newStarter, setNewStarter] = useState("");
  const [state, setState] = useState<"saved" | "saving" | "error">("saved");
  const [error, setError] = useState("");
  const pending = useRef<Change>({});
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);

  function save(change: Change, now = false) {
    pending.current = { ...pending.current, ...change };
    clearTimeout(timer.current);
    setState("saving");
    timer.current = setTimeout(async () => {
      const body = pending.current;
      pending.current = {};
      try {
        setAgent(await api.patch<Agent>(`/agents/${agent.id}`, body));
        setState("saved");
      } catch (e) {
        setError(e instanceof ApiError ? e.message : "Couldn't save.");
        setState("error");
      }
    }, now ? 0 : 600);
  }

  const setStarterList = (list: string[]) => { setStarters(list); save({ starter_questions: list }, true); };

  return (
    <div className="grid max-w-[1100px] gap-6">
      <div className="flex flex-wrap items-center gap-4">
        <h1 className="text-[32px]">Customize</h1>
        <span className="helper flex-1" role="status">
          {state === "saving" ? "Saving…" : state === "error" ? <span className="text-red-700">{error}</span> : "Changes save as you go"}
        </span>
        {!agent.live_at && <Link className="btn btn-primary btn-small" href={`/a/${agent.id}/install`}>Add to your site</Link>}
      </div>
      <p className="-mt-3 text-muted">We set these up from your site so you didn't have to.</p>

      <div className="grid gap-8 lg:grid-cols-[1fr_380px]">
        <div className="card grid content-start gap-6">
          <div>
            <label className="label" htmlFor="name">Name</label>
            <input id="name" className="input" maxLength={60} value={name} onChange={(e) => {
              setName(e.target.value);
              if (e.target.value.trim()) save({ name: e.target.value });
            }} />
          </div>

          <fieldset>
            <legend className="label">Colour</legend>
            <div className="flex flex-wrap items-center gap-2">
              {SWATCHES.map((c) => (
                <button key={c} type="button" aria-label={`Colour ${c}`} aria-pressed={color.toUpperCase() === c}
                  onClick={() => { setColor(c); save({ color: c }, true); }}
                  className={`h-9 w-9 rounded-full border-2 ${color.toUpperCase() === c ? "border-ink" : "border-transparent"}`}
                  style={{ background: c, boxShadow: "inset 0 0 0 1px rgba(0,0,0,.12)" }} />
              ))}
              <input aria-label="Colour code" className="input h-9 w-[110px] font-mono text-[14px]" value={color} maxLength={7}
                onChange={(e) => { setColor(e.target.value); if (HEX.test(e.target.value)) save({ color: e.target.value }); }} />
            </div>
            <p className="helper mt-2">Pick your brand colour. Text on it switches to black or white so it stays readable.</p>
          </fieldset>

          <div>
            <label className="label" htmlFor="greeting">Greeting</label>
            <textarea id="greeting" className="input" rows={3} maxLength={300} value={greeting} onChange={(e) => {
              setGreeting(e.target.value);
              if (e.target.value.trim()) save({ greeting: e.target.value });
            }} />
          </div>

          <fieldset>
            <legend className="label">Position</legend>
            <div className="inline-flex rounded-[12px] border border-line p-1">
              {(["right", "left"] as const).map((p) => (
                <button key={p} type="button" aria-pressed={position === p} onClick={() => { setPosition(p); save({ position: p }, true); }}
                  className={`rounded-[9px] px-4 py-1.5 text-[14px] font-semibold ${position === p ? "bg-accent text-on-accent" : "text-muted"}`}>
                  {p === "right" ? "Bottom right" : "Bottom left"}
                </button>
              ))}
            </div>
          </fieldset>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <div className="label">Reply language</div>
              <p className="text-[14px]">Automatic: the visitor's own language</p>
            </div>
            <div>
              <div className="label">When it isn't sure</div>
              <p className="text-[14px]">Ask for name and phone, then email you the lead</p>
            </div>
          </div>

          <div>
            <div className="label">Starter questions</div>
            <p className="helper mb-2">Shown as buttons under the greeting. Up to 5.</p>
            <div className="flex flex-wrap gap-2">
              {starters.map((q) => (
                <span key={q} className="pill pill-neutral text-[13px]">
                  {q}
                  <button type="button" aria-label={`Remove ${q}`} className="ml-1 text-ink" onClick={() => setStarterList(starters.filter((s) => s !== q))}>×</button>
                </span>
              ))}
            </div>
            {starters.length < 5 && (
              <form className="mt-3 flex gap-2" onSubmit={(e) => {
                e.preventDefault();
                const q = newStarter.trim();
                if (q && !starters.includes(q)) setStarterList([...starters, q]);
                setNewStarter("");
              }}>
                <label className="sr-only" htmlFor="starter">New starter question</label>
                <input id="starter" className="input" maxLength={120} placeholder="For example: What are your opening hours?" value={newStarter} onChange={(e) => setNewStarter(e.target.value)} />
                <button className="btn btn-secondary">Add</button>
              </form>
            )}
          </div>
        </div>

        <div className="lg:sticky lg:top-8 lg:self-start">
          <div className="rounded-[18px] border border-line bg-surface-2 p-5">
            <div className="helper mb-3">Preview on {host}</div>
            <div className={`flex ${position === "left" ? "justify-start" : "justify-end"}`}>
              <WidgetPreview name={name || host} host={host} color={HEX.test(color) ? color : DEFAULT_COLOR} greeting={greeting} suggestions={starters} />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
