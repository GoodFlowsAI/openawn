"use client";

import { useState } from "react";
import { API_URL, api } from "@/lib/api";
import { Google, Mail } from "./icons";

// Google, or a one-time email link (no passwords). `next` is where to land after.
export function SignInButtons({ next }: { next: string }) {
  const [email, setEmail] = useState("");
  const [state, setState] = useState<"idle" | "sending" | "sent" | "error">("idle");
  const [error, setError] = useState("");
  const google = `${API_URL}/auth/google/start?next=${encodeURIComponent(next)}`;

  if (state === "sent")
    return (
      <div className="rounded-xl bg-accent-soft p-4 text-[14px]">
        <strong>Check your inbox.</strong> We sent a sign-in link to {email}. It works once, for 15 minutes.
        <div className="helper mt-1">Running OpenAwn locally without an email service? The link is in the API's log.</div>
      </div>
    );

  return (
    <div className="grid gap-3">
      <a className="btn btn-secondary" href={google}>
        <Google /> Continue with Google
      </a>
      <form
        className="flex flex-wrap gap-2"
        onSubmit={async (event) => {
          event.preventDefault();
          setState("sending");
          try {
            await api.post("/auth/email", { email, next });
            setState("sent");
          } catch (e) {
            setError(e instanceof Error ? e.message : "Couldn't send the email.");
            setState("error");
          }
        }}
      >
        <label className="sr-only" htmlFor="sign-in-email">Email</label>
        <input id="sign-in-email" className="input min-w-[200px] flex-1" type="email" required placeholder="you@business.com"
          value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" />
        <button className="btn btn-secondary" disabled={state === "sending"}>
          <Mail /> Continue with email
        </button>
      </form>
      {state === "error" && <p className="text-[13px] text-red-700">{error}</p>}
    </div>
  );
}
