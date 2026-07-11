"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { ArrowLeft, BookOpen, CheckCircle2, CircleAlert, Clock3, FileCheck2, Play, Search, ShieldCheck } from "lucide-react";
import { Alert, PageHeading, Panel, SectionHeader, StatusBadge } from "@/components/ui";
import { useApp } from "@/lib/app-context";
import { api } from "@/lib/api";

export default function WorkspaceDetail() {
  const params = useParams<{ id: string }>();
  const { persona, data, adminContext, refresh } = useApp();
  const workspace = data.workspaces.find((item) => item.id === params.id);
  const [tab, setTab] = useState("overview");
  const [running, setRunning] = useState(false);
  const [runDone, setRunDone] = useState(false);
  const results = workspace?.results ?? [];
  const canRun = Boolean(adminContext) || persona.capabilities.includes("assessment:run");
  if (!workspace) return <><Link href="/workspaces" className="back-link"><ArrowLeft size={15} />All workspaces</Link><Alert tone="warning" title="Workspace not found">No authorised workspace matches this route.</Alert></>;
  const run = async () => { setRunning(true); try { await api.runAssessment(workspace.id, persona); await refresh(); setRunDone(true); setTab("results"); } finally { setRunning(false); } };
  return <>
    <Link href="/workspaces" className="back-link"><ArrowLeft size={15} />All workspaces</Link>
    <PageHeading title={workspace.name} description={workspace.purpose} actions={<><StatusBadge status={workspace.status} /><Link href={`/investigations?new=true&workspace=${workspace.id}`} className="button"><Search size={15} />Investigate</Link>{canRun && <button className="button button-primary" disabled={running} onClick={() => void run()}><Play size={15} />{running ? "Starting…" : "Run assessment"}</button>}</>} />
    {runDone && <Alert tone="success" title="Assessment run queued">The run is bound to baseline {workspace.baselineVersion}, template {workspace.templateVersion} and the current rule implementation versions.</Alert>}
    <nav className="tabs" aria-label="Workspace sections">{["overview", "baseline", "results", "findings", "activity"].map((item) => <button key={item} aria-current={tab === item ? "page" : undefined} onClick={() => setTab(item)}>{item}</button>)}</nav>
    {tab === "overview" && <div className="workspace-detail-grid"><Panel><SectionHeader title="Pinned assessment configuration" /><dl className="definition-list workspace-definition"><div><dt>Published template</dt><dd>{workspace.template} · {workspace.templateVersion}</dd></div><div><dt>Evidence baseline</dt><dd>{workspace.baseline} · {workspace.baselineVersion}</dd></div><div><dt>Rule implementations</dt><dd>{results.length ? results.map((result) => `${result.rule} ${result.rule_version}`).join(", ") : "No completed run"}</dd></div><div><dt>Ontology configuration</dt><dd>{String(workspace.templateConfig?.ontology_version ?? "Not configured")}</dd></div><div><dt>Site scope</dt><dd>{workspace.site}</dd></div></dl></Panel><Panel><SectionHeader title="Current status" /><div className="status-summary"><div><strong>{workspace.progress}%</strong><span>Workflow complete</span></div><div><strong>{workspace.proposedFindings}</strong><span>Proposed findings</span></div><div><strong>{workspace.pendingApprovals}</strong><span>Pending approvals</span></div></div><div className="next-step"><CircleAlert /><div><strong>{workspace.nextAction}</strong><p>Continue from the persisted baseline, results and output state shown here.</p></div></div></Panel><Panel className="span-2"><SectionHeader title="Assessment flow" /><div className="assessment-flow"><span className="complete"><CheckCircle2 />Scope defined</span><i /><span className={workspace.baselineId ? "complete" : ""}>{workspace.baselineId ? <CheckCircle2 /> : <Clock3 />}Baseline pinned</span><i /><span className={results.length ? "complete" : ""}>{results.length ? <CheckCircle2 /> : <Clock3 />}Rules executed</span><i /><span className={workspace.proposedFindings === 0 && results.length ? "complete" : ""}><Clock3 />Findings triage</span><i /><span className={workspace.pendingApprovals === 0 && workspace.status === "Complete" ? "complete" : ""}><ShieldCheck />Output approval</span></div></Panel></div>}
    {tab === "baseline" && <div className="workspace-detail-grid"><Panel className="span-2"><SectionHeader title={`Evidence baseline ${workspace.baselineVersion}`} description="Immutable selection used by current assessments and investigations" /><div className="baseline-metrics"><div><strong>{workspace.baselineRevisionCount ?? 0}</strong><span>Exact source revisions</span></div><div><strong>{workspace.baselineClaimCount ?? 0}</strong><span>Active claim versions</span></div><div><strong>{results.reduce((sum, result) => sum + result.evidence.length, 0)}</strong><span>Rule evidence references</span></div><div><strong>{workspace.assessmentRunId ? 1 : 0}</strong><span>Completed run</span></div></div><Alert tone="info" title="Stable governed inputs">Every displayed result resolves to claim IDs and native locators in this immutable baseline.</Alert></Panel></div>}
    {tab === "results" && <Panel><SectionHeader title="Immutable assessment results" count={results.length} description="Deterministic statuses with exact rule inputs and source evidence" /><div className="result-list">{results.map((result) => <div key={result.rule}><span className={`result-icon status-${result.status}`}><FileCheck2 /></span><div><strong>{result.label}</strong><code>{result.rule}</code><p>{result.detail}</p></div><div><StatusBadge status={result.status} /><span className="text-link">{result.evidence.length} cited claims</span></div></div>)}</div>{!results.length && <Alert tone="info" title="No assessment results">Run an assessment against the pinned baseline to create immutable results.</Alert>}</Panel>}
    {tab === "findings" && <Panel><SectionHeader title="Proposed findings" count={workspace.proposedFindings} />{results.filter((result) => result.status !== "satisfied").map((result) => <div className="finding-row" key={result.id}><FlagIcon /><div><strong>{result.label}</strong><span>{result.status.replaceAll("_", " ")} · from {result.evidence.length} exact evidence claims</span></div><StatusBadge status={result.status} /></div>)}</Panel>}
    {tab === "activity" && <Panel><SectionHeader title="Governed activity" /><div className="audit-list"><div><span className="audit-dot" /><div><strong>{workspace.assessmentRunId ? "Assessment run completed" : "Workspace created"}</strong><small>{workspace.activity}{workspace.assessmentRunId ? ` · run ${workspace.assessmentRunId}` : ""}</small></div></div></div></Panel>}
  </>;
}

function FlagIcon() { return <span className="finding-icon"><BookOpen size={17} /></span>; }
