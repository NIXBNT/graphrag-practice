import type { EvidenceSource, HomeSummary, Investigation, Persona, QueueItem, Report, Workspace } from "./types";

export const personas: Persona[] = [
  { id: "steward", name: "Aisha Khan", initials: "AK", title: "Evidence steward · Assessor", tenant: "Southern Biomaterials Labs", site: "All authorised sites", capabilities: ["evidence:view", "evidence:upload", "workspace:manage", "assessment:run", "investigation:create", "report:generate"] },
  { id: "assessor", name: "Marcus Chen", initials: "MC", title: "Assessor", tenant: "Southern Biomaterials Labs", site: "Geelong Laboratory", capabilities: ["evidence:view", "workspace:manage", "assessment:run", "investigation:create", "report:generate"] },
  { id: "approver", name: "Priya Raman", initials: "PR", title: "Approver", tenant: "Southern Biomaterials Labs", site: "All authorised sites", capabilities: ["evidence:view", "investigation:create", "report:approve", "audit:view"] },
  { id: "viewer", name: "Tom Nguyen", initials: "TN", title: "Demo viewer", tenant: "Southern Biomaterials Labs", site: "Curated evidence only", capabilities: ["evidence:view", "investigation:create"] },
  { id: "admin", name: "Jordan Ellis", initials: "JE", title: "Platform operator · ADMIN", tenant: "Southern Biomaterials Labs", site: "All sites · unrestricted mock data", isGlobalAdmin: true, capabilities: ["evidence:view", "evidence:upload", "workspace:manage", "assessment:run", "investigation:create", "report:generate", "report:approve", "audit:view", "tenant:admin"] },
];

export const workspaces: Workspace[] = [
  { id: "ws_biofilm_2025", name: "Biofilm Assessment 2025", purpose: "Evaluate coating efficacy evidence and equipment readiness for the antimicrobial polymer programme.", site: "Geelong Laboratory", template: "Project evidence completeness", templateVersion: "v2.1", baseline: "Biofilm governed evidence", baselineVersion: "v4", refreshAvailable: true, status: "Active", openFindings: 3, proposedFindings: 2, pendingApprovals: 1, activity: "18 minutes ago", nextAction: "Review baseline diff", progress: 68 },
  { id: "ws_corrosion", name: "Corrosion Programme", purpose: "Assess material characterisation records, analyst training and deviation disposition.", site: "All authorised sites", template: "Analyst training and method/SOP compliance", templateVersion: "v1.4", baseline: "Corrosion evidence selection", baselineVersion: "v3", refreshAvailable: false, status: "In review", openFindings: 2, proposedFindings: 1, pendingApprovals: 2, activity: "Yesterday", nextAction: "Triage proposed finding", progress: 84 },
  { id: "ws_equipment", name: "Shared Equipment Readiness", purpose: "Confirm calibration and readiness for shared laboratory instruments.", site: "Melbourne Laboratory", template: "Equipment readiness and calibration", templateVersion: "v1.3", baseline: "Equipment register", baselineVersion: "v6", refreshAvailable: false, status: "Active", openFindings: 1, proposedFindings: 0, pendingApprovals: 0, activity: "3 days ago", nextAction: "Run assessment", progress: 52 },
  { id: "ws_deviation", name: "Q2 Deviation Timing Review", purpose: "Review approval timing and deviation disposition before internal release.", site: "Brisbane Laboratory", template: "Deviation and approval-timing review", templateVersion: "v1.2", baseline: "Q2 deviations", baselineVersion: "v2", refreshAvailable: false, status: "Complete", openFindings: 0, proposedFindings: 0, pendingApprovals: 0, activity: "8 days ago", nextAction: "Open approved report", progress: 100 },
];

export const sources: EvidenceSource[] = [
  { id: "src_marine_scan", name: "MarineBio_Scan_Report.pdf", format: "PDF", collection: "Biofilm programme", site: "Geelong Laboratory", version: 3, status: "candidate", claims: 18, owner: "Aisha Khan", updated: "18 min ago", hash: "sha256:8ac1…e093", classification: "Internal · mock data" },
  { id: "src_icp_results", name: "ICP_Results_Batch_25-18.xlsx", format: "XLSX", collection: "Instrument results", site: "Melbourne Laboratory", version: 1, status: "active", claims: 42, owner: "System import", updated: "2 hours ago", hash: "sha256:f323…2abc", classification: "Internal · mock data" },
  { id: "src_training", name: "Analyst_Training_Register.csv", format: "CSV", collection: "Quality records", site: "All sites", version: 5, status: "active", claims: 96, owner: "Mei Tan", updated: "Yesterday", hash: "sha256:3d0b…7fc2", classification: "Restricted · mock data" },
  { id: "src_deviation", name: "DEV-2025-014_Disposition.docx", format: "DOCX", collection: "Deviations", site: "Brisbane Laboratory", version: 2, status: "in_review", claims: 12, owner: "Marcus Chen", updated: "Yesterday", hash: "sha256:a911…96c0", classification: "Internal · mock data" },
  { id: "src_calibration", name: "Equipment_Calibration_Export.json", format: "JSON", collection: "Equipment governance", site: "All sites", version: 4, status: "active", claims: 64, owner: "System import", updated: "3 days ago", hash: "sha256:45ee…f011", classification: "Internal · mock data" },
  { id: "src_approval", name: "Prototype_Release_Approval.eml", format: "EML", collection: "Programme approvals", site: "Geelong Laboratory", version: 1, status: "active", claims: 8, owner: "Aisha Khan", updated: "5 days ago", hash: "sha256:7201…cb48", classification: "Internal · mock data" },
];

export const queue: QueueItem[] = [
  { id: "EVD-12489", kind: "Candidate evidence", title: "Review candidate evidence", workspace: "Biofilm Assessment 2025", site: "Geelong Laboratory", related: "MarineBio_Scan_Report.pdf", reason: "Quality assessment required", age: "3 days", exactTime: "8 July 2026, 09:20 AEST", severity: "high", action: "Review", href: "/reviews?type=candidate", capability: "evidence:upload" },
  { id: "MAP-5572", kind: "Mapping drift", title: "Review schema drift", workspace: "Corrosion Programme", site: "All sites", related: "Field: inhibitor_conc_ppm", reason: "Detected schema change", age: "2 days", exactTime: "9 July 2026, 11:03 AEST", severity: "high", action: "Review", href: "/reviews?type=mapping", capability: "evidence:upload" },
  { id: "LINK-789", kind: "Entity link", title: "Resolve entity-link proposal", workspace: "Biofilm Assessment 2025", site: "Melbourne Laboratory", related: "Entity: Bacterial strain", reason: "Possible duplicate identity", age: "1 day", exactTime: "10 July 2026, 10:14 AEST", severity: "medium", action: "Review", href: "/reviews?type=entity", capability: "evidence:upload" },
  { id: "FND-334", kind: "Proposed finding", title: "Triage coating degradation", workspace: "Corrosion Programme", site: "Brisbane Laboratory", related: "Rule: approval evidence", reason: "Determine finding disposition", age: "5 days", exactTime: "6 July 2026, 14:42 AEST", severity: "medium", action: "Triage", href: "/reviews?type=finding", capability: "assessment:run" },
  { id: "RPT-042", kind: "Report approval", title: "Review draft report v1.2", workspace: "Biofilm Assessment 2025", site: "All sites", related: "Biofilm quarterly report", reason: "Exact output version awaiting approval", age: "2 days", exactTime: "9 July 2026, 09:15 AEST", severity: "low", action: "Review", href: "/reports?report=RPT-042", capability: "report:approve" },
  { id: "BASE-15", kind: "Baseline refresh", title: "Review baseline refresh", workspace: "Shared Equipment Readiness", site: "Geelong Laboratory", related: "Baseline v3 → v4", reason: "Two source versions changed", age: "6 days", exactTime: "5 July 2026, 16:25 AEST", severity: "low", action: "Review", href: "/workspaces/ws_biofilm_2025", capability: "workspace:manage" },
];

export const investigations: Investigation[] = [
  { id: "INV-2026-0182", question: "Was the Biofilm-17 assay run on calibrated equipment by trained analysts?", workspace: "Biofilm Assessment 2025", baseline: "Biofilm governed evidence v4", status: "complete", answer: "The available evidence supports that instrument PLR-04 was within its calibration period at execution time and that analyst M. Tan held training for SOP-MIC-07 v3. The source set does not establish whether a second analyst reviewed the plate count before the recorded release decision.", citations: [
    { id: "CIT-1", label: "Calibration certificate", source: "Equipment_Calibration_Export.json", locator: "$.equipment[PLR-04].calibration", excerpt: "Calibration valid from 12 Feb 2026 through 12 Aug 2026.", verified: true },
    { id: "CIT-2", label: "Training record", source: "Analyst_Training_Register.csv", locator: "row 42 · columns A–G", excerpt: "M. Tan — SOP-MIC-07 v3 — completed 28 Jan 2026.", verified: true },
  ], unsupported: true, created: "Today, 10:42", duration: "12.8 s", correlationId: "corr-0182-7ae1" },
  { id: "INV-2026-0174", question: "Which evidence supports approval before prototype release?", workspace: "Q2 Deviation Timing Review", baseline: "Q2 deviations v2", status: "complete", answer: "The internal approval message records a decision timestamp preceding the mock prototype release record by two days.", citations: [{ id: "CIT-3", label: "Approval message", source: "Prototype_Release_Approval.eml", locator: "message body · paragraphs 2–3", excerpt: "Approval recorded 14 May 2026 for the internal R&D prototype batch.", verified: true }], unsupported: false, created: "Yesterday, 15:08", duration: "8.4 s", correlationId: "corr-0174-a880" },
  { id: "INV-2026-0169", question: "Summarise open gaps in shared equipment readiness.", workspace: "Shared Equipment Readiness", baseline: "Equipment register v6", status: "validating", answer: "Validation is checking five candidate citations against the pinned parse versions.", citations: [], unsupported: false, created: "8 Jul, 09:31", duration: "—", correlationId: "corr-0169-ff31" },
];

export const reports: Report[] = [
  { id: "RPT-042", title: "Biofilm Assessment Summary", workspace: "Biofilm Assessment 2025", version: "v1.2", baseline: "Biofilm governed evidence v4", template: "Assessment report v2.0", status: "in_review", updated: "2 days ago", owner: "Marcus Chen", hash: "sha256:54e8…1af0", approvals: 0 },
  { id: "RPT-038", title: "Q2 Deviation Timing Review", workspace: "Q2 Deviation Timing Review", version: "v2.0", baseline: "Q2 deviations v2", template: "Assessment report v2.0", status: "approved", updated: "8 days ago", owner: "Priya Raman", hash: "sha256:b902…72dd", approvals: 1 },
  { id: "RPT-031", title: "Shared Equipment Readiness", workspace: "Shared Equipment Readiness", version: "v0.4", baseline: "Equipment register v6", template: "Equipment readiness v1.1", status: "draft", updated: "3 days ago", owner: "Aisha Khan", hash: "Pending generation", approvals: 0 },
  { id: "RPT-025", title: "Corrosion Programme Evidence Pack", workspace: "Corrosion Programme", version: "v1.0", baseline: "Corrosion evidence selection v2", template: "Evidence pack v1.2", status: "superseded", updated: "24 days ago", owner: "Marcus Chen", hash: "sha256:067d…b41a", approvals: 1 },
];

export const demoHome: HomeSummary = {
  as_of: "2026-07-11T02:44:00Z",
  correlation_id: "demo-home-4d71",
  classification: "MOCK DATA / NON-PRODUCTION",
  queue,
  workspaces,
  sources,
  investigations,
};
