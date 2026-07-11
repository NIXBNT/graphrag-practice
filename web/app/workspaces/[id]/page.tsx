"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { ArrowLeft, BookOpen, CheckCircle2, CircleAlert, Clock3, FileCheck2, GitCompare, Play, Search, ShieldCheck } from "lucide-react";
import { Alert, PageHeading, Panel, SectionHeader, StatusBadge } from "@/components/ui";
import { useApp } from "@/lib/app-context";
import { api } from "@/lib/api";

const results = [
  { rule: "equipment.calibration_valid_at_execution", label: "Instrument calibration valid at execution time", status: "satisfied", evidence: "Calibration certificate CAL-PLR04-26 · 2 citations", detail: "PLR-04 valid through 12 Aug 2026" },
  { rule: "analyst.training_for_effective_sop", label: "Analyst trained for effective SOP version", status: "satisfied", evidence: "Training register row 42 · 1 citation", detail: "M. Tan trained for SOP-MIC-07 v3" },
  { rule: "sample.required_result_report_path", label: "Required sample, result and report relationships", status: "indeterminate", evidence: "3 sources · 4 citations", detail: "Reviewer linkage for plate count unavailable" },
  { rule: "deviation.disposition_before_release", label: "Deviation disposition recorded before release", status: "contradictory", evidence: "DEV-2025-014 · 2 citations", detail: "Two source timestamps disagree" },
  { rule: "approval.required_source_evidence", label: "Required approval and source evidence", status: "not_satisfied", evidence: "1 source · 1 citation", detail: "Secondary approval record absent" },
];

export default function WorkspaceDetail() {
  const params = useParams<{ id: string }>();
  const { persona, data, mode, adminContext } = useApp();
  const workspace = data.workspaces.find((item) => item.id === params.id) ?? data.workspaces[0];
  const [tab, setTab] = useState("overview");
  const [running, setRunning] = useState(false);
  const [runDone, setRunDone] = useState(false);
  const canRun = Boolean(adminContext) || persona.capabilities.includes("assessment:run");
  const run = async () => { setRunning(true); try { if (mode === "live") await api.runAssessment(workspace.id, persona); else await new Promise((r) => setTimeout(r, 900)); setRunDone(true); setTab("results"); } finally { setRunning(false); } };
  return <>
    <Link href="/workspaces" className="back-link"><ArrowLeft size={15} />All workspaces</Link>
    <PageHeading title={workspace.name} description={workspace.purpose} actions={<><StatusBadge status={workspace.status} /><Link href={`/investigations?new=true&workspace=${workspace.id}`} className="button"><Search size={15} />Investigate</Link>{canRun && <button className="button button-primary" disabled={running} onClick={() => void run()}><Play size={15} />{running ? "Starting…" : "Run assessment"}</button>}</>} />
    {runDone && <Alert tone="success" title="Assessment run queued">The run is bound to baseline {workspace.baselineVersion}, template {workspace.templateVersion} and the current rule implementation versions.</Alert>}
    <nav className="tabs" aria-label="Workspace sections">{["overview", "baseline", "results", "findings", "activity"].map((item) => <button key={item} aria-current={tab === item ? "page" : undefined} onClick={() => setTab(item)}>{item}</button>)}</nav>
    {tab === "overview" && <div className="workspace-detail-grid"><Panel><SectionHeader title="Pinned assessment configuration" /><dl className="definition-list workspace-definition"><div><dt>Published template</dt><dd>{workspace.template} · {workspace.templateVersion}</dd></div><div><dt>Evidence baseline</dt><dd>{workspace.baseline} · {workspace.baselineVersion}</dd></div><div><dt>Rule implementation</dt><dd>ruleset 2026.07.1</dd></div><div><dt>Core ontology</dt><dd>laboratory-ontology v1.3</dd></div><div><dt>Site scope</dt><dd>{workspace.site}</dd></div></dl></Panel><Panel><SectionHeader title="Current status" /><div className="status-summary"><div><strong>{workspace.progress}%</strong><span>Assessment complete</span></div><div><strong>{workspace.openFindings}</strong><span>Open findings</span></div><div><strong>{workspace.pendingApprovals}</strong><span>Pending approvals</span></div></div><div className="next-step"><CircleAlert /><div><strong>{workspace.nextAction}</strong><p>{workspace.refreshAvailable ? "Two promoted source revisions are available. The current baseline remains unchanged until an authorised assessor accepts a reviewed diff." : "Continue the current governed workflow from its exact pinned inputs."}</p></div></div></Panel><Panel className="span-2"><SectionHeader title="Assessment flow" /><div className="assessment-flow"><span className="complete"><CheckCircle2 />Scope defined</span><i /><span className="complete"><CheckCircle2 />Baseline pinned</span><i /><span className="complete"><CheckCircle2 />Rules executed</span><i /><span><Clock3 />Findings triage</span><i /><span><ShieldCheck />Output approval</span></div></Panel></div>}
    {tab === "baseline" && <div className="workspace-detail-grid"><Panel className="span-2"><SectionHeader title={`Evidence baseline ${workspace.baselineVersion}`} description="Immutable selection used by current assessments and investigations" action={workspace.refreshAvailable ? <button className="button button-small"><GitCompare size={14} />Review refresh diff</button> : undefined} /><div className="baseline-metrics"><div><strong>18</strong><span>Exact source revisions</span></div><div><strong>224</strong><span>Active claim versions</span></div><div><strong>37</strong><span>Entity assertions</span></div><div><strong>12</strong><span>Projection generation</span></div></div><Alert tone="info" title="Stable governed inputs">New uploads, promoted claims and permission changes never enter this baseline silently. Historical runs continue to resolve these versions.</Alert></Panel></div>}
    {tab === "results" && <Panel><SectionHeader title="Immutable assessment results" count={results.length} description="Deterministic statuses with exact rule inputs and source evidence" /><div className="result-list">{results.map((result) => <div key={result.rule}><span className={`result-icon status-${result.status}`}><FileCheck2 /></span><div><strong>{result.label}</strong><code>{result.rule}</code><p>{result.detail}</p></div><div><StatusBadge status={result.status} /><button className="text-link">{result.evidence}</button></div></div>)}</div></Panel>}
    {tab === "findings" && <Panel><SectionHeader title="Finding register" count={workspace.openFindings} /><div className="finding-row"><FlagIcon /><div><strong>Missing secondary review evidence</strong><span>Open · high severity · from 2 immutable results</span></div><button className="button button-small">Open history</button></div><div className="finding-row"><FlagIcon /><div><strong>Conflicting deviation disposition time</strong><span>Under review · medium severity · from 1 result</span></div><button className="button button-small">Open history</button></div></Panel>}
    {tab === "activity" && <Panel><SectionHeader title="Governed activity" /><div className="audit-list">{["Assessment run completed against baseline v4", "Baseline refresh proposal created", "Investigation INV-2026-0182 validated", "Workspace scope updated with optimistic concurrency"].map((activity, i) => <div key={activity}><span className="audit-dot" /><div><strong>{activity}</strong><small>{i === 0 ? "18 minutes ago" : `${i + 1} days ago`} · correlation corr-{2081 - i}-demo</small></div></div>)}</div></Panel>}
  </>;
}

function FlagIcon() { return <span className="finding-icon"><BookOpen size={17} /></span>; }
