import Link from "next/link";
import { Logo } from "./logo";

export function AgentError({ status, message, agentId }: { status: number; message: string; agentId: string }) {
  const title = status === 404 ? "We can't find this agent" : status === 403 ? "This agent is saved to another account" : "Something went wrong";
  return (
    <main className="mx-auto max-w-[560px] px-6 py-20">
      <Logo />
      <h1 className="mt-10 text-[32px]">{title}</h1>
      <p className="mt-3 text-muted">{status === 403 ? "Sign in with the account that saved it." : message}</p>
      <div className="mt-6 flex gap-3">
        {status === 403 && <Link className="btn btn-primary" href={`/a/${agentId}/install`}>Sign in</Link>}
        <Link className="btn btn-secondary" href="/">Build a new agent</Link>
      </div>
    </main>
  );
}
