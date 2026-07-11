"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { ArrowRight, BriefcaseBusiness, Filter, Plus, Search, X } from "lucide-react";
import { PageHeading, Panel, StatusBadge } from "@/components/ui";
import { useApp } from "@/lib/app-context";

export default function WorkspacesPage() {
  const { persona, data, adminContext } = useApp();
  const [query, setQuery] = useState("");
  const [create, setCreate] = useState(false);
  const canManage = Boolean(adminContext) || persona.capabilities.includes("workspace:manage");
  useEffect(() => { if (new URLSearchParams(window.location.search).has("create") && canManage) setCreate(true); }, [canManage]);
  const visible = useMemo(() => data.workspaces.filter((w) => `${w.name} ${w.purpose} ${w.site}`.toLowerCase().includes(query.toLowerCase())), [data.workspaces, query]);
  return <>
    <PageHeading eyebrow="Assessment workspaces" title="Workspaces" description="Bounded assessment work pinned to explicit evidence baselines, published templates and immutable rule results." actions={canManage ? <button className="button button-primary" onClick={() => setCreate(true)}><Plus size={16} />Create workspace</button> : undefined} />
    <div className="workspace-toolbar"><label><Search size={16} /><span className="sr-only">Search workspaces</span><input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search workspaces" /></label><button className="button"><Filter size={15} />Scope and status</button><span>{visible.length} visible workspaces</span></div>
    <div className="workspace-card-grid">{visible.map((workspace) => <Panel className="workspace-card" key={workspace.id}><div className="workspace-card-head"><span className="workspace-big-icon"><BriefcaseBusiness /></span><StatusBadge status={workspace.status} /></div><h2>{workspace.name}</h2><p>{workspace.purpose}</p><dl><div><dt>Site scope</dt><dd>{workspace.site}</dd></div><div><dt>Template</dt><dd>{workspace.template} <b>{workspace.templateVersion}</b></dd></div><div><dt>Evidence baseline</dt><dd>{workspace.baselineVersion}{workspace.refreshAvailable && <span className="refresh-label">Refresh available</span>}</dd></div></dl><div className="progress-label"><span>Assessment progress</span><strong>{workspace.progress}%</strong></div><div className="progress"><span style={{ width: `${workspace.progress}%` }} /></div><div className="finding-counts"><span><strong>{workspace.openFindings}</strong> open findings</span><span><strong>{workspace.proposedFindings}</strong> proposed</span><span><strong>{workspace.pendingApprovals}</strong> approvals</span></div><Link href={`/workspaces/${workspace.id}`} className="workspace-open"><span><strong>{workspace.nextAction}</strong><small>Last activity {workspace.activity}</small></span><ArrowRight /></Link></Panel>)}</div>
    {create && <CreateWorkspace onClose={() => setCreate(false)} />}
  </>;
}

function CreateWorkspace({ onClose }: { onClose: () => void }) {
  const [step, setStep] = useState(1);
  return <div className="modal-backdrop" role="presentation"><div className="modal" role="dialog" aria-modal="true" aria-labelledby="create-workspace"><div className="modal-header"><div><h2 id="create-workspace">Create assessment workspace</h2><p>Step {step} of 3 · Purpose, template and evidence scope</p></div><button className="icon-button" onClick={onClose} aria-label="Close"><X /></button></div><div className="stepper"><span className={step >= 1 ? "done" : ""}>1 Purpose</span><span className={step >= 2 ? "done" : ""}>2 Template</span><span className={step >= 3 ? "done" : ""}>3 Evidence</span></div><div className="modal-body">
      {step === 1 && <div className="field-grid"><label className="field">Workspace name<input defaultValue="2026 Method Readiness Review" /></label><label className="field">Site scope<select><option>Geelong Laboratory</option><option>All authorised sites</option></select></label><label className="field span-2">Purpose<textarea defaultValue="Confirm evidence completeness and controlled method readiness for generated R&D records." /></label></div>}
      {step === 2 && <div className="template-options">{["Equipment readiness and calibration", "Analyst training and method/SOP compliance", "Deviation and approval-timing review", "Project evidence completeness"].map((name, index) => <label key={name}><input type="radio" name="template" defaultChecked={index === 3} /><span><strong>{name}</strong><small>Published system template · immutable version {index % 2 ? "v1.4" : "v2.1"}</small></span></label>)}</div>}
      {step === 3 && <><div className="baseline-selection"><strong>Initial evidence baseline</strong><span>18 sources · 224 active claims · projection generation 12</span><p>Selection is permission-filtered and will be pinned as an immutable baseline when the workspace is created.</p></div><label className="confirm-check"><input type="checkbox" defaultChecked />I confirm this workspace contains generated mock data only.</label></>}
    </div><div className="modal-actions"><button className="button" onClick={() => step === 1 ? onClose() : setStep(step - 1)}>{step === 1 ? "Cancel" : "Back"}</button><button className="button button-primary" onClick={() => step < 3 ? setStep(step + 1) : onClose()}>{step < 3 ? "Continue" : "Create workspace"}</button></div></div></div>;
}
