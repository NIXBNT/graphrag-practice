"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Bell, BookOpen, BriefcaseBusiness, ChevronDown, FileCheck2, Files, FlaskConical, GitFork, Home, LogOut, Menu, Search, Settings, ShieldCheck, SlidersHorizontal, X } from "lucide-react";
import { useApp } from "@/lib/app-context";
import { personas } from "@/lib/demo-data";
import type { Capability } from "@/lib/types";
import { beginCognitoLogout, isCognitoMode } from "@/lib/auth";
import { storeAdminContext } from "@/lib/api";
import { visibleReviewQueue } from "@/lib/review-queue";

const nav: { href: string; label: string; icon: typeof Home; capability?: Capability }[] = [
  { href: "/", label: "Home", icon: Home },
  { href: "/evidence", label: "Evidence", icon: Files, capability: "evidence:view" },
  { href: "/graph", label: "Graph", icon: GitFork, capability: "evidence:view" },
  { href: "/workspaces", label: "Workspaces", icon: BriefcaseBusiness, capability: "evidence:view" },
  { href: "/reviews", label: "Reviews", icon: FileCheck2, capability: "assessment:run" },
  { href: "/investigations", label: "Investigations", icon: Search, capability: "investigation:create" },
  { href: "/reports", label: "Reports", icon: BookOpen, capability: "evidence:view" },
  { href: "/admin", label: "Administration", icon: Settings, capability: "tenant:admin" },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { persona, setPersona, data, mode, notice, adminContext, exitAdminContext } = useApp();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [choosingContext, setChoosingContext] = useState(false);
  const reviewQueue = visibleReviewQueue(data.queue, persona.capabilities, Boolean(adminContext));
  const hasCapability = (capability: Capability) => Boolean(adminContext) || persona.capabilities.includes(capability);
  const visibleNav = nav.filter((item) => item.label === "Reviews"
    ? Boolean(adminContext) || persona.capabilities.some((capability) => ["evidence:upload", "assessment:run", "report:approve"].includes(capability))
    : !item.capability || hasCapability(item.capability));
  const logout = () => {
    storeAdminContext();
    beginCognitoLogout();
  };

  return (
    <div className="application-shell">
      <div className="classification-banner" role="note">
        <FlaskConical aria-hidden="true" size={18} />
        <strong>MOCK DATA / NON-PRODUCTION</strong>
        <span>Fictional laboratory records for demonstration only.</span>
      </div>
      {persona.isGlobalAdmin && adminContext && <div className="admin-banner" role="alert"><ShieldCheck size={18} /><strong>ADMIN — unrestricted mock-data access</strong><span>Active tenant: {adminContext.tenant.name} · Reason: {adminContext.reason}</span><div className="admin-banner-actions"><button onClick={() => setChoosingContext(true)}>Switch</button><button onClick={() => void exitAdminContext()}><LogOut size={13} />Exit</button></div></div>}
      <header className="topbar">
        <button className="icon-button mobile-menu" aria-label="Open navigation" aria-expanded={mobileOpen} onClick={() => setMobileOpen(true)}><Menu /></button>
        <Link href="/" className="brand" aria-label="Governed Evidence home"><span className="brand-mark" aria-hidden="true">G</span><span>Governed<br />Evidence</span></Link>
        <div className="tenant-context"><strong>{adminContext?.tenant.name ?? persona.tenant}</strong><span>{adminContext ? "ADMIN bypass active" : persona.site}</span></div>
        <form className="global-search" action="/evidence" method="get"><Search size={17} aria-hidden="true" /><label className="sr-only" htmlFor="global-search">Search governed evidence</label><input id="global-search" name="q" type="search" placeholder="Search governed evidence…" /><kbd>↵</kbd></form>
        <div className="top-actions">
          <span className={`api-mode api-mode-${mode}`} title={notice ?? "API connection status"}>{mode === "live" ? "Live API" : mode === "loading" ? "Connecting" : "API unavailable"}</span>
          <Link href="/reviews" className="icon-button notification-button" aria-label={`${reviewQueue.length} review tasks`}><Bell /><span>{reviewQueue.length}</span></Link>
          <div className="identity"><span className="avatar">{persona.initials}</span><span className="identity-copy"><strong>{persona.name}</strong><small>{persona.title}</small></span><ChevronDown size={15} /></div>
          {isCognitoMode && <button className="logout-button" type="button" onClick={logout}><LogOut size={17} /><span>Log out</span></button>}
        </div>
      </header>
      {!isCognitoMode && <div className="local-tools" role="region" aria-label="Local development identity controls">
        <span><SlidersHorizontal size={15} /> Development tools <small>(local)</small></span>
        <label>Seeded identity
          <select value={persona.id} onChange={(event) => setPersona(event.target.value as typeof persona.id)}>
            {personas.map((item) => <option key={item.id} value={item.id}>{item.name} — {item.title}</option>)}
          </select>
        </label>
        <span className="tool-note">Capability-aware preview</span>
      </div>}
      <div className="shell-body">
        <aside className={`sidebar ${mobileOpen ? "is-open" : ""}`} aria-label="Primary navigation">
          <div className="mobile-sidebar-head"><strong>Navigation</strong><button className="icon-button" aria-label="Close navigation" onClick={() => setMobileOpen(false)}><X /></button></div>
          <nav>
            {visibleNav.map((item) => {
              const active = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
              return <Link key={item.href} href={item.href} className={active ? "active" : ""} aria-current={active ? "page" : undefined} onClick={() => setMobileOpen(false)}><item.icon size={19} /><span>{item.label}</span>{item.label === "Reviews" && <b>{reviewQueue.length}</b>}</Link>;
            })}
          </nav>
          <div className="sidebar-foot"><FileCheck2 size={17} /><span>Environment<br /><strong>POC · AU</strong></span></div>
        </aside>
        {mobileOpen && <button className="sidebar-scrim" aria-label="Close navigation" onClick={() => setMobileOpen(false)} />}
        <main id="main-content" className="main-content" tabIndex={-1}>
          {notice && <div className="demo-notice" role="status"><strong>API unavailable</strong><span>{notice} No placeholder records were substituted.</span></div>}
          {persona.isGlobalAdmin && (!adminContext || choosingContext)
            ? <AdminContextChooser switching={Boolean(adminContext)} onCancel={adminContext ? () => setChoosingContext(false) : undefined} onEntered={() => setChoosingContext(false)} />
            : children}
        </main>
      </div>
    </div>
  );
}

function AdminContextChooser({ switching, onCancel, onEntered }: { switching: boolean; onCancel?: () => void; onEntered: () => void }) {
  const { adminTenants, loadAdminTenants, enterAdminContext } = useApp();
  const [tenantId, setTenantId] = useState("");
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => { void loadAdminTenants().catch((problem: Error) => setError(problem.message)); }, [loadAdminTenants]);
  useEffect(() => { if (!tenantId && adminTenants[0]) setTenantId(adminTenants[0].id); }, [adminTenants, tenantId]);
  const enter = async () => { setBusy(true); setError(""); try { await enterAdminContext(tenantId, reason.trim()); onEntered(); } catch (problem) { setError(problem instanceof Error ? problem.message : "Context entry failed"); } finally { setBusy(false); } };
  return <section className="admin-context-card" aria-labelledby="admin-context-title"><span className="admin-context-icon"><ShieldCheck /></span><p className="eyebrow">Global platform operator</p><h1 id="admin-context-title">{switching ? "Switch tenant context" : "Enter a tenant context"}</h1><p>Global ADMIN has no implicit access to tenant data. Select one mock-data tenant and record a reason before the bypass can be used. Context entry, every bypass request, switching and exit are audited.</p><div className="admin-context-warning"><strong>Unrestricted mock-data access only</strong><span>This POC simplification is unsuitable for real customer data.</span></div><div className="field-grid"><label className="field">Target tenant<select value={tenantId} onChange={(event) => setTenantId(event.target.value)}><option value="">Select a tenant…</option>{adminTenants.map((tenant) => <option key={tenant.id} value={tenant.id}>{tenant.name} · {tenant.id}</option>)}</select></label><label className="field span-2">Access reason<textarea value={reason} onChange={(event) => setReason(event.target.value)} placeholder="For example: investigate projection incident INC-1042" /></label></div>{error && <p className="form-error" role="alert">{error}</p>}<div className="admin-context-controls">{onCancel && <button className="button" onClick={onCancel}>Cancel</button>}<button className="button button-primary" disabled={!tenantId || reason.trim().length < 8 || busy} onClick={() => void enter()}>{busy ? "Recording context…" : switching ? "Audit and switch" : "Audit and enter"}</button></div></section>;
}
