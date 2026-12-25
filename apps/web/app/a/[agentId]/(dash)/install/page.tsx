"use client";

// Step 4: sign in to save the agent, then add it: paste one line, email the
// developer, or share a link and QR code. The page watches for the first visit.

import QRCode from "qrcode";
import { useEffect, useState } from "react";
import { useAgent } from "@/components/agent-context";
import { CodeBlock, CopyButton } from "@/components/code-block";
import { Check } from "@/components/icons";
import { SignInButtons } from "@/components/sign-in-card";
import { StatusPill } from "@/components/status-pill";
import { ApiError, api, hostOf } from "@/lib/api";
import type { Agent } from "@/lib/types";
import { usePoll } from "@/lib/use-poll";

const GUIDES: [string, string][] = [
  ["WordPress", "Appearance → Theme File Editor → footer.php, or a plugin like “WPCode”: paste it in the footer."],
  ["Shopify", "Online Store → Themes → … → Edit code → theme.liquid: paste it just before </body>."],
  ["Wix", "Settings → Custom code → Add custom code: paste it, choose “All pages” and “Body – end”."],
  ["Webflow", "Site settings → Custom code → Footer code: paste it and publish."],
];

export default function Install() {
  const { agent, user, setAgent, refresh } = useAgent();
  const host = hostOf(agent.site_url);
  const [share, setShare] = useState("");
  const [qr, setQr] = useState("");
  const [claimError, setClaimError] = useState("");

  usePoll(refresh, 5000, !agent.live_at);

  useEffect(() => {
    const link = `${location.origin}/c/${agent.id}`;
    setShare(link);
    QRCode.toDataURL(link, { margin: 1, width: 240 }).then(setQr);
  }, [agent.id]);

  // Signed in and the agent isn't saved yet: save it to this account.
  useEffect(() => {
    if (!user || agent.claimed) return;
    api.post<Agent>(`/agents/${agent.id}/claim`).then(setAgent, (e) => setClaimError(e instanceof ApiError ? e.message : "Couldn't save it."));
  }, [user, agent.claimed, agent.id, setAgent]);

  return (
    <div className="grid max-w-[1100px] gap-6">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-[32px]">Add to your site</h1>
        <StatusPill agent={agent} />
        <span className="helper">About 30 seconds</span>
      </div>

      <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
        <ol className="grid gap-5">
          <Card n={1} title="Save your agent" done={agent.yours}>
            {agent.yours ? (
              <p className="text-muted">Saved to {user?.email}. Leads will be emailed there.</p>
            ) : (
              <>
                <p className="mb-4 text-muted">Sign in so the agent stays yours and leads reach your inbox. The only time we ask.</p>
                {user === null && <SignInButtons next={`/a/${agent.id}/install`} />}
                {claimError && <p className="mt-2 text-[14px] text-red-700">{claimError}</p>}
              </>
            )}
          </Card>

          <Card n={2} title="Paste one line before </body>">
            <CodeBlock code={agent.install_snippet} />
            <div className="mt-4 grid gap-1">
              {GUIDES.map(([site, how]) => (
                <details key={site} className="rounded-[10px] border border-line px-3 py-2">
                  <summary className="cursor-pointer text-[14px] font-semibold">{site}</summary>
                  <p className="mt-1 text-[14px] text-muted">{how}</p>
                </details>
              ))}
            </div>
          </Card>

          <Card n={3} title="Or send it to your developer">
            <DeveloperEmail agentId={agent.id} signedIn={agent.yours} />
          </Card>

          <Card n={4} title="No access to the website? Share a link">
            <p className="mb-3 text-muted">For WhatsApp Business, Instagram bios, Google Business listings and print.</p>
            <div className="flex flex-wrap items-center gap-2">
              <code className="rounded-[10px] bg-surface-2 px-3 py-2 text-[14px]">{share}</code>
              <CopyButton text={share} label="Copy link" />
              <a className="btn btn-secondary btn-small" href={share} target="_blank" rel="noopener noreferrer">Open</a>
            </div>
            {qr && (
              <div className="mt-4 flex items-end gap-4">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={qr} alt={`QR code for ${share}`} width={140} height={140} className="rounded-[12px] border border-line bg-white p-2" />
                <a className="btn btn-secondary btn-small" href={qr} download={`openawn-${host}-qr.png`}>Download QR code</a>
              </div>
            )}
          </Card>
        </ol>

        <aside className={`card self-start ${agent.live_at ? "border-accent-text/40 bg-accent-soft" : ""}`}>
          <h2 className="flex items-center gap-2 text-[18px]">
            {agent.live_at ? <Check className="text-accent-text" /> : <span className="dot pulse text-accent-text" />}
            {agent.live_at ? `Live on ${host}` : "Watching for it"}
          </h2>
          <p className="mt-2 text-[14px] text-muted">
            {agent.live_at
              ? "Your agent is on your site. Visitors can ask it questions now."
              : `This page turns green as soon as your agent loads on ${host}.`}
          </p>
          <p className="mt-3 text-[14px] text-muted">Your test chat and settings carry over. You can change the look any time.</p>
        </aside>
      </div>
    </div>
  );
}

function Card({ n, title, done, children }: { n: number; title: string; done?: boolean; children: React.ReactNode }) {
  return (
    <li className="card">
      <h2 className="mb-3 flex items-center gap-3 text-[20px]">
        <span className={`grid h-7 w-7 shrink-0 place-items-center rounded-full text-[14px] ${done ? "bg-accent text-on-accent" : "bg-surface-2"}`}>
          {done ? <Check size={14} /> : n}
        </span>
        {title}
      </h2>
      {children}
    </li>
  );
}

function DeveloperEmail({ agentId, signedIn }: { agentId: string; signedIn: boolean }) {
  const [email, setEmail] = useState("");
  const [state, setState] = useState<"idle" | "sending" | "sent">("idle");
  const [error, setError] = useState("");
  if (state === "sent") return <p className="text-muted">Sent to {email}, with the line and a short how-to.</p>;
  return (
    <form className="flex flex-wrap gap-2" onSubmit={async (e) => {
      e.preventDefault();
      setError("");
      setState("sending");
      try {
        await api.post(`/agents/${agentId}/install-email`, { email });
        setState("sent");
      } catch (err) {
        setState("idle");
        setError(err instanceof ApiError && err.status === 401 ? "Save your agent first (step 1), so the email comes from you." : err instanceof Error ? err.message : "Couldn't send it.");
      }
    }}>
      <label className="sr-only" htmlFor="dev-email">Developer's email</label>
      <input id="dev-email" className="input min-w-[220px] flex-1" type="email" required placeholder="developer@yourbusiness.com" value={email} onChange={(e) => setEmail(e.target.value)} />
      <button className="btn btn-secondary" disabled={state === "sending" || !signedIn}>Send</button>
      {!signedIn && <p className="helper w-full">Save your agent first (step 1).</p>}
      {error && <p className="w-full text-[14px] text-red-700">{error}</p>}
    </form>
  );
}
