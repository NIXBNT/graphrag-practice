"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, Download, FileArchive, FileText, History, ShieldCheck, X } from "lucide-react";
import { Alert, PageHeading, Panel, SectionHeader, StatusBadge } from "@/components/ui";
import { useApp } from "@/lib/app-context";
import { api } from "@/lib/api";
import type { Report } from "@/lib/types";

export default function ReportsPage() {
  const { persona, adminContext, data } = useApp();
  const [selected, setSelected] = useState<Report>();
  const [approval, setApproval] = useState<Report>();
  const reportList = data.reports;
  useEffect(() => { const id = new URLSearchParams(window.location.search).get("report"); if (id) setSelected(reportList.find((r) => r.id === id)); }, [reportList]);
  const canApprove = Boolean(adminContext) || persona.capabilities.includes("report:approve");
  return <>
    <PageHeading eyebrow="Versioned governed outputs" title="Reports" description="Drafts, immutable output versions, evidence packs and internal workflow approvals bound to exact hashes and pinned inputs." />
    <Alert tone="info" title="Internal workflow control">Approval is an attestation over one exact output version and hash. It is not an electronic signature, regulatory certification or GxP validation.</Alert>
    <Panel className="reports-panel"><SectionHeader title="Report and evidence-pack versions" count={reportList.length} /><div className="report-grid">{reportList.map((report) => <button key={report.id} onClick={() => setSelected(report)} className={selected?.id === report.id ? "selected" : ""}><span className="report-file"><FileText /></span><div className="report-primary"><span>{report.id} · {report.version}</span><strong>{report.title}</strong><small>{report.workspace}</small></div><div className="report-bound"><span>Bound inputs</span><strong>{report.baseline}</strong><small>{report.template}</small></div><div><StatusBadge status={report.status} /><small>{report.updated}</small></div></button>)}</div></Panel>
    {selected && <ReportDrawer report={selected} canApprove={canApprove} onApprove={() => setApproval(selected)} onClose={() => setSelected(undefined)} />}
    {approval && <ApprovalModal report={approval} onClose={() => setApproval(undefined)} />}
  </>;
}

function ReportDrawer({ report, canApprove, onApprove, onClose }: { report: Report; canApprove: boolean; onApprove: () => void; onClose: () => void }) {
  const { persona } = useApp();
  const download = async (kind: "download" | "evidence-pack") => {
    const blob = await api.downloadReport(report.id, kind, persona);
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = kind === "download" ? `${report.title}.pdf` : `${report.title}-evidence-pack.zip`;
    anchor.click();
    URL.revokeObjectURL(url);
  };
  return <div className="drawer-backdrop" role="presentation"><aside className="source-drawer report-drawer" role="dialog" aria-modal="true" aria-labelledby="report-title"><div className="modal-header"><div><h2 id="report-title">{report.title}</h2><p>{report.id} · immutable version {report.version}</p></div><button className="icon-button" aria-label="Close" onClick={onClose}><X /></button></div><div className="drawer-body"><div className="report-classification"><ShieldCheck />MOCK DATA / NON-PRODUCTION</div><div className="report-preview"><div className="preview-page"><span>Governed Evidence</span><strong>{report.title}</strong><p>{String(report.content?.summary ?? "Evidence-derived assessment report")}</p><hr /><small>Workspace</small><b>{report.workspace}</b><small>Evidence baseline</small><b>{report.baseline}</b><div className="preview-lines" /></div></div><dl className="definition-list"><div><dt>Output status</dt><dd><StatusBadge status={report.status} /></dd></div><div><dt>Output hash</dt><dd><code>{report.hash}</code></dd></div><div><dt>Report template</dt><dd>{report.template}</dd></div><div><dt>Approvals</dt><dd>{report.approvals} immutable attestation{report.approvals === 1 ? "" : "s"}</dd></div></dl><h3>Version history</h3><div className="version-history"><History /><div><strong>{report.version} · {report.status.replaceAll("_", " ")}</strong><small>{report.updated} · exact bound inputs preserved</small></div></div>{report.status === "approved" && <div className="version-history"><CheckCircle2 /><div><strong>Approval attestation verified</strong><small>Output hash and baseline match the recorded approval</small></div></div>}</div><div className="drawer-actions">{report.status === "approved" && <><button className="button" onClick={() => void download("download")}><Download size={15} />PDF</button><button className="button" onClick={() => void download("evidence-pack")}><FileArchive size={15} />Evidence pack</button></>}{report.status === "in_review" && canApprove && <button className="button button-primary" onClick={onApprove}><CheckCircle2 size={15} />Review and approve</button>}</div></aside></div>;
}

function ApprovalModal({ report, onClose }: { report: Report; onClose: () => void }) {
  const { persona } = useApp(); const [comment, setComment] = useState(""); const [confirmed, setConfirmed] = useState(false); const [busy, setBusy] = useState(false); const [done, setDone] = useState(false); const [error, setError] = useState<string>();
  const resultRows = Array.isArray(report.content?.results) ? report.content.results as { rule_id?: string; rule_version?: string }[] : [];
  const ruleVersions = resultRows.map((result) => `${result.rule_id} ${result.rule_version}`).join(", ") || "No assessment results bound";
  const approve = async () => { setBusy(true); try { await api.approveReport(report.id, comment, persona); setDone(true); } catch (e) { setError(e instanceof Error ? e.message : "Approval failed"); } finally { setBusy(false); } };
  return <div className="modal-backdrop"><div className="modal" role="dialog" aria-modal="true" aria-labelledby="approval-title"><div className="modal-header"><div><h2 id="approval-title">Approve exact output version</h2><p>{report.title} · {report.version}</p></div><button className="icon-button" onClick={onClose}><X /></button></div><div className="modal-body">{done ? <Alert tone="success" title="Approval attestation recorded">The approver, timestamp, comment, baseline, template, rule-engine version and exact output hash were bound immutably.</Alert> : <><Alert tone="warning" title="This approval is version-specific">Any content, baseline, template or rule-result change requires a new output version and new approval. Prior attestations remain historical.</Alert><dl className="definition-list"><div><dt>Evidence baseline</dt><dd>{report.baseline}</dd></div><div><dt>Output hash</dt><dd><code>{report.hash}</code></dd></div><div><dt>Template</dt><dd>{report.template}</dd></div><div><dt>Rule implementations</dt><dd>{ruleVersions}</dd></div></dl><label className="field">Approval comment<textarea value={comment} onChange={(e) => setComment(e.target.value)} /></label><label className="confirm-check"><input type="checkbox" checked={confirmed} onChange={(event) => setConfirmed(event.target.checked)} />I attest that I reviewed this exact mock-data output version.</label>{error && <Alert tone="warning" title="Approval failed">{error}</Alert>}</>}</div><div className="modal-actions"><button className="button" onClick={onClose}>{done ? "Close" : "Cancel"}</button>{!done && <button className="button button-primary" disabled={busy || !comment.trim() || !confirmed} onClick={() => void approve()}>{busy ? "Recording…" : "Record approval"}</button>}</div></div></div>;
}
