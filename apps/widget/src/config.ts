// What the script tag says: which agent, which API, which side.
//
//   <script src="https://example.com/widget.js" data-agent="AGENT_ID" defer></script>
//
// data-api is optional: by default the API is where widget.js came from.

export interface Config {
  agentId: string;
  apiUrl: string;
  position: "right" | "left" | null; // null: the owner's choice from the settings
}

export function readConfig(script: HTMLScriptElement): Config | null {
  const agentId = script.dataset.agent;
  if (!agentId) return null;
  const api = script.dataset.api || new URL(script.src, location.href).origin;
  return {
    agentId,
    apiUrl: api.replace(/\/+$/, ""),
    position: script.dataset.position === "left" || script.dataset.position === "right" ? script.dataset.position : null,
  };
}
