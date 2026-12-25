"use client";

import { useCallback, useEffect, useState } from "react";
import { useAgent } from "@/components/agent-context";
import { Refresh } from "@/components/icons";
import { ApiError, api } from "@/lib/api";
import { when } from "@/lib/format";
import type { Job, PageRow } from "@/lib/types";
import { usePoll } from "@/lib/use-poll";

export default function Knowledge() {
  const { agent, refresh } = useAgent();
  const [pages, setPages] = useState<PageRow[] | null>(null);
  const [job, setJob] = useState<Job | null>(null);
  const [jobId, setJobId] = useState<number | null>(null);
  const [error, setError] = useState("");
  const load = useCallback(() => api.get<PageRow[]>(`/agents/${agent.id}/pages`).then(setPages), [agent.id]);
  useEffect(() => { load(); }, [load]);

  const running = jobId !== null && job?.status !== "done" && job?.status !== "failed";
  usePoll(async () => {
    const next = await api.get<Job>(`/jobs/${jobId}`);
    setJob(next);
    if (next.status === "done" || next.status === "failed") { await load(); await refresh(); }
  }, 1500, running);

  const counts = (status: string) => pages?.filter((p) => p.status === status).length ?? 0;

  return (
    <div className="grid max-w-[1100px] gap-6">
      <div className="flex flex-wrap items-center gap-4">
        <h1 className="flex-1 text-[32px]">Knowledge</h1>
        <button className="btn btn-secondary" disabled={running} onClick={async () => {
          setError("");
          try {
            const { job_id } = await api.post<{ job_id: number }>(`/agents/${agent.id}/resync`);
            setJob(null); setJobId(job_id);
          } catch (e) { setError(e instanceof ApiError ? e.message : "Couldn't start the re-sync."); }
        }}>
          <Refresh /> {running ? `Re-syncing… ${job?.progress.pages_done ?? 0} of ${job?.progress.pages_total || "?"}` : "Re-sync now"}
        </button>
      </div>
      <p className="-mt-3 text-muted">
        Everything your agent knows comes from these pages of {agent.site_url}.
        {agent.last_synced_at && ` Last read ${when(agent.last_synced_at)}.`}
      </p>
      {error && <p className="text-[14px] text-red-700">{error}</p>}
      {job?.status === "failed" && <p className="text-[14px] text-red-700">The re-sync failed: {job.error}</p>}
      <div className="flex flex-wrap gap-2">
        <span className="pill pill-live">{counts("indexed")} learned</span>
        <span className="pill pill-neutral">{counts("skipped")} skipped</span>
        {counts("failed") > 0 && <span className="pill pill-neutral">{counts("failed")} couldn't load</span>}
        <span className="pill pill-neutral">{agent.pages.chunks} passages</span>
      </div>
      <div className="card overflow-x-auto p-0">
        <table className="table">
          <thead><tr><th>Page</th><th>Status</th><th>Passages</th><th>Read</th></tr></thead>
          <tbody>
            {pages?.map((p) => (
              <tr key={p.url}>
                <td className="max-w-[460px]">
                  <div className="font-semibold">{p.title || "(no title)"}</div>
                  <a className="helper break-all" href={p.url} target="_blank" rel="noopener noreferrer">{p.url}</a>
                </td>
                <td>
                  {p.status === "indexed" ? <span className="pill pill-live">Learned</span> : (
                    <span className="pill pill-neutral" title={p.reason ?? undefined}>{p.status === "skipped" ? "Skipped" : "Couldn't load"}</span>
                  )}
                  {p.reason && <div className="helper mt-1">{p.reason}</div>}
                </td>
                <td>{p.chunk_count}</td>
                <td className="whitespace-nowrap">{when(p.fetched_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {pages?.length === 0 && <p className="p-6 text-muted">No pages yet.</p>}
      </div>
    </div>
  );
}
