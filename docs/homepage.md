# Authenticated Homepage

> **Implementation reference:** Use [`homepage.png`](homepage.png) as the visual reference when building this page. This document remains authoritative for behaviour, permissions, accessibility, responsive states, and content that the image does not show.

## Purpose

The homepage is the operational starting point for the governed-evidence platform. It should answer three questions immediately:

1. What needs my attention?
2. What work was I recently involved in?
3. Is anything preventing that work from progressing?

It is not a generic analytics dashboard, an AI chat landing page, or a fixed audit-readiness scorecard. The same page serves all authenticated users by composing cards and actions from their effective capabilities. A user with several personas sees one consolidated queue rather than separate role-specific applications.

The page must reinforce that this is a mock-data POC. A persistent `MOCK DATA / NON-PRODUCTION` banner remains visible at the top, and a global `ADMIN` session receives an additional visually distinct administrator banner showing the active tenant context.

## Page Structure

### Global application header

The header remains consistent across the product and contains:

- Product name and compact logo treatment.
- Current tenant name and, where relevant, current lab/site scope.
- Global search entry point for authorised evidence, entities, workspaces, findings, reports, and analysis responses.
- A visible mock-data environment badge.
- Notification/work-queue count.
- Help/about access explaining the fictional corpus and non-affiliation with CSIRO/BMTF.
- User menu with identity, assigned personas, tenant/site memberships, session controls, and sign out.

For local development only, the header also contains the conspicuous seeded-identity switcher. For `ADMIN`, it contains a tenant-context selector and an always-visible global-access warning. Neither control appears for deployed non-administrator users.

### Primary navigation

Use one stable navigation vocabulary across the product:

- **Home** for the role-aware work queue and recent activity.
- **Evidence** for the tenant evidence library, sources, ingestion, entities, provenance, and graph exploration.
- **Workspaces** for assessment scope, baselines, template bindings, assessment runs, and findings.
- **Reviews** for candidate evidence, mappings, entity links, baseline changes, proposed findings, and approvals the user may act on.
- **Investigations** for natural-language analysis responses and their retrieval/audit traces.
- **Reports** for drafts, approvals, version history, PDFs, and evidence packs.
- **Administration** for tenant identity, sites, permissions, source collections, template configuration, and global POC operations where authorised.

Hide a navigation area when the user has no relevant capability rather than linking to a permanently forbidden page. Do not rename the same area for different personas; role differences belong in its content, queues, and permitted actions. On narrow screens, collapse these destinations into an accessible menu while keeping the current area and mock-data classification visible.

### Page heading and scope

The heading greets the user without consuming excessive space and identifies the scope of the information below:

> Good morning, Aisha  
> Southern Biomaterials Labs · All authorised sites

The user can narrow the homepage to one authorised site or workspace. Filters affect every queue and summary on the page and are encoded in the URL so the view is linkable and refresh-safe. The default is the broadest scope the user may access, not the tenant's unrestricted scope.

### Attention summary

The first content row contains a small set of status cards derived from the user's actionable queues. Cards are shown only when the user has the corresponding capability.

Possible cards include:

- Candidate evidence awaiting review.
- Mapping or schema-drift reviews.
- Entity-link proposals.
- Proposed findings awaiting triage.
- Findings awaiting approver action.
- Reports or evidence packs awaiting approval.
- Evidence-baseline refreshes awaiting review.
- Failed or stalled ingestion/projection jobs.

Each card displays a count, the oldest item's age, and a direct link to the filtered queue. Severity colour supplements but never replaces a text label or icon. Zero-value cards should normally collapse into a compact “No items” state instead of filling the page with zeros.

Counts are not cached across permission changes without revalidation. `ADMIN` counts apply only to the visibly selected tenant context unless the card explicitly says “All tenants.”

### My work queue

The primary homepage component is an ordered queue titled **Needs your attention**. It combines task types without erasing their domain meaning.

Each row includes:

- Task type and concise title.
- Tenant/site and assessment workspace.
- Related source, entity, finding, or output when applicable.
- Why the item needs this user's action.
- Severity or urgency where the underlying workflow defines one.
- Creation time and age.
- Assigned user or eligible persona.
- One clear primary action and an overflow menu for permitted secondary actions.

Default ordering is blocking/critical items first, then oldest actionable item. Users may filter by task type, site, workspace, severity, assignment, and age. They may not change governed state directly from a summary card; the primary action opens the review surface with the necessary evidence, history, and decision controls.

The queue is capability-driven:

- Evidence stewards see candidate-evidence reviews, mapping drift, entity-link proposals, parse promotion comparisons, and ingestion exceptions.
- Assessors see baseline-refresh proposals, completed assessment runs, proposed findings, reopened findings, and investigation follow-ups.
- Approvers see findings requiring disposition, reports/evidence packs submitted for approval, and outputs invalidated by changed inputs.
- Tenant administrators see invitations, membership or access issues, source-collection configuration, and tenant-scoped job failures.
- `ADMIN` sees platform/projection failures and may inspect all tenant queues after entering an explicit tenant context.
- Demo viewers do not receive governed workflow tasks; their queue may show only completion/failure notices for their own analysis responses.

### Recent assessment workspaces

A **Recent workspaces** section follows the queue and provides fast return to ongoing work. Use a dense list or restrained cards rather than large marketing tiles.

Each workspace item shows:

- Workspace name and purpose.
- Lab/site scope.
- Bound assessment-template name and version.
- Evidence-baseline version and whether a refresh is available.
- Workspace status.
- Counts of open findings, proposed findings, and pending approvals visible to the user.
- Last activity time and the user's last visit.
- Relevant next action, such as “Review baseline diff” or “Continue investigation.”

The list defaults to workspaces the user recently visited or has an active responsibility in. A link opens the complete workspace index with sorting and filters. The demo viewer sees curated reference workspaces but no create/edit controls.

### Evidence-library activity

An **Evidence activity** panel provides a concise, permission-filtered view of recent ingestion and governance activity:

- Recently added or revised sources.
- Completed, failed, or partially reconciled ingestion runs.
- Promoted parses and claims.
- Candidate-evidence review volume.
- Source collections with schema drift or stale projections.

The panel must distinguish source revisions from new sources and current promoted evidence from candidates. It links to ingestion details and provenance rather than presenting raw operational logs.

For a demo viewer, this panel is read-only and limited to evidence accessible through their curated workspaces. Original-source download actions remain absent.

### Saved and recent investigations

A compact **Recent investigations** panel lists the user's latest natural-language analysis responses:

- Normalised question.
- Workspace and evidence baseline.
- Completion, failure, or validation status.
- Citation count and unsupported-claim warning where applicable.
- Model-call time and creation timestamp.

The user can open the immutable response and its retrieval trace. A prominent **Investigate evidence** action starts a new question within an explicitly selected workspace and baseline; the homepage must not offer an unscoped tenant-wide chat box.

Demo viewers may use this section and create analysis responses. They cannot promote a concern into a proposed finding.

### System and data health

Operational health should be visible without overwhelming ordinary users.

For tenant personas, show only actionable tenant-level conditions such as:

- Ingestion failures affecting their work.
- Projection lag that makes a search or graph view temporarily unavailable.
- An assessment or report job that failed.
- A baseline or output invalidated by changed inputs.

For `ADMIN`, add a denser **Platform health** panel covering API/workers, queues and dead letters, PostgreSQL, S3, Neo4j/vector projection checkpoints, OpenAI usage/budget state, recent deployments, and active alerts. This panel links into administrator troubleshooting views and never exposes full prompts or tenant evidence through general telemetry.

Health indicators must use plain states such as `Operational`, `Degraded`, `Action required`, and `Unavailable`; avoid an unexplained single health score.

### Quick actions

Quick actions appear near the page heading or in a compact side panel and are capability-filtered:

- Create assessment workspace.
- Upload mock documents.
- Import structured mock data.
- Start an investigation.
- Review candidate evidence.
- Run an assessment.
- Draft a report.
- Invite a user.
- Reset mock environment (`ADMIN` only, behind confirmation).

Do not show disabled actions that reveal inaccessible capabilities. Where a user can view but not perform an action, explain the boundary on the destination page rather than cluttering the homepage.

## Role Compositions

### Tenant administrator

Prioritise invitations and membership issues, source collections, recent workspace activity, tenant ingestion failures, and configuration changes. Do not treat tenant administration as global platform administration.

### Evidence steward

Prioritise candidate evidence, parsing or mapping drift, entity-link proposals, reconciliation exceptions, and parse/version promotion. The evidence activity panel is more prominent than report activity.

### Assessor

Prioritise baseline changes, completed assessment runs, proposed findings, active investigations, and workspaces with unresolved evidence gaps.

### Approver

Prioritise findings awaiting final disposition and outputs submitted for approval. Show exact version/baseline changes that invalidate or supersede prior approvals.

### Demo viewer

Provide curated recent workspaces, evidence preview/search, graph exploration, recent investigations, and approved-output downloads. Hide all governed mutations, source downloads, bulk exports, configuration, and administrative controls.

### Global `ADMIN`

Start with a tenant-context selector and platform-health overview. Once a tenant context is entered, compose that tenant's homepage with an unmistakable `ADMIN — unrestricted mock-data access` banner. Record the stated access reason and every action.

## Interaction and State Behaviour

- Every card and count links to a filtered list that explains which records contributed to it.
- Loading states use skeletons for individual panels so a slow health or queue request does not block the entire homepage.
- Empty states explain what the section represents and link to a permitted next action; they do not fabricate activity for visual fullness.
- Partial failures remain local to their panel and include a correlation ID for troubleshooting.
- Queue mutations made elsewhere update through explicit refresh or modest polling; real-time websockets are not required.
- The page preserves filters in the URL and restores focus after navigation.
- Timestamps display in the user's configured timezone while retaining precise UTC values in details and audit records.
- Relative times such as “2 hours ago” include an exact timestamp on hover/focus.

## Visual Direction

The homepage should look like restrained scientific and quality-management software rather than a consumer chatbot or neon AI product.

- Use a light neutral canvas, high-contrast text, restrained blue/teal accents, and semantic status colours.
- Prefer dense but breathable lists, tables, and compact cards suitable for evidence-heavy work.
- Keep graph imagery out of the homepage unless it communicates an actual actionable condition.
- Avoid decorative KPI charts, gradients, oversized hero text, glass effects, and animated AI motifs.
- Use consistent badges for lifecycle states, but always pair colour with text.
- Keep the main content width generous enough for queue metadata while maintaining readable line lengths.

## Accessibility and Responsive Behaviour

- Meet WCAG 2.2 AA contrast, keyboard navigation, focus visibility, semantic heading, form-label, and screen-reader requirements.
- Provide a “Skip to main content” link and logical tab order.
- Announce asynchronous queue and job updates without stealing focus.
- Do not rely on hover for required information or actions.
- Desktop is the primary working layout. Tablet remains fully usable; small screens may stack panels and reduce table columns but must preserve all actions and audit context.
- Graph exploration may direct small-screen users to a simplified evidence-path list rather than an unusable canvas.

## Data and API Requirements

The homepage should use a small number of purpose-built summary endpoints rather than issue one request per card or fetch unrestricted records for client-side counting. Responses must already be filtered by effective access.

Required view data includes:

- Current identity, capabilities, memberships, and selected tenant/site context.
- Actionable queue counts and paginated queue preview.
- Recent workspaces and per-user responsibility/status summary.
- Recent evidence activity.
- Recent analysis responses.
- Tenant-visible health notices or `ADMIN` platform health.
- Available quick actions.

Each response includes an `as_of` timestamp and correlation ID. Counts should be treated as operational summaries, not authoritative regulatory metrics; destination lists remain the inspectable source.

## Acceptance Scenarios

- A user holding evidence-steward and assessor capabilities sees one combined queue without duplicated tasks.
- An approver opens a submitted report directly from the highest-priority queue item and can inspect its pinned versions before acting.
- A demo viewer can open a curated workspace, preview cited sources, run an investigation, inspect its audit trace, and download an approved evidence pack without seeing mutation controls.
- A user restricted to one site cannot infer another site's workspaces, queue counts, names, evidence activity, search suggestions, or health details.
- `ADMIN` enters a tenant context, sees the unrestricted-access banner, investigates a failed projection, and produces complete audit events.
- Neo4j projection lag degrades only graph-dependent panels; the rest of the homepage loads and explains the limitation.
- A baseline refresh creates an assessor task and invalidates a submitted output visibly without rewriting prior approval history.
- Empty seeded personas receive useful empty states rather than blank cards or misleading zero-score dashboards.
