"use client";

// The share page: the agent on its own page, for the link and QR code. Public.

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ChatPanel } from "@/components/chat-panel";
import { api } from "@/lib/api";
import type { WidgetSettings } from "@/lib/types";

export default function SharePage() {
  const { agentId } = useParams<{ agentId: string }>();
  const [settings, setSettings] = useState<WidgetSettings | null>(null);
  const [missing, setMissing] = useState(false);

  useEffect(() => {
    api.get<WidgetSettings>(`/agents/${agentId}/widget`).then(setSettings, () => setMissing(true));
  }, [agentId]);

  if (missing) return <p className="p-10 text-muted">This page isn't available.</p>;
  if (!settings) return <p className="p-10 text-muted">Loading…</p>;

  return (
    <main className="mx-auto flex min-h-screen max-w-[720px] flex-col px-4 py-8">
      <h1 className="text-[28px]">{settings.name}</h1>
      <p className="mb-5 mt-1 text-muted">Ask anything about {settings.site_host}. Answers come from its website.</p>
      <ChatPanel agentId={agentId} name={settings.name} host={settings.site_host} color={settings.color}
        greeting={settings.greeting} suggestions={settings.starter_questions} className="min-h-[560px] flex-1" />
    </main>
  );
}
