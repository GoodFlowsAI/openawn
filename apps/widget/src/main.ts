// The entry point: <script src=".../widget.js" data-agent="AGENT_ID" defer></script>

import { getSettings } from "./api";
import { startChat } from "./chat";
import { type Config, readConfig } from "./config";
import { createView } from "./view";

declare global {
  interface Window {
    __openawnLoaded?: boolean;
  }
}

export async function mount(config: Config, parent: HTMLElement = document.body): Promise<ShadowRoot | null> {
  let settings;
  try {
    settings = await getSettings(config.apiUrl, config.agentId);
  } catch (error) {
    console.warn("OpenAwn: the chat widget could not load its settings.", error);
    return null;
  }
  const host = document.createElement("div");
  host.id = "openawn-widget";
  parent.append(host);
  const root = host.attachShadow({ mode: "open" });
  const position = config.position ?? settings.position ?? "right";
  startChat(createView(root, settings, position), config, settings);
  return root;
}

function boot(): void {
  const script = document.currentScript as HTMLScriptElement | null;
  const config = script && readConfig(script);
  if (!config) {
    console.warn('OpenAwn: add data-agent="YOUR_AGENT_ID" to the widget\'s script tag.');
    return;
  }
  if (window.__openawnLoaded) return; // the script tag was added twice
  window.__openawnLoaded = true;
  const start = () => void mount(config);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
}

if (typeof document !== "undefined" && document.currentScript) boot();
