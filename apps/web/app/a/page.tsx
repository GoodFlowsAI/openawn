"use client";

// The signed-in owner's agents.

import Link from "next/link";
import { useEffect, useState } from "react";
import { Logo } from "@/components/logo";
import { SignInButtons } from "@/components/sign-in-card";
import { StatusPill } from "@/components/status-pill";
import { UrlForm } from "@/components/url-form";
import { ApiError, api, hostOf } from "@/lib/api";
import type { Agent } from "@/lib/types";

export default function YourAgents() {
  const [agents, setAgents] = useState<Agent[] | null>(null);
  const [signedOut, setSignedOut] = useState(false);
  useEffect(() => {
    api.get<Agent[]>("/agents").then(setAgents, (e) => { if (e instanceof ApiError && e.status === 401) setSignedOut(true); });
  }, []);

  return (
    <main className="mx-auto max-w-[760px] px-6 py-10">
      <Logo />
      <h1 className="mt-10 text-[32px]">Your agents</h1>
      {signedOut && (
        <div className="card mt-6 max-w-[480px]">
          <p className="mb-4 text-muted">Sign in to see the agents saved to your account.</p>
          <SignInButtons next="/a" />
        </div>
      )}
      {agents?.length === 0 && <p className="mt-4 text-muted">No agents saved yet.</p>}
      <ul className="mt-6 grid gap-3">
        {agents?.map((a) => (
          <li key={a.id}>
            <Link href={`/a/${a.id}`} className="card flex flex-wrap items-center gap-3 no-underline hover:border-ink">
              <div className="flex-1">
                <div className="font-semibold">{a.name ?? hostOf(a.site_url)}</div>
                <div className="helper">{hostOf(a.site_url)} · {a.pages.indexed} pages</div>
              </div>
              <StatusPill agent={a} />
            </Link>
          </li>
        ))}
      </ul>
      <h2 className="mb-3 mt-10 text-[20px]">Build another</h2>
      <UrlForm />
    </main>
  );
}
