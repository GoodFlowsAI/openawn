"use client";

// Dashboard overview: "Finish setting up" until live, the agent card and the counts.

import Link from "next/link";
import { useEffect, useState } from "react";
import { useAgent } from "@/components/agent-context";
import { Arrow, Check } from "@/components/icons";
import { StatCard } from "@/components/stat-card";
import { WidgetPreview } from "@/components/widget-preview";
import { api, hostOf } from "@/lib/api";
import { DEFAULT_COLOR } from "@/lib/colors";
import type { Lead, Stats } from "@/lib/types";

export default function Overview() {
  const { agent } = useAgent();
  const [stats, setStats] = useState<Stats | null>(null);
  const [leads, setLeads] = useState<Lead[] | null>(null);
  const base = `/a/${agent.id}`;
  const host = hostOf(agent.site_url);
  const name = agent.name ?? host;
  const live = !!agent.live_at;

  useEffect(() => {
    api.get<Stats>(`/agents/${agent.id}/stats`).then(setStats, () => {});
    api.get<Lead[]>(`/agents/${agent.id}/leads`).then(setLeads, () => {});
  }, [agent.id]);

  const steps = [
    { done: agent.pages.indexed > 0, title: "Agent built", helper: `${agent.pages.indexed} pages learned`, href: `${base}/chat`, action: "Test it" },
    { done: true, title: "Sensible defaults set", helper: "Name, colour, greeting and lead capture", href: `${base}/customize`, action: "See them" },
    { done: live, title: "Add it to your site", helper: live ? `Live on ${host}` : "Required: visitors can't reach it until then", href: `${base}/install`, action: "Add to your site", key: true },
    { done: agent.greeting !== null, title: "Check the name and greeting", helper: "Optional", href: `${base}/customize`, action: "Customize" },
    { done: false, title: "Review answers it wasn't sure about", helper: "Optional: see what visitors asked", href: `${base}/conversations`, action: "Review" },
  ];
  const doneCount = steps.filter((s) => s.done).length;
  const helper = live ? "Since it went live (test chats included)" : "Starts once it's on your site";

  return (
    <div className="grid max-w-[1100px] gap-6">
      <h1 className="text-[32px]">Overview</h1>
      {!live && (
        <div className="flex flex-wrap items-center gap-4 rounded-[16px] border border-line bg-accent-soft p-5">
          <div className="flex-1">
            <strong>Not on your site yet.</strong> Visitors can't reach your agent until you add it.
          </div>
          <Link className="btn btn-primary" href={`${base}/install`}>Add to your site <Arrow /></Link>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[1.3fr_1fr]">
        <section className="card">
          <div className="flex items-baseline justify-between">
            <h2 className="text-[20px]">Finish setting up</h2>
            <span className="helper">{doneCount} of {steps.length} done</span>
          </div>
          <ul className="mt-4 grid gap-1">
            {steps.map((s) => (
              <li key={s.title} className={`flex flex-wrap items-center gap-3 rounded-[12px] p-3 ${s.key && !s.done ? "border border-accent-text/30 bg-accent-soft" : ""}`}>
                <span className={`grid h-6 w-6 shrink-0 place-items-center rounded-full ${s.done ? "bg-accent text-on-accent" : "border border-line"}`}>
                  {s.done && <Check size={14} />}
                </span>
                <div className="min-w-[160px] flex-1">
                  <div className="font-semibold">{s.title}</div>
                  <div className="helper">{s.helper}</div>
                </div>
                {!s.done && <Link className={`btn btn-small ${s.key ? "btn-primary" : "btn-secondary"}`} href={s.href}>{s.action}</Link>}
              </li>
            ))}
          </ul>
        </section>
        <section className="card flex flex-col items-center gap-4">
          <h2 className="self-start text-[20px]">Your agent</h2>
          <WidgetPreview name={name} host={host} color={agent.color ?? DEFAULT_COLOR}
            greeting={agent.greeting ?? `Hi! Ask me anything about ${name}.`} suggestions={agent.starter_questions.slice(0, 2)} />
          <div className="flex gap-2">
            <Link className="btn btn-secondary btn-small" href={`${base}/chat`}>Open test chat</Link>
            <Link className="btn btn-secondary btn-small" href={`${base}/customize`}>Change look</Link>
          </div>
        </section>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Conversations" value={stats?.conversations ?? 0} helper={helper} />
        <StatCard label="Leads captured" value={leads?.length ?? 0} helper={helper} />
        <StatCard label="Answered with a source" value={stats?.answered_with_source ?? 0} helper={helper} />
        <StatCard label="Not sure" value={stats?.not_sure ?? 0} helper="Questions it didn't guess at" />
      </div>
    </div>
  );
}
