"use client";

// The dashboard: sidebar plus one section. The agent is loaded once here.

import Link from "next/link";
import { useParams, usePathname } from "next/navigation";
import { AgentContext } from "@/components/agent-context";
import { AgentError } from "@/components/agent-error";
import { Book, Brush, Chat, Code, Home, Users } from "@/components/icons";
import { Logo } from "@/components/logo";
import { StatusPill } from "@/components/status-pill";
import { api, hostOf } from "@/lib/api";
import { useAgentAndUser } from "@/lib/use-agent";

const NAV = [
  ["", "Overview", Home],
  ["/conversations", "Conversations", Chat],
  ["/leads", "Leads", Users],
  ["/knowledge", "Knowledge", Book],
  ["/customize", "Customize", Brush],
  ["/install", "Add to your site", Code],
] as const;

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const { agentId } = useParams<{ agentId: string }>();
  const path = usePathname();
  const { agent, user, error, refresh, setAgent } = useAgentAndUser(agentId);

  if (error) return <AgentError agentId={agentId} {...error} />;
  if (!agent) return <p className="p-10 text-muted">Loading…</p>;
  const base = `/a/${agentId}`;

  return (
    <AgentContext.Provider value={{ agent, user, refresh, setAgent }}>
      <div className="flex min-h-screen flex-col md:flex-row">
        <aside className="flex shrink-0 flex-col gap-6 border-b border-line bg-surface-2 p-5 md:w-[240px] md:border-b-0 md:border-r">
          <Logo href="/a" />
          <div>
            <div className="truncate font-heading text-[17px] font-semibold">{agent.name ?? hostOf(agent.site_url)}</div>
            <div className="mt-1.5"><StatusPill agent={agent} /></div>
          </div>
          <nav className="grid gap-1" aria-label="Dashboard">
            {NAV.map(([href, label, Icon]) => {
              const active = path === base + href;
              return (
                <Link key={label} href={base + href} aria-current={active ? "page" : undefined}
                  className={`flex items-center gap-2.5 rounded-[10px] px-3 py-2 text-[14px] font-medium no-underline ${active ? "bg-accent-soft" : "hover:bg-surface"}`}>
                  <span className={active ? "text-accent-text" : "text-muted"}><Icon /></span> {label}
                </Link>
              );
            })}
          </nav>
          <Link className="btn btn-secondary btn-small" href={`${base}/chat`}>Open test chat</Link>
          <div className="mt-auto text-[13px] text-muted">
            {user ? (
              <>
                <div className="truncate">{user.email}</div>
                <button className="mt-1 font-semibold text-ink" onClick={async () => { await api.post("/auth/logout"); location.reload(); }}>
                  Sign out
                </button>
              </>
            ) : user === null ? (
              <Link href={`${base}/install`} className="font-semibold text-ink">Sign in to save this agent</Link>
            ) : null}
          </div>
        </aside>
        <main className="min-w-0 flex-1 px-6 py-8 md:px-10">{children}</main>
      </div>
    </AgentContext.Provider>
  );
}
