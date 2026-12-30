"use client";

import { createContext, useContext } from "react";
import type { Agent, User } from "@/lib/types";

export interface AgentState {
  agent: Agent;
  user: User | null | undefined; // undefined while loading
  refresh: () => Promise<void>;
  setAgent: (agent: Agent) => void;
}

export const AgentContext = createContext<AgentState | null>(null);

export function useAgent(): AgentState {
  const state = useContext(AgentContext);
  if (!state) throw new Error("useAgent outside the dashboard");
  return state;
}
