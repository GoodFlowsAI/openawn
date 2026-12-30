// How the app runs on Cloudflare Workers (OpenNext adapter). The defaults are enough:
// no cache storage yet, every page is rendered on request or served as a static file.
import { defineCloudflareConfig } from "@opennextjs/cloudflare";

export default defineCloudflareConfig();
