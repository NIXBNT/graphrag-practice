"use client";

import { useEffect, useMemo, useState } from "react";
import { ExternalLink, FileUp, FolderTree, Search, ShieldCheck, Upload, X } from "lucide-react";
import { PageHeading, Panel, SectionHeader, StatusBadge, Alert } from "@/components/ui";
import { useApp } from "@/lib/app-context";
import { api, openOriginalRevision } from "@/lib/api";
import type { EvidenceSource } from "@/lib/types";

export default function EvidencePage() {
  const { persona, data, mode, adminContext } = useApp();
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("all");
  const [uploadOpen, setUploadOpen] = useState(false);
  const [selected, setSelected] = useState<EvidenceSource>();
  const canUpload = Boolean(adminContext) || persona.capabilities.includes("evidence:upload");
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    setQuery(params.get("q") ?? "");
    setUploadOpen(params.has("upload") && canUpload);
    const sourceId = params.get("source");
    setSelected(sourceId ? data.sources.find((source) => source.id === sourceId) : undefined);
  }, [canUpload, data.sources]);
  const filtered = useMemo(() => data.sources.filter((source) => (status === "all" || source.status === status) && `${source.name} ${source.collection} ${source.site}`.toLowerCase().includes(query.toLowerCase())), [data.sources, query, status]);

  return <>
    <PageHeading eyebrow="Tenant evidence library" title="Evidence" description="Governed source revisions, parse outputs, claims and provenance visible within your effective access." actions={canUpload ? <button className="button" onClick={() => setUploadOpen(true)}><Upload size={16} />Upload mock documents</button> : undefined} />
    <div className="library-stats"><div><FolderTree /><strong>{new Set(data.sources.map((s) => s.collection)).size}</strong><span>Visible collections</span></div><div><FileUp /><strong>{data.sources.length}</strong><span>Authorised sources</span></div><div><ShieldCheck /><strong>{data.sources.reduce((sum, s) => sum + s.claims, 0)}</strong><span>Governed claims</span></div></div>
    <Panel>
      <SectionHeader title="Source library" count={filtered.length} description={`Permission-filtered · ${mode === "live" ? "live API" : "seeded corpus"}`} />
      <div className="toolbar"><label className="search-field"><span className="sr-only">Search sources</span><Search size={16} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search source name, collection or site" /></label><label><span className="sr-only">Status</span><select value={status} onChange={(event) => setStatus(event.target.value)}><option value="all">All statuses</option><option value="active">Active</option><option value="candidate">Candidate</option><option value="in_review">In review</option></select></label></div>
      <div className="table-scroll"><table className="data-table evidence-table"><thead><tr><th>Source</th><th>Collection</th><th className="tablet-hide">Site</th><th>Version</th><th>Status</th><th className="mobile-hide">Claims</th><th className="tablet-hide">Updated</th></tr></thead>
        <tbody>{filtered.map((source) => <tr key={source.id}><td><button className="source-link" onClick={() => setSelected(source)}><span className={`format-icon format-${source.format.toLowerCase()}`}>{source.format}</span><span><strong>{source.name}</strong><small>{source.id} · {source.classification}</small></span></button></td><td>{source.collection}</td><td className="tablet-hide">{source.site}</td><td>v{source.version}</td><td><StatusBadge status={source.status} /></td><td className="mobile-hide">{source.claims}</td><td className="tablet-hide">{source.updated}</td></tr>)}</tbody></table></div>
      <div className="table-footer"><span>Showing {filtered.length} authorised sources</span><span>Counts revalidated at access time</span></div>
    </Panel>
    {canUpload && uploadOpen && <UploadModal onClose={() => setUploadOpen(false)} />}
    {selected && <SourceDrawer source={selected} onClose={() => setSelected(undefined)} />}
  </>;
}

function UploadModal({ onClose }: { onClose: () => void }) {
  const { persona } = useApp();
  const [file, setFile] = useState<File>();
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string>();
  const submit = async () => {
    if (!file) return;
    setBusy(true); setError(undefined);
    try { await api.uploadSource(file, persona); setDone(true); }
    catch (problem) { setError(problem instanceof Error ? problem.message : "Upload could not be started"); }
    finally { setBusy(false); }
  };
  return <div className="modal-backdrop" role="presentation" onMouseDown={(e) => e.target === e.currentTarget && onClose()}><div className="modal" role="dialog" aria-modal="true" aria-labelledby="upload-title"><div className="modal-header"><div><h2 id="upload-title">Upload mock documents</h2><p>Supported formats: PDF, DOCX, XLSX, CSV, JSON and straightforward email files.</p></div><button className="icon-button" onClick={onClose} aria-label="Close"><X /></button></div><div className="modal-body">
    {done ? <Alert tone="success" title="Ingestion started">The immutable source revision was registered and the parser job completed or was queued by the API. Refresh to see its persisted state.</Alert> : <><Alert tone="warning" title="Mock data only">Do not upload customer, patient, confidential or operational records. This proof of concept is exclusively for generated fictional data.</Alert><div className="upload-drop"><div><FileUp size={30} /><p><strong>Select one generated laboratory record</strong><br /><span>The original is registered before derived processing begins.</span></p><input type="file" accept=".pdf,.docx,.xlsx,.csv,.json,.eml,.msg" onChange={(event) => setFile(event.target.files?.[0])} /></div></div>{file && <div className="selected-file"><strong>{file.name}</strong><span>{(file.size / 1024).toFixed(1)} KB · classification will be MOCK DATA</span></div>}{error && <Alert tone="warning" title="Upload failed">{error}</Alert>}</>}
  </div><div className="modal-actions"><button className="button" onClick={onClose}>{done ? "Close" : "Cancel"}</button>{!done && <button className="button button-primary" disabled={!file || busy} onClick={() => void submit()}>{busy ? "Registering…" : "Register and ingest"}</button>}</div></div></div>;
}

function SourceDrawer({ source, onClose }: { source: EvidenceSource; onClose: () => void }) {
  const { persona } = useApp();
  const [openError, setOpenError] = useState<string>();
  const openOriginal = async () => {
    if (!source.activeRevisionId) return;
    setOpenError(undefined);
    try { await openOriginalRevision(source.activeRevisionId, persona); }
    catch (error) { setOpenError(error instanceof Error ? error.message : "The original document could not be opened"); }
  };
  return <div className="drawer-backdrop" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && onClose()}><aside className="source-drawer" role="dialog" aria-modal="true" aria-labelledby="source-title"><div className="modal-header"><div><span className={`format-icon format-${source.format.toLowerCase()}`}>{source.format}</span><h2 id="source-title">{source.name}</h2><p>{source.id} · immutable revision {source.version}</p></div><button className="icon-button" onClick={onClose} aria-label="Close source details"><X /></button></div><div className="drawer-body"><div className="source-summary"><StatusBadge status={source.status} /><span>{source.classification}</span></div><dl className="definition-list"><div><dt>Source collection</dt><dd>{source.collection}</dd></div><div><dt>Site scope</dt><dd>{source.site}</dd></div><div><dt>Content hash</dt><dd><code>{source.hash}</code></dd></div><div><dt>Claims</dt><dd>{source.claims} visible claims</dd></div><div><dt>Registered by</dt><dd>{source.owner} · {source.updated}</dd></div></dl><button className="button" disabled={!source.activeRevisionId} onClick={() => void openOriginal()}><ExternalLink size={15} />Open original document</button><h3>Provenance path</h3><ol className="provenance"><li><strong>Original registered</strong><span>Immutable object and hash recorded</span></li><li><strong>{source.parse_version ?? "Parse pending"}</strong><span>{source.parse_hash ? `Parse hash ${source.parse_hash}` : "Awaiting parser output"}</span></li><li><strong>Claims projected</strong><span>{source.claims} authorised claims in current view</span></li></ol>{openError && <Alert tone="warning" title="Original unavailable">{openError}</Alert>}<Alert tone="info" title="Effective access">This source was returned by the permission-filtered evidence API for the active identity.</Alert></div></aside></div>;
}
