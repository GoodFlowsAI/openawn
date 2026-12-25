"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useAgent } from "@/components/agent-context";
import { api } from "@/lib/api";
import { when } from "@/lib/format";
import type { Lead } from "@/lib/types";

export default function Leads() {
  const { agent } = useAgent();
  const [leads, setLeads] = useState<Lead[] | null>(null);
  useEffect(() => {
    api.get<Lead[]>(`/agents/${agent.id}/leads`).then(setLeads, () => setLeads([]));
  }, [agent.id]);

  return (
    <div className="grid max-w-[1100px] gap-6">
      <h1 className="text-[32px]">Leads</h1>
      <p className="-mt-3 text-muted">
        When your agent isn't sure, it asks the visitor for a name and phone number.{" "}
        {agent.yours ? "Each lead is also emailed to you." : <>Save your agent to get each lead by email. <Link href={`/a/${agent.id}/install`} className="font-semibold">Save it</Link></>}
      </p>
      {leads?.length === 0 && <div className="card text-muted">No leads yet.</div>}
      {leads && leads.length > 0 && (
        <div className="card overflow-x-auto p-0">
          <table className="table">
            <thead>
              <tr><th>Name</th><th>Phone or email</th><th>What they asked</th><th>When</th><th>Email to you</th></tr>
            </thead>
            <tbody>
              {leads.map((l) => (
                <tr key={l.id}>
                  <td className="font-semibold">{l.name}</td>
                  <td>{l.phone && <a href={`tel:${l.phone}`}>{l.phone}</a>}{l.phone && l.email && <br />}{l.email && <a href={`mailto:${l.email}`}>{l.email}</a>}</td>
                  <td className="max-w-[340px]">{l.question}</td>
                  <td className="whitespace-nowrap">{when(l.created_at)}</td>
                  <td>{l.emailed_at ? <span className="pill pill-live">Sent</span> : <span className="pill pill-neutral">Not sent</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
