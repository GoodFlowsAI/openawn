"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiError, api } from "./api";
import type { Agent, User } from "./types";

// The agent and the signed-in user (null when signed out), for one page.
export function useAgentAndUser(agentId: string) {
  const [agent, setAgent] = useState<Agent | null>(null);
  const [user, setUser] = useState<User | null | undefined>(undefined);
  const [error, setError] = useState<{ status: number; message: string } | null>(null);

  const refresh = useCallback(async () => {
    try {
      setAgent(await api.get<Agent>(`/agents/${agentId}`));
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? { status: e.status, message: e.message } : { status: 0, message: "We couldn't reach OpenAwn." });
    }
  }, [agentId]);

  useEffect(() => {
    refresh();
    api.get<User>("/auth/me").then(setUser, () => setUser(null));
  }, [refresh]);

  return { agent, user, error, refresh, setAgent };
}

export const SUGGESTIONS = ["What do you offer?", "How can I contact you?", "Where are you located?", "നിങ്ങളെ എങ്ങനെ ബന്ധപ്പെടാം?"];
