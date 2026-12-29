// Serves the chat widget from this app at /widget.js (the install line points here
// locally). Build it first: cd ../widget && pnpm build.
import { copyFileSync, existsSync, mkdirSync } from "node:fs";

const from = new URL("../../widget/dist/widget.js", import.meta.url);
const to = new URL("../public/widget.js", import.meta.url);
if (existsSync(from)) {
  // public/ is not in git (widget.js is ignored), so a fresh checkout has no such folder.
  mkdirSync(new URL("../public/", import.meta.url), { recursive: true });
  copyFileSync(from, to);
} else console.warn("widget.js not built yet: run `pnpm build` in apps/widget first.");
