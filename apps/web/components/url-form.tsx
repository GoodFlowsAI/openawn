"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Arrow, Globe } from "./icons";

export function UrlForm({ onAccent = false }: { onAccent?: boolean }) {
  const router = useRouter();
  const [url, setUrl] = useState("");
  return (
    <form
      className="flex max-w-[560px] flex-wrap gap-2"
      onSubmit={(e) => {
        e.preventDefault();
        const site = url.trim();
        if (site) router.push(`/build?url=${encodeURIComponent(site)}`);
      }}
    >
      <label className="sr-only" htmlFor="site-url">Your website address</label>
      <div className="relative min-w-[240px] flex-1">
        <Globe className="pointer-events-none absolute left-3.5 top-[13px] text-muted" />
        <input id="site-url" className="input pl-11" required placeholder="yourwebsite.com" inputMode="url"
          autoComplete="url" value={url} onChange={(e) => setUrl(e.target.value)} />
      </div>
      <button className={`btn ${onAccent ? "bg-[#0E1411] text-white" : "btn-primary"}`}>Build my agent <Arrow /></button>
    </form>
  );
}
