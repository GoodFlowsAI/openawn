"use client";

import { useState } from "react";
import { Copy } from "./icons";

export function CopyButton({ text, label = "Copy code" }: { text: string; label?: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      type="button"
      className="btn btn-secondary btn-small"
      onClick={async () => {
        await navigator.clipboard.writeText(text);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      }}
    >
      <Copy size={16} /> {copied ? "Copied" : label}
    </button>
  );
}

export function CodeBlock({ code }: { code: string }) {
  return (
    <div className="grid gap-3">
      <pre className="code"><code>{code}</code></pre>
      <div><CopyButton text={code} /></div>
    </div>
  );
}
