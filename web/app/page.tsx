"use client";

import Link from "next/link";
import { AlertTriangle, ArrowRight, Database, FileCheck2, FileSearch, Flag, GitMerge, Plus, RefreshCw, Search, Upload, Users } from "lucide-react";
import { useApp } from "@/lib/app-context";
import { PageHeading, Panel, SectionHeader, StatusBadge, Timestamp } from "@/components/ui";

export default function HomePage() {
  const { persona, data, mode, refresh, adminContext } = useApp();
  const allowed = (capability: typeof data.queue[number]["capability"]) => Boolean(adminContext) || persona.capabilities.includes(capability);
  const tasks = data.queue.filter((task) => allowed(task.capability));
  const canUpload = allowed("evidence:upload");
  const canManage = allowed("workspace:manage");
  const cardKinds = [
    { match: "candidate", label: "Candidate evidence", icon: FileSearch, tone: "red", href: "/reviews?type=candidate" },
    { match: "mapping", label: "Mappings / schema drift", icon: GitMerge, tone: "amber", href: "/reviews?type=mapping" },
    { match: "entity", label: "Entity-link proposals", icon: Users, tone: "purple", href: "/reviews?type=entity" },
    { match: "proposed finding", label: "Proposed findings", icon: Flag, tone: "orange", href: "/reviews?type=finding" },
    { match: "report approval", label: "Outputs for approval", icon: FileCheck2, tone: "green", href: "/reports?status=in_review" },
  ];
  const cards = cardKinds.map((kind) => {
    const matching = tasks.filter((task) => task.kind.toLowerCase().includes(kind.match));
    return matching.length ? { ...kind, count: matching.length, oldest: matching[0].age } : undefined;
  }).filter(Boolean) as { label: string; count: number; oldest: string; icon: typeof FileSearch; tone: string; href: string }[];
  const projectionStatus = String(data.health?.projection?.status ?? "unavailable");
  const queuedJobs = Object.values(data.health?.jobs ?? {}).reduce((sum, count) => sum + count, 0);

  return <>
    <PageHeading
      title={`Welcome, ${persona.name.split(" ")[0]}`}
      description={adminContext ? `${adminContext.tenant.name} · ADMIN bypass active` : `${persona.tenant} · ${persona.site}`}
      actions={<><button className="button" onClick={() => void refresh()}><RefreshCw size={16} />Refresh</button>{canManage && <Link href="/workspaces?create=true" className="button"><Plus size={16} />Workspace</Link>}{canUpload && <Link href="/evidence?upload=true" className="button button-primary"><Upload size={16} />Upload mock data</Link>}</>}
    />

    {mode === "loading" ? <div className="attention-cards" aria-label="Loading attention summary">{[1,2,3,4].map((item) => <div className="skeleton attention-skeleton" key={item} />)}</div> : cards.length > 0 && <section className="attention-cards" aria-label="Attention summary">
      {cards.map((card) => <Link href={card.href} className={`attention-card attention-${card.tone}`} key={card.label}><span className="attention-icon"><card.icon size={21} /></span><strong>{card.count}</strong><span>{card.label}</span><small>Oldest: {card.oldest}<ArrowRight size={14} /></small></Link>)}
    </section>}

    <Panel className="queue-panel">
      <SectionHeader title="Needs your attention" count={tasks.length} description="Blocking and oldest actionable items first" action={tasks.length > 0 ? <Link className="button button-small" href="/reviews">View all</Link> : undefined} />
      {tasks.length ? <div className="table-scroll"><table className="data-table queue-table">
        <thead><tr><th>Task</th><th>Workspace / site</th><th className="tablet-hide">Related to</th><th className="tablet-hide">Why this needs you</th><th>Age</th><th>Severity</th><th><span className="sr-only">Action</span></th></tr></thead>
        <tbody>{tasks.map((task) => <tr key={task.id}><td><div className="cell-title"><strong>{task.title}</strong><small>{task.kind} · {task.id}</small></div></td><td><div className="cell-title"><strong>{task.workspace}</strong><small>{task.site}</small></div></td><td className="tablet-hide truncate">{task.related}</td><td className="tablet-hide">{task.reason}</td><td><Timestamp relative={task.age} exact={task.exactTime} /></td><td><StatusBadge status={task.severity} /></td><td><Link href={task.href} className="button button-small">{task.action}</Link></td></tr>)}</tbody>
      </table></div> : <div className="home-empty"><FileCheck2 /><div><strong>No governed tasks need your action</strong><span>Investigation updates and curated activity remain available below.</span></div></div>}
    </Panel>

    <div className="home-grid">
      <Panel>
        <SectionHeader title="Recent workspaces" action={<Link href="/workspaces" className="text-link">All workspaces<ArrowRight size={14} /></Link>} />
        <div className="workspace-list">{data.workspaces.slice(0,3).map((workspace) => <Link href={`/workspaces/${workspace.id}`} className="workspace-row" key={workspace.id}><span className="workspace-initial">{workspace.name.charAt(0)}</span><div><strong>{workspace.name}</strong><p>{workspace.template} {workspace.templateVersion} · Baseline {workspace.baselineVersion}</p><small>{workspace.site} · {workspace.activity}</small></div><div className="workspace-row-meta"><StatusBadge status={workspace.status} />{workspace.refreshAvailable && <span className="refresh-label">Refresh available</span>}<ArrowRight size={16} /></div></Link>)}</div>
      </Panel>
      <Panel>
        <SectionHeader title="Recent investigations" action={<Link href="/investigations?new=true" className="button button-small"><Search size={14} />Investigate evidence</Link>} />
        <div className="investigation-list">{data.investigations.slice(0,3).map((item) => <Link href={`/investigations?response=${item.id}`} key={item.id}><div><strong>{item.question}</strong><span>{item.workspace} · {item.baseline}</span></div><div><StatusBadge status={item.status} /><small>{item.citations.length} citations{item.unsupported ? " · unsupported claim noted" : ""}</small></div></Link>)}</div>
      </Panel>
      <Panel>
        <SectionHeader title="Evidence activity" action={<Link href="/evidence" className="text-link">Open library<ArrowRight size={14} /></Link>} />
        <div className="activity-list">{data.sources.slice(0,4).map((source) => <Link href={`/evidence?source=${source.id}`} key={source.id}><span className={`format-icon format-${source.format.toLowerCase()}`}>{source.format}</span><div><strong>{source.name}</strong><small>{source.status === "candidate" ? "Candidate claims created" : `Revision ${source.version} active`} · {source.updated}</small></div><StatusBadge status={source.status} /></Link>)}</div>
      </Panel>
      <Panel>
        <SectionHeader title="System and data health" />
        <div className="health-list"><div><span className="health-dot operational" /><div><strong>Evidence ledger</strong><small>Ledger version {data.health?.evidence_ledger?.ledger_version ?? "unavailable"}</small></div><StatusBadge status={data.health?.evidence_ledger?.status ?? "Unavailable"} /></div><div><span className={`health-dot ${projectionStatus === "consistent" ? "operational" : "degraded"}`} /><div><strong>Graph projection</strong><small>Generation {String(data.health?.projection?.generation ?? "unavailable")} · ledger {String(data.health?.projection?.ledger_version ?? "unavailable")}</small></div><StatusBadge status={projectionStatus} /></div><div><span className={queuedJobs ? "health-dot degraded" : "health-dot operational"} /><div><strong>Assessment workers</strong><small>{queuedJobs} queued, running or failed jobs</small></div><StatusBadge status={queuedJobs ? "Attention" : "Operational"} /></div></div>
        {projectionStatus !== "consistent" && <div className="health-note"><AlertTriangle size={16} /><span>Projection-dependent paths report {projectionStatus}; governed ledger records remain authoritative.</span></div>}
      </Panel>
    </div>

    <section className="quick-actions" aria-labelledby="quick-title"><h2 id="quick-title">Quick actions</h2><div>
      {canManage && <Link href="/workspaces?create=true"><Plus />Create workspace</Link>}
      {canUpload && <Link href="/evidence?upload=true"><Upload />Upload mock documents</Link>}
      <Link href="/investigations?new=true"><Search />Start investigation</Link>
      {allowed("report:generate") && <Link href="/reports"><FileCheck2 />Draft report</Link>}
      {(allowed("tenant:admin") || persona.isGlobalAdmin) && <Link href="/admin"><Database />Administration</Link>}
    </div></section>
  </>;
}
