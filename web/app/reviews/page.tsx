"use client";

import { useEffect, useState } from "react";
import { Check, ChevronRight, FileCheck2, GitMerge, Link2, MessageSquareText, Search, X } from "lucide-react";
import { Alert, PageHeading, Panel, SectionHeader, StatusBadge, Timestamp } from "@/components/ui";
import { useApp } from "@/lib/app-context";

const tabs = ["All reviews", "Candidate evidence", "Mappings", "Entity links", "Proposed findings", "Approvals"];
const linkedTabs: Record<string, string> = {
  candidate: "Candidate evidence",
  mapping: "Mappings",
  entity: "Entity links",
  finding: "Proposed findings",
  approval: "Approvals",
};
const tabKinds: Record<string, string> = {
  "Candidate evidence": "candidate",
  Mappings: "mapping",
  "Entity links": "entity",
  "Proposed findings": "finding",
  Approvals: "approval",
};

function matchesTab(kind: string, tab: string) {
  return tab === "All reviews" || kind.toLowerCase().includes(tabKinds[tab] ?? "");
}

export default function ReviewsPage() {
  const { persona, data, adminContext } = useApp();
  const [tab, setTab] = useState("All reviews");
  const [selected, setSelected] = useState(data.queue.find((item) => Boolean(adminContext) || persona.capabilities.includes(item.capability)));
  useEffect(() => {
    const requestedType = new URLSearchParams(window.location.search).get("type");
    const linkedTab = requestedType ? linkedTabs[requestedType] : undefined;
    if (!linkedTab) return;
    setTab(linkedTab);
    setSelected(data.queue.find((item) =>
      (Boolean(adminContext) || persona.capabilities.includes(item.capability))
      && (item.kind.toLowerCase().includes(requestedType!) || (requestedType === "approval" && item.kind.includes("approval")))
    ));
  }, [adminContext, data.queue, persona.capabilities]);
  const items = data.queue.filter((item) => (Boolean(adminContext) || persona.capabilities.includes(item.capability)) && matchesTab(item.kind, tab));
  return <>
    <PageHeading eyebrow="Governed work queues" title="Reviews" description="Inspect exact evidence, history and pinned inputs before making an authorised decision. Summary cards never change governed state." />
    <div className="review-tabs" role="tablist" aria-label="Review types">{tabs.map((item) => <button role="tab" aria-selected={tab === item} onClick={() => setTab(item)} key={item}>{item}<span>{data.queue.filter((q) => matchesTab(q.kind, item)).length}</span></button>)}</div>
    <div className="review-layout"><Panel className="review-queue"><SectionHeader title={tab} count={items.length} /><div className="review-search"><Search /><input placeholder="Search this queue" aria-label="Search review queue" /></div>{items.map((item) => <button className={selected?.id === item.id ? "selected" : ""} key={item.id} onClick={() => setSelected(item)}><span className={`review-kind review-kind-${item.kind.split(" ")[0].toLowerCase()}`}>{item.kind.startsWith("Mapping") ? <GitMerge /> : item.kind.startsWith("Entity") ? <Link2 /> : <FileCheck2 />}</span><div><strong>{item.title}</strong><small>{item.id} · {item.workspace}</small><span>{item.related}</span></div><div><StatusBadge status={item.severity} /><Timestamp relative={item.age} exact={item.exactTime} /></div><ChevronRight /></button>)}</Panel>
      <Panel className="review-detail">{selected ? <ReviewDetail item={selected} /> : <div className="empty-state"><FileCheck2 /><h3>Select a review</h3><p>Choose a permitted item to inspect its evidence and decision history.</p></div>}</Panel></div>
  </>;
}

function ReviewDetail({ item }: { item: ReturnType<typeof useApp>["data"]["queue"][number] }) {
  const [decision, setDecision] = useState<"accepted" | "rejected">();
  return <><div className="review-detail-head"><div><span>{item.kind} · {item.id}</span><h2>{item.title}</h2><p>{item.workspace} · {item.site}</p></div><StatusBadge status={item.severity} /></div><div className="review-detail-body">
    {decision && <Alert tone="success" title={`Decision recorded: ${decision}`}>A demo audit event was appended with the exact reviewed resource and expected prior version.</Alert>}
    <Alert tone="warning" title="Human decision required">Confidence and automated suggestions only prioritise this queue. They cannot activate evidence or create a governed finding.</Alert>
    <section><h3>Why this needs review</h3><p>{item.reason}. The proposed change may affect current projections and future baselines; pinned historical versions will remain unchanged.</p></section>
    <section><h3>Source-grounded comparison</h3><div className="comparison"><div><span>Current governed value</span><strong>{item.kind === "Mapping drift" ? "inhibitor_conc_ppm · decimal" : "No active assertion"}</strong><small>Active version · verified locator</small></div><div><span>Proposed candidate</span><strong>{item.related}</strong><small>Confidence 0.87 · deterministic parse v2.4</small></div></div></section>
    <section><h3>Supporting evidence</h3><button className="evidence-excerpt"><MessageSquareText /><span><strong>MarineBio_Scan_Report.pdf · page 7, table 2</strong><q>Recorded inhibitor concentration: 125 ppm for batch BM-25-018.</q><small>Locator hash verified · source revision 3</small></span><ChevronRight /></button></section>
    <section><h3>Decision rationale</h3><textarea aria-label="Decision rationale" placeholder="Record a clear, source-grounded reason…" defaultValue="Reviewed against the cited parse span and current mapping contract." /></section>
  </div><div className="review-detail-actions"><button className="button button-danger" onClick={() => setDecision("rejected")}><X size={15} />Reject</button><button className="button button-primary" onClick={() => setDecision("accepted")}><Check size={15} />{item.action === "Triage" ? "Accept as proposed finding" : "Accept proposal"}</button></div></>;
}
