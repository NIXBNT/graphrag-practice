"use client";

import { CloudCog, Database, FileCheck2, ShieldAlert } from "lucide-react";
import { Alert, PageHeading, Panel, SectionHeader, StatusBadge } from "@/components/ui";
import { useApp } from "@/lib/app-context";

export default function AdminPage() {
  const { persona, adminContext, data } = useApp();
  if (!persona.capabilities.includes("tenant:admin") && !adminContext) {
    return <><PageHeading title="Administration" description="Tenant and platform administration requires an explicit administrative capability." /><Alert tone="warning" title="Access not available">Your current identity has no administrative capability.</Alert></>;
  }
  const projection = data.health?.projection;
  const jobs = data.health?.jobs ?? {};
  const activeJobs = Object.values(jobs).reduce((sum, count) => sum + count, 0);
  const projectionStatus = String(projection?.status ?? "unavailable");
  return <>
    <PageHeading eyebrow="Mock-data environment operations" title="Administration" description="Read-only diagnostics derived from the active tenant ledger and projections." />
    <Alert tone="warning" title="Administrative context">Unrestricted access is a mock-data-only simplification unsuitable for real customer data. Tenant context and reason are recorded with every bypass request.</Alert>
    <div className="admin-stats"><div><Database /><span><strong>{data.sources.length}</strong>Visible governed sources</span><StatusBadge status="Operational" /></div><div><FileCheck2 /><span><strong>{data.workspaces.length}</strong>Assessment workspaces</span><StatusBadge status="Operational" /></div><div><CloudCog /><span><strong>{activeJobs}</strong>Active or failed jobs</span><StatusBadge status={activeJobs ? "Attention" : "Operational"} /></div><div><Database /><span><strong>{String(projection?.generation ?? "—")}</strong>Projection generation</span><StatusBadge status={projectionStatus} /></div></div>
    <div className="admin-grid"><Panel><SectionHeader title="Authoritative ledger" /><dl className="definition-list"><div><dt>Classification</dt><dd>{data.classification}</dd></div><div><dt>Ledger version</dt><dd>{data.health?.evidence_ledger?.ledger_version ?? "Unavailable"}</dd></div><div><dt>Visible review tasks</dt><dd>{data.queue.length}</dd></div><div><dt>As of</dt><dd>{data.as_of ?? "Unavailable"}</dd></div></dl></Panel><Panel><SectionHeader title="Projection diagnostics" /><dl className="definition-list"><div><dt>Status</dt><dd><StatusBadge status={projectionStatus} /></dd></div><div><dt>Generation</dt><dd>{String(projection?.generation ?? "Unavailable")}</dd></div><div><dt>Projected ledger version</dt><dd>{String(projection?.ledger_version ?? "Unavailable")}</dd></div><div><dt>Queued jobs</dt><dd>{jobs.queued ?? 0}</dd></div><div><dt>Running jobs</dt><dd>{jobs.running ?? 0}</dd></div><div><dt>Failed jobs</dt><dd>{jobs.failed ?? 0}</dd></div></dl></Panel><Panel className="span-2"><SectionHeader title="Mutation controls" /><div className="danger-zone"><ShieldAlert /><div><strong>Administrative mutations are API-governed</strong><p>This screen intentionally exposes no simulated reset, invitation, reconciliation or archive actions. Those controls will appear only when their persisted commands, confirmation workflow and audit responses are wired end to end.</p></div></div></Panel></div>
  </>;
}
