"use client";

import { useEffect, useState } from "react";
import { ArrowRight, CheckCircle2, ChevronRight, CircleAlert, History, Search, Send } from "lucide-react";
import { Alert, PageHeading, Panel, SectionHeader } from "@/components/ui";
import { useApp } from "@/lib/app-context";
import { api } from "@/lib/api";
import type { Investigation } from "@/lib/types";
import { InvestigationResponse } from "./investigation-response";

const suggestedInvestigations = [
  { question: "Was approval timely?", workspace: "Approval Timing Review" },
  { question: "What evidence links OOS assay ASSAY-004 to a deviation?", workspace: "Assay Deviation Review" },
  { question: "Which records disagree about material lot LOT-POLY-042?", workspace: "Coating Material Traceability" },
  { question: "Which instrument has a calibration gap?", workspace: "Equipment Calibration Governance" },
];

export default function InvestigationsPage() {
  const { persona, data } = useApp();
  const [selected, setSelected] = useState<Investigation>(data.investigations[0]);
  const [compose, setCompose] = useState(false);
  const linkedWorkspaceId = typeof window === "undefined" ? undefined : new URLSearchParams(window.location.search).get("workspace") ?? undefined;
  useEffect(() => { const p = new URLSearchParams(window.location.search); if (p.has("new")) setCompose(true); const id = p.get("response"); if (id) setSelected(data.investigations.find((i) => i.id === id) ?? data.investigations[0]); }, [data.investigations]);
  return <>
    <PageHeading eyebrow="Cited natural-language analysis" title="Investigations" description="Ask a bounded question against one assessment workspace and immutable evidence baseline. Responses are analysis records, not governed evidence or findings." actions={<button className="button button-primary" onClick={() => setCompose(true)}><Search size={16} />Investigate evidence</button>} />
    {compose ? <InvestigationComposer onCreated={(item) => { setSelected(item); setCompose(false); }} /> : <div className="investigation-layout"><Panel className="investigation-history"><SectionHeader title="Recent responses" count={data.investigations.length} /><div className="history-search"><Search /><input placeholder="Search your questions" aria-label="Search investigations" /></div>{data.investigations.map((item) => <button key={item.id} className={selected?.id === item.id ? "selected" : ""} onClick={() => setSelected(item)}><span className="investigation-status-icon">{item.status === "complete" ? <CheckCircle2 /> : item.status === "failed" ? <CircleAlert /> : <History />}</span><div><strong>{item.question}</strong><small>{item.workspace} · {item.created}</small><span>{item.citations.length} citations {item.unsupported && "· unsupported content noted"}</span></div><ChevronRight /></button>)}</Panel>{selected && <InvestigationResponse item={selected} />}</div>}
  </>;

  function InvestigationComposer({ onCreated }: { onCreated: (item: Investigation) => void }) {
    const [workspaceId, setWorkspaceId] = useState(linkedWorkspaceId && data.workspaces.some((item) => item.id === linkedWorkspaceId) ? linkedWorkspaceId : data.workspaces[0]?.id ?? "");
    const workspace = data.workspaces.find((item) => item.id === workspaceId) ?? data.workspaces[0];
    const [question, setQuestion] = useState(""); const [busy, setBusy] = useState(false); const [error, setError] = useState<string>();
    const submit = async () => { if (!question.trim() || !workspace) return; setBusy(true); setError(undefined); try { const created = await api.createInvestigation(question, workspace.id, persona); onCreated(created); } catch (e) { setError(e instanceof Error ? e.message : "Investigation could not be started"); } finally { setBusy(false); } };
    const chooseSuggestion = (suggestion: (typeof suggestedInvestigations)[number]) => {
      setQuestion(suggestion.question);
      const suggestedWorkspace = data.workspaces.find((item) => item.name === suggestion.workspace);
      if (suggestedWorkspace) setWorkspaceId(suggestedWorkspace.id);
    };
    return <Panel className="composer"><SectionHeader title="New investigation" description="Explicitly scoped, permission-filtered and recorded as an immutable response" /><div className="composer-body"><Alert tone="info" title="Bounded analysis only">Retrieved evidence is treated as untrusted content. This action cannot activate evidence, change an assessment or create a governed finding.</Alert><div className="field-grid"><label className="field">Assessment workspace<select value={workspaceId} onChange={(e) => setWorkspaceId(e.target.value)}>{data.workspaces.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}</select></label><label className="field">Pinned evidence baseline<input value={`${workspace?.baseline ?? ""} ${workspace?.baselineVersion ?? ""}`} readOnly /></label></div><label className="field question-field">Question<textarea autoFocus value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="For example: Was the assay run on calibrated equipment by trained analysts?" /></label><div className="suggested-questions"><span>Suggested questions</span>{suggestedInvestigations.map((suggestion) => <button type="button" onClick={() => chooseSuggestion(suggestion)} key={suggestion.question}>{suggestion.question}<ArrowRight /></button>)}</div>{error && <Alert tone="warning" title="Investigation failed">{error}</Alert>}</div><div className="modal-actions"><button className="button" onClick={() => setCompose(false)}>Cancel</button><button className="button button-primary" disabled={!question.trim() || busy} onClick={() => void submit()}><Send size={15} />{busy ? "Starting…" : "Run investigation"}</button></div></Panel>;
  }
}
