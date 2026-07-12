"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, ChevronRight, FileText, ShieldCheck, Sparkles } from "lucide-react";
import { Alert, Panel, StatusBadge } from "@/components/ui";
import { useApp } from "@/lib/app-context";
import { openOriginalRevision } from "@/lib/api";
import type { Investigation } from "@/lib/types";

export function InvestigationResponse({ item }: { item: Investigation }) {
  const { persona } = useApp();
  const [citation, setCitation] = useState(item.citations[0]);
  const [openError, setOpenError] = useState<string>();

  useEffect(() => { setCitation(item.citations[0]); }, [item]);

  const openOriginal = async () => {
    if (!citation?.revisionId) return;
    setOpenError(undefined);
    try { await openOriginalRevision(citation.revisionId, persona); }
    catch (error) { setOpenError(error instanceof Error ? error.message : "The original document could not be opened"); }
  };

  return <Panel className="analysis-response"><div className="response-head"><div><span>Immutable analysis response · {item.id}</span><h2>{item.question}</h2><p>{item.workspace} · {item.baseline}</p></div><StatusBadge status={item.status} /></div><div className="response-body"><div className="response-classification"><ShieldCheck />MOCK DATA / NON-PRODUCTION · Analysis response, not governed evidence</div>{item.unsupported && <Alert tone="warning" title="Unsupported content identified">The available baseline does not establish every part of the question. The response explicitly abstains where evidence is insufficient.</Alert>}<div className="answer"><Sparkles /><div><h3>Evidence-grounded response</h3><p>{item.answer}</p></div></div><h3>Citations</h3><div className="citations">{item.citations.map((cite, index) => <button key={cite.id} onClick={() => setCitation(cite)} className={citation?.id === cite.id ? "selected" : ""}><span>{index + 1}</span><div><strong>{cite.label}</strong><small>{cite.source} · {cite.locator}</small></div><CheckCircle2 /></button>)}</div>{citation && <div className="citation-preview"><div><FileText /><strong>{citation.source}</strong><StatusBadge status={citation.verified ? "Locator verified" : "Invalid"} /></div><q>{citation.excerpt}</q><p>{citation.locator} · immutable cited-content hash verified</p><button className="text-link" disabled={!citation.revisionId} onClick={() => void openOriginal()}>Open original document<ChevronRight /></button></div>}{openError && <Alert tone="warning" title="Original unavailable">{openError}</Alert>}</div><div className="trace-footer"><div><strong>Retrieval and generation trace</strong><span>{item.correlationId} · {item.duration} · {item.citations.length} visible citations</span></div><button className="button button-small">Inspect audit trace</button></div></Panel>;
}
