"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { Bell, BookOpen, BriefcaseBusiness, ChevronDown, CircleHelp, FileCheck2, Files, FlaskConical, Home, Menu, Search, Settings, ShieldCheck, SlidersHorizontal, X } from "lucide-react";
import { useApp } from "@/lib/app-context";
import { personas } from "@/lib/demo-data";
import type { Capability } from "@/lib/types";
import { isCognitoMode } from "@/lib/auth";

const nav: { href: string; label: string; icon: typeof Home; capability?: Capability }[] = [
  { href: "/", label: "Home", icon: Home },
  { href: "/evidence", label: "Evidence", icon: Files, capability: "evidence:view" },
  { href: "/workspaces", label: "Workspaces", icon: BriefcaseBusiness, capability: "evidence:view" },
  { href: "/reviews", label: "Reviews", icon: FileCheck2, capability: "assessment:run" },
  { href: "/investigations", label: "Investigations", icon: Search, capability: "investigation:create" },
  { href: "/reports", label: "Reports", icon: BookOpen, capability: "evidence:view" },
  { href: "/admin", label: "Administration", icon: Settings, capability: "tenant:admin" },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { persona, setPersona, data, mode, notice } = useApp();
  const [mobileOpen, setMobileOpen] = useState(false);
  const visibleNav = nav.filter((item) => item.label === "Reviews"
    ? persona.capabilities.some((capability) => ["evidence:upload", "assessment:run", "report:approve"].includes(capability))
    : !item.capability || persona.capabilities.includes(item.capability));

  return (
    <div className="application-shell">
      <div className="classification-banner" role="note">
        <FlaskConical aria-hidden="true" size={18} />
        <strong>MOCK DATA / NON-PRODUCTION</strong>
        <span>Fictional laboratory records for demonstration only. Not affiliated with CSIRO or BMTF.</span>
      </div>
      {persona.isGlobalAdmin && <div className="admin-banner" role="alert"><ShieldCheck size={18} /><strong>ADMIN — unrestricted mock-data access</strong><span>Active tenant: Southern Biomaterials Labs · Reason: POC operation and review</span></div>}
      <header className="topbar">
        <button className="icon-button mobile-menu" aria-label="Open navigation" aria-expanded={mobileOpen} onClick={() => setMobileOpen(true)}><Menu /></button>
        <Link href="/" className="brand" aria-label="Governed Evidence home"><span className="brand-mark" aria-hidden="true">G</span><span>Governed<br />Evidence</span></Link>
        <div className="tenant-context"><strong>{persona.tenant}</strong><span>{persona.site}</span></div>
        <label className="global-search"><Search size={17} aria-hidden="true" /><span className="sr-only">Search governed evidence</span><input type="search" placeholder="Search evidence, workspaces, findings…" /><kbd>⌘ K</kbd></label>
        <div className="top-actions">
          <span className={`api-mode api-mode-${mode}`} title={notice ?? "API connection status"}>{mode === "live" ? "Live API" : mode === "loading" ? "Connecting" : "Seeded demo"}</span>
          <button className="icon-button notification-button" aria-label={`${data.queue.length} notifications`}><Bell /><span>{data.queue.length}</span></button>
          <button className="icon-button hide-mobile" aria-label="About this proof of concept"><CircleHelp /></button>
          <div className="identity"><span className="avatar">{persona.initials}</span><span className="identity-copy"><strong>{persona.name}</strong><small>{persona.title}</small></span><ChevronDown size={15} /></div>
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
              return <Link key={item.href} href={item.href} className={active ? "active" : ""} aria-current={active ? "page" : undefined} onClick={() => setMobileOpen(false)}><item.icon size={19} /><span>{item.label}</span>{item.label === "Reviews" && <b>{data.queue.filter((task) => persona.capabilities.includes(task.capability)).length}</b>}</Link>;
            })}
          </nav>
          <div className="sidebar-foot"><FileCheck2 size={17} /><span>Environment<br /><strong>POC · AU</strong></span></div>
        </aside>
        {mobileOpen && <button className="sidebar-scrim" aria-label="Close navigation" onClick={() => setMobileOpen(false)} />}
        <main id="main-content" className="main-content" tabIndex={-1}>
          {notice && <div className="demo-notice" role="status"><strong>Seeded demo fallback</strong><span>{notice}</span></div>}
          {children}
        </main>
      </div>
    </div>
  );
}
