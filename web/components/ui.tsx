import Link from "next/link";
import React from "react";
import { ArrowRight, CheckCircle2, CircleAlert, Clock3, Info } from "lucide-react";
import type { Severity, Status } from "@/lib/types";

export function PageHeading({ eyebrow, title, description, actions }: { eyebrow?: string; title: string; description: string; actions?: React.ReactNode }) {
  return <header className="page-heading"> <div>{eyebrow && <p className="eyebrow">{eyebrow}</p>}<h1>{title}</h1><p>{description}</p></div>{actions && <div className="page-actions">{actions}</div>}</header>;
}

export function StatusBadge({ status }: { status: Status | Severity | string }) {
  const normal = status.toLowerCase().replaceAll(" ", "_");
  return <span className={`status status-${normal}`}>{status.replaceAll("_", " ")}</span>;
}

export function SectionHeader({ title, description, count, action }: { title: string; description?: string; count?: number; action?: React.ReactNode }) {
  return <div className="section-header"><div><h2>{title}{count !== undefined && <span className="count-badge">{count}</span>}</h2>{description && <p>{description}</p>}</div>{action}</div>;
}

export function Panel({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <section className={`panel ${className}`}>{children}</section>;
}

export function EmptyState({ title, body, href, action }: { title: string; body: string; href?: string; action?: string }) {
  return <div className="empty-state"><CheckCircle2 /><h3>{title}</h3><p>{body}</p>{href && action && <Link className="text-link" href={href}>{action}<ArrowRight size={15} /></Link>}</div>;
}

export function Alert({ tone = "info", title, children }: { tone?: "info" | "warning" | "success"; title: string; children: React.ReactNode }) {
  const Icon = tone === "warning" ? CircleAlert : tone === "success" ? CheckCircle2 : Info;
  return <div className={`inline-alert alert-${tone}`}><Icon aria-hidden="true" /><div><strong>{title}</strong><p>{children}</p></div></div>;
}

export function Timestamp({ relative, exact }: { relative: string; exact?: string }) {
  return <time title={exact} tabIndex={0}><Clock3 size={13} aria-hidden="true" />{relative}</time>;
}
