"use client";

// Step 3: the owner's private test chat.

import Link from "next/link";
import { useParams } from "next/navigation";
import { AgentError } from "@/components/agent-error";
import { ChatPanel } from "@/components/chat-panel";
import { Arrow, Check } from "@/components/icons";
import { Logo } from "@/components/logo";
import { StatusPill } from "@/components/status-pill";
import { hostOf } from "@/lib/api";
import { DEFAULT_COLOR } from "@/lib/colors";
import { SUGGESTIONS, useAgentAndUser } from "@/lib/use-agent";
import { usePoll } from "@/lib/use-poll";

export default function TestChat() {
  const { agentId } = useParams<{ agentId: string }>();
  const { agent, error, refresh } = useAgentAndUser(agentId);
  usePoll(refresh, 3000, agent?.status === "importing");

  if (error) return <AgentError agentId={agentId} {...error} />;
  if (!agent) return <p className="p-10 text-muted">Loading…</p>;

  const host = hostOf(agent.site_url);
  const name = agent.name ?? host;
  const install = `/a/${agentId}/install`;

  return (
    <>
      <header className="flex flex-wrap items-center gap-4 border-b border-line px-6 py-3.5">
        <Logo />
        <span className="font-semibold">{name}</span>
        <StatusPill agent={agent} />
        <div className="ml-auto flex gap-2">
          <Link className="btn btn-secondary btn-small" href={`/a/${agentId}`}>Dashboard</Link>
          <Link className="btn btn-primary btn-small" href={install}>Add to your site</Link>
        </div>
      </header>
      <main className="mx-auto grid max-w-[1200px] gap-8 px-6 py-10 lg:grid-cols-[1fr_340px]">
        <div className="flex min-w-0 flex-col">
          <h1 className="text-[32px]">Your agent is ready. Ask it anything.</h1>
          <p className="mb-6 mt-2 text-muted">This test chat is private. Your visitors will see the same answers.</p>
          <ChatPanel test agentId={agentId} name={name} host={host} color={agent.color ?? DEFAULT_COLOR}
            greeting={agent.greeting ?? `Hi! Ask me anything about ${name}.`}
            suggestions={agent.starter_questions.length ? agent.starter_questions : SUGGESTIONS} className="h-[620px]" />
        </div>
        <aside className="grid content-start gap-5">
          <div className="card">
            <h2 className="text-[20px]">Happy with it? Put it on your site</h2>
            <Link className="btn btn-primary mt-4 w-full" href={install}>Add to your site <Arrow /></Link>
            <p className="helper mt-3">Works with WordPress, Shopify, Wix and any HTML site.</p>
          </div>
          <div className="card">
            <h2 className="text-[17px]">Set up for you</h2>
            <ul className="mt-3 grid gap-2 text-[14px]">
              {[`Name: ${name}`, "Colour: you can match your brand", "Replies in the visitor's language", "Not sure? It asks for a name and phone"].map((t) => (
                <li key={t} className="flex gap-2"><Check size={16} className="mt-0.5 shrink-0 text-accent-text" /> {t}</li>
              ))}
            </ul>
            <Link className="mt-4 inline-block text-[14px] font-semibold" href={`/a/${agentId}/customize`}>Customize</Link>
          </div>
          <div className="card">
            <h2 className="text-[17px]">{agent.status === "importing" ? "Still learning" : "What it knows"}</h2>
            <p className="mt-2 flex items-center gap-2 text-[14px] text-muted">
              {agent.status === "importing" && <span className="dot pulse text-accent-text" />}
              {agent.pages.indexed} pages learned{agent.pages.skipped ? `, ${agent.pages.skipped} skipped` : ""}
            </p>
            <Link className="mt-3 inline-block text-[14px] font-semibold" href={`/a/${agentId}/knowledge`}>See pages</Link>
          </div>
        </aside>
      </main>
    </>
  );
}
