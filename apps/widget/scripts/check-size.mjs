// Fails when the built widget passes 30 KB gzipped (docs/design.md, launch criteria).
import { readFileSync } from "node:fs";
import { gzipSync } from "node:zlib";

const LIMIT = 30 * 1024;
const file = new URL("../dist/widget.js", import.meta.url);
const size = gzipSync(readFileSync(file)).length;
console.log(`widget.js: ${(size / 1024).toFixed(1)} KB gzipped (limit 30 KB)`);
if (size > LIMIT) process.exit(1);
