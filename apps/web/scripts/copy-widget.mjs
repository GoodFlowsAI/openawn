// Serves the chat widget from this app at /widget.js (the install line points here
// locally). Build it first: cd ../widget && pnpm build.
import { copyFileSync, existsSync } from "node:fs";

const from = new URL("../../widget/dist/widget.js", import.meta.url);
const to = new URL("../public/widget.js", import.meta.url);
if (existsSync(from)) copyFileSync(from, to);
else console.warn("widget.js not built yet: run `pnpm build` in apps/widget first.");
