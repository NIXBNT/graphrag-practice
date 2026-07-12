"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { ChevronRight, ExternalLink, FileCheck2, GitMerge, Link2, MessageSquareText, Search } from "lucide-react";
import { Alert, PageHeading, Panel, SectionHeader, StatusBadge, Timestamp } from "@/components/ui";
import { useApp } from "@/lib/app-context";
import { openOriginalRevision } from "@/lib/api";
import { visibleReviewQueue } from "@/lib/review-queue";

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
  const reviewQueue = useMemo(
    () => visibleReviewQueue(data.queue, persona.capabilities, Boolean(adminContext)),
    [adminContext, data.queue, persona.capabilities],
  );
  const [tab, setTab] = useState("All reviews");
  const [selected, setSelected] = useState<(typeof reviewQueue)[number] | undefined>(() => reviewQueue[0]);
  useEffect(() => {
    const requestedType = new URLSearchParams(window.location.search).get("type");
    const linkedTab = requestedType ? linkedTabs[requestedType] : undefined;
    if (!linkedTab) return;
    setTab(linkedTab);
    setSelected(reviewQueue.find((item) =>
      item.kind.toLowerCase().includes(requestedType!) || (requestedType === "approval" && item.kind.toLowerCase().includes("approval"))
    ));
  }, [reviewQueue]);
  const items = reviewQueue.filter((item) => matchesTab(item.kind, tab));
  const selectTab = (nextTab: string) => {
    setTab(nextTab);
    setSelected(reviewQueue.find((item) => matchesTab(item.kind, nextTab)));
  };
  return <>
    <PageHeading eyebrow="Governed work queues" title="Reviews" description="Inspect exact evidence, history and pinned inputs before making an authorised decision. Summary cards never change governed state." />
    <div className="review-tabs" role="tablist" aria-label="Review types">{tabs.map((item) => <button role="tab" aria-selected={tab === item} onClick={() => selectTab(item)} key={item}>{item}<span>{reviewQueue.filter((q) => matchesTab(q.kind, item)).length}</span></button>)}</div>
    <div className="review-layout"><Panel className="review-queue"><SectionHeader title={tab} count={items.length} /><div className="review-search"><Search /><input placeholder="Search this queue" aria-label="Search review queue" /></div>{items.map((item) => <button className={selected?.id === item.id ? "selected" : ""} key={item.id} onClick={() => setSelected(item)}><span className={`review-kind review-kind-${item.kind.split(" ")[0].toLowerCase()}`}>{item.kind.startsWith("Mapping") ? <GitMerge /> : item.kind.startsWith("Entity") ? <Link2 /> : <FileCheck2 />}</span><div><strong>{item.title}</strong><small>{item.id} · {item.workspace}</small><span>{item.related}</span></div><div><StatusBadge status={item.severity} /><Timestamp relative={item.age} exact={item.exactTime} /></div><ChevronRight /></button>)}</Panel>
      <Panel className="review-detail">{selected ? <ReviewDetail item={selected} /> : <div className="empty-state"><FileCheck2 /><h3>Select a review</h3><p>Choose a permitted item to inspect its evidence and decision history.</p></div>}</Panel></div>
  </>;
}

function ReviewDetail({ item }: { item: ReturnType<typeof useApp>["data"]["queue"][number] }) {
  const { persona } = useApp();
  const [openError, setOpenError] = useState<string>();
  const evidence = Array.isArray(item.evidence) ? item.evidence as { source?: string; revision_id?: string; excerpt?: string; locator?: Record<string, unknown>; verified?: boolean }[] : [];
  const openOriginal = async (revisionId: string) => {
    setOpenError(undefined);
    try { await openOriginalRevision(revisionId, persona); }
    catch (error) { setOpenError(error instanceof Error ? error.message : "The original document could not be opened"); }
  };
  return <><div className="review-detail-head"><div><span>{item.kind} · {item.id}</span><h2>{item.title}</h2><p>{item.workspace} · {item.site}</p></div><StatusBadge status={item.severity} /></div><div className="review-detail-body">
    <Alert tone="warning" title="Human decision required">Confidence and automated suggestions only prioritise this queue. They cannot activate evidence or create a governed finding.</Alert>
    <section><h3>Why this needs review</h3><p>{item.reason}</p></section>
    <section><h3>Source-grounded evidence</h3>{evidence.map((entry, index) => <div className="evidence-excerpt" key={`${entry.source}-${index}`}><MessageSquareText /><span><strong>{entry.source}</strong><q>{entry.excerpt}</q><small>{JSON.stringify(entry.locator)} · {entry.verified ? "locator verified" : "validation unavailable"}</small></span>{entry.revision_id && <button className="text-link" aria-label={`Open original ${entry.source ?? "document"}`} onClick={() => void openOriginal(entry.revision_id!)}><ExternalLink /></button>}</div>)}{!evidence.length && <p>The selected task contains no claim excerpts. Open its governed resource to inspect the complete bound payload.</p>}{openError && <Alert tone="warning" title="Original unavailable">{openError}</Alert>}</section>
    <section><h3>Decision rationale</h3><textarea aria-label="Decision rationale" placeholder="Record a clear, source-grounded reason…" /></section>
  </div><div className="review-detail-actions"><Link className="button button-primary" href={item.href}>Open governed resource<ChevronRight size={15} /></Link></div></>;
}
