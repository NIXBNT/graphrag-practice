"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { ArrowRight, BriefcaseBusiness, Plus, Search, X } from "lucide-react";
import { PageHeading, Panel, StatusBadge } from "@/components/ui";
import { useApp } from "@/lib/app-context";
import { api } from "@/lib/api";

export default function WorkspacesPage() {
  const { persona, data, adminContext } = useApp();
  const [query, setQuery] = useState("");
  const [create, setCreate] = useState(false);
  const canManage = Boolean(adminContext) || persona.capabilities.includes("workspace:manage");
  useEffect(() => { if (new URLSearchParams(window.location.search).has("create") && canManage) setCreate(true); }, [canManage]);
  const visible = useMemo(() => data.workspaces.filter((w) => `${w.name} ${w.purpose} ${w.site}`.toLowerCase().includes(query.toLowerCase())), [data.workspaces, query]);
  return <>
    <PageHeading eyebrow="Assessment workspaces" title="Workspaces" description="Bounded assessment work pinned to explicit evidence baselines, published templates and immutable rule results." actions={canManage ? <button className="button button-primary" onClick={() => setCreate(true)}><Plus size={16} />Create workspace</button> : undefined} />
    <div className="workspace-toolbar"><label><Search size={16} /><span className="sr-only">Search workspaces</span><input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search workspaces" /></label><span>{visible.length} visible workspaces</span></div>
    <div className="workspace-card-grid">{visible.map((workspace) => <Panel className="workspace-card" key={workspace.id}><div className="workspace-card-head"><span className="workspace-big-icon"><BriefcaseBusiness /></span><StatusBadge status={workspace.status} /></div><h2>{workspace.name}</h2><p>{workspace.purpose}</p><dl><div><dt>Site scope</dt><dd>{workspace.site}</dd></div><div><dt>Template</dt><dd>{workspace.template} <b>{workspace.templateVersion}</b></dd></div><div><dt>Evidence baseline</dt><dd>{workspace.baselineVersion}{workspace.refreshAvailable && <span className="refresh-label">Refresh available</span>}</dd></div></dl><div className="progress-label"><span>Assessment progress</span><strong>{workspace.progress}%</strong></div><div className="progress"><span style={{ width: `${workspace.progress}%` }} /></div><div className="finding-counts"><span><strong>{workspace.openFindings}</strong> open findings</span><span><strong>{workspace.proposedFindings}</strong> proposed</span><span><strong>{workspace.pendingApprovals}</strong> approvals</span></div><Link href={`/workspaces/${workspace.id}`} className="workspace-open"><span><strong>{workspace.nextAction}</strong><small>Last activity {workspace.activity}</small></span><ArrowRight /></Link></Panel>)}</div>
    {create && <CreateWorkspace onClose={() => setCreate(false)} />}
  </>;
}

function CreateWorkspace({ onClose }: { onClose: () => void }) {
  const { persona, refresh } = useApp();
  const [name, setName] = useState("");
  const [purpose, setPurpose] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const create = async () => {
    setBusy(true); setError(undefined);
    try {
      await api.createWorkspace({ name, purpose, member_user_ids: [`${persona.id}-demo`] }, persona);
      await refresh(); onClose();
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : "Workspace could not be created");
    } finally { setBusy(false); }
  };
  return <div className="modal-backdrop" role="presentation"><div className="modal" role="dialog" aria-modal="true" aria-labelledby="create-workspace"><div className="modal-header"><div><h2 id="create-workspace">Create assessment workspace</h2><p>The API will bind the published default template. Add an explicit evidence baseline before running analysis.</p></div><button className="icon-button" onClick={onClose} aria-label="Close"><X /></button></div><div className="modal-body"><div className="field-grid"><label className="field">Workspace name<input value={name} onChange={(event) => setName(event.target.value)} /></label><label className="field span-2">Purpose<textarea value={purpose} onChange={(event) => setPurpose(event.target.value)} /></label></div>{error && <p className="form-error" role="alert">{error}</p>}</div><div className="modal-actions"><button className="button" onClick={onClose}>Cancel</button><button className="button button-primary" disabled={!name.trim() || !purpose.trim() || busy} onClick={() => void create()}>{busy ? "Creating…" : "Create workspace"}</button></div></div></div>;
}
