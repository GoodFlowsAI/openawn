import type { NextConfig } from "next";

// The browser calls the API through /api on this app's own address, so the sign-in
// cookie is first-party. The chat itself calls the API directly, like the widget.
const API_URL = process.env.API_URL ?? "http://localhost:8000";

const config: NextConfig = {
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_URL}/:path*` }];
  },
};

export default config;
