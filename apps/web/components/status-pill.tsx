import { hostOf } from "@/lib/api";
import type { Agent } from "@/lib/types";

export function StatusPill({ agent }: { agent: Agent }) {
  if (agent.live_at)
    return (
      <span className="pill pill-live">
        <span className="dot" /> Live on {hostOf(agent.site_url)}
      </span>
    );
  return <span className="pill pill-neutral">Not on your site yet</span>;
}
