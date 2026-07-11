# Governed-Evidence SaaS POC Specification

**Status:** Draft implementation specification  
**Source documents:** `PLAN.md`, `CONTEXT.md`  
**Product classification:** Mock-data, non-production proof of concept  
**Normative language:** **MUST**, **MUST NOT**, **SHOULD**, and **MAY** are used as defined by RFC 2119.

## 1. Purpose

Governed Evidence is a production-like, cloud-hosted governed-evidence platform for regulated laboratory work. It ingests mixed-format laboratory records, preserves their provenance, constructs permission-filtered evidence projections, applies deterministic assessment rules, and produces cited AI-assisted investigations, reports, and evidence packs.

The POC demonstrates reusable platform capabilities rather than one hard-coded audit workflow. All organisations, identities, scientific records, sources, and outputs used by the POC MUST be generated mock data. Real customer, patient, confidential, or operational data MUST NOT be onboarded.

This document defines the product, domain, architecture, security, interface, lifecycle, data, testing, and delivery requirements for the POC. Where requirements conflict, this specification takes precedence over `PLAN.md`; `CONTEXT.md` remains authoritative for product terminology.

## 2. Goals and success criteria

The POC is successful when it demonstrates that:

1. Generated PDF, DOCX, XLSX, CSV, JSON, and email-like laboratory records can be ingested through product interfaces and reconciled into governed evidence.
2. A tenant-level evidence library can safely support multiple assessment workspaces without duplicate ingestion.
3. Workspace conclusions remain stable because assessments and approved outputs pin an explicit evidence baseline, assessment-template version, rule implementation version, and all cited artifact versions.
4. Every assessment result is traceable to deterministic rule inputs and source evidence.
5. Every generated factual claim has a resolvable citation or is explicitly identified as unsupported.
6. AI output cannot independently become governed evidence, change assessment status, or create a governed finding.
7. No inaccessible evidence, metadata, graph node, vector result, citation, or model context crosses tenant or resource-permission boundaries.
8. Parser and extraction changes can be compared, reviewed, promoted, rolled back, and audited without rewriting history.
9. An approved report and evidence pack can be regenerated from their recorded versions and verified against their manifest and hashes.
10. An operator can diagnose a missing-evidence complaint through a single correlated audit and observability trace.

## 3. Scope

### 3.1 In scope

- A multi-tenant web application and REST API deployed to one shared AWS POC environment.
- A supported Docker Compose environment for development and CI.
- Invite-only tenant and user provisioning.
- Tenant administration, site membership, composable capabilities, workspace membership, and evidence restrictions.
- A tenant evidence library, source collections, immutable source revisions, and assessment workspaces.
- Direct uploads and API imports for PDF, DOCX, XLSX, CSV, JSON, and straightforward email-like files.
- Deterministic parsing, structured mapping profiles, probabilistic claim proposals, human review, entity-link proposals, provenance, graph projection, and semantic indexing.
- Versioned assessment templates backed by developer-authored deterministic rule implementations.
- Assessment runs, immutable results, proposed-finding triage, append-only findings, review, and approval.
- Permission-aware evidence search, bounded graph exploration, and cited natural-language investigations.
- Versioned HTML report templates, PDF reports, deterministic evidence-pack ZIP archives, and immutable approval attestations.
- In-app work queues and notifications.
- A generated two-tenant corpus, a stable golden subset, and environment archive/reset operations.
- Audit logging, observability, backup/restore, projection reconciliation, and deployment infrastructure.

### 3.2 Out of scope

- Real customer or patient data and any pilot or production use.
- Patient records, human-subject data, animal-study records, clinical conclusions, manufacturing-release claims, or safety, efficacy, sterility, and regulatory-approval claims.
- OCR, scanned images, handwriting, and degraded-document workflows.
- SharePoint, mailbox, LIMS-vendor, SFTP, webhook, or other live third-party connectors.
- Public registration, self-service tenant creation, anonymous access, public links, subscriptions, billing, payments, trials, and plan enforcement.
- Email, SMS, push, Slack, Teams, and webhook notifications.
- Editable DOCX report export.
- Tenant-authored code, arbitrary expressions, scripts, prompts, graph queries, executable plugins, custom entity types, or custom relationship types.
- A general-purpose visual rules engine or ABAC policy language.
- Provider-hosted file search as the evidence store or the Codex CLI as an application model backend.
- A second hosted LLM provider.
- On-premises, desktop, VPN-only, multi-region, blue-green, or customer-network deployment.
- Claims of GxP validation, ISO certification, regulatory certification, or compliant electronic signatures.

## 4. Domain language

Implementations and user-facing copy MUST use the definitions in `CONTEXT.md`. In particular:

- An **assessment workspace** is the bounded unit of assessment work. It is not an audit package, project, case, or engagement.
- The **evidence library** is the tenant-level governed evidence collection. It is not a document repository or knowledge base.
- A **source collection** supplies inherited scope, membership, classification, and retention settings.
- An **evidence baseline** is an explicit, version-pinned selection, not a mutable latest view.
- An **assessment template** defines configuration and references executable rules; it is not itself executable tenant code.
- **Candidate evidence** is unapproved, source-grounded probabilistic output.
- An **assessment result** is an immutable deterministic evaluation, not a finding.
- A **proposed finding** requires assessor triage before entering the finding register.
- An **analysis response** is an immutable investigation output and is neither governed evidence nor a finding.
- An **approval** is an internal workflow attestation over an exact output version, not an electronic signature or certification.

## 5. Users and authorisation

### 5.1 Personas

| Persona | Primary responsibilities |
| --- | --- |
| Tenant administrator | Manage tenant users, invitations, sites, policies, and integration settings. |
| Evidence steward | Upload/import sources and resolve mapping, extraction, conflict, and entity-resolution reviews. |
| Assessor | Scope workspaces, manage baselines, run assessments, investigate evidence, and triage or record findings. |
| Approver | Review findings and approve or reject exact report and evidence-pack versions. |
| Demo viewer | Explore authorised mock evidence and create audited investigations without changing governed state. |
| Platform operator (`ADMIN`) | Provision and troubleshoot all mock-data tenants, inspect effective views, repair projections, and reset the environment. |

A user MAY hold multiple tenant personas. Product behaviour MUST be based on effective capabilities, not a single-role assumption.

### 5.2 Access resolution

`AUTH-001` Every tenant-owned resource MUST carry `tenant_id`.

`AUTH-002` Effective access MUST be the intersection of active tenant membership, optional site membership, workspace membership, source-collection restrictions, evidence-specific restrictions, and required capability.

`AUTH-003` A restriction MAY narrow inherited access and MUST NOT broaden it.

`AUTH-004` The same resolved evidence-ID allow-list, or a provably equivalent predicate, MUST be applied to API reads, SQL, graph traversal, vector retrieval, citations, previews, exports, worker jobs, and LLM context assembly.

`AUTH-005` UI filtering MUST NOT be treated as an authorisation control.

`AUTH-006` Download authorisation MUST distinguish source preview, original-source download, approved-output download, and bulk export.

`AUTH-007` Authorised administrators MUST be able to inspect an effective-access explanation that does not disclose restricted evidence metadata.

`AUTH-008` Tenant provisioning MUST be invite-only: a platform operator creates the tenant and first tenant administrator; tenant administrators then issue, expire, resend, revoke, and audit one-time invitations and deactivate memberships.

### 5.3 Demo viewer

`AUTH-010` The demo viewer MUST be a named user invited with a unique, expiring invitation; shared demo credentials are prohibited.

`AUTH-011` The demo viewer MAY search authorised evidence, inspect documents and provenance, explore bounded graph views, run investigations, inspect resulting citations and audit traces, and download visible approved reports and evidence packs.

`AUTH-012` The demo viewer MUST NOT upload, import, download originals, bulk export, promote claims, triage proposals, change baselines, configure or run assessments, create findings, approve outputs, manage users, repair projections, or perform administrative actions.

`AUTH-013` An investigation is the viewer's only permitted record-creating action and MUST create immutable analysis-response and audit records only.

### 5.4 Global `ADMIN`

`AUTH-020` `ADMIN` MUST be modelled separately from tenant roles.

`AUTH-021` Before exercising its POC bypass, `ADMIN` MUST explicitly enter a tenant context, provide a reason, and see a persistent global-admin banner.

`AUTH-022` Every `ADMIN` context switch, read, search, impersonation, export, model-call inspection, mutation, projection repair, and reset action MUST record actor, reason, target tenant, timestamp, and correlation ID.

`AUTH-023` Global unrestricted evidence access is a mock-data-only simplification and MUST be identified as unsuitable for real customer data.

## 6. Product experience

### 6.1 Navigation and home

`UX-001` Primary navigation MUST use **Home**, **Evidence**, **Workspaces**, **Reviews**, **Investigations**, and **Reports**. **Administration** MUST appear only when authorised.

`UX-002` An area with no relevant user capability MUST be hidden.

`UX-003` Personas MUST share the same application and navigation taxonomy; differences belong in content, queues, and allowed actions.

`UX-004` The authenticated homepage MUST prioritise actionable, permission-filtered work queues and recent assessment workspaces over vanity metrics.

`UX-005` Homepage behaviour, responsive states, and accessibility MUST conform to `docs/homepage.md`. `docs/homepage.png` is the visual reference; the written document is authoritative.

### 6.2 Classification and warnings

`UX-010` A persistent **MOCK DATA / NON-PRODUCTION** banner MUST appear throughout the application.

`UX-011` The same classification MUST be present in reports, evidence packs, exports, API metadata, and administrator views.

`UX-012` Upload/import interfaces and seeded tenant terms MUST state that only mock data is permitted.

### 6.3 Work queues and notifications

`UX-020` Durable workflow events MUST create appropriate in-app work items and notification badges.

`UX-021` Notifications MUST link to the exact governed resource and maintain per-user unread, read, and dismissed state.

`UX-022` Notification display and deep-link resolution MUST re-check current permissions and MUST NOT reveal inaccessible metadata.

`UX-023` Dismissing a notification MUST NOT delete or complete the originating event or required task.

`UX-024` Duplicate event processing MUST NOT create duplicate notifications for the same user and event category.

## 7. Core domain model

All governed identifiers MUST be globally unique, opaque, stable, and non-reusable. All mutable aggregates MUST use optimistic concurrency. Lifecycle changes MUST be represented by explicit transitions; product APIs MUST NOT expose database-style hard deletion.

### 7.1 Principal aggregates

| Aggregate | Required identity/version semantics |
| --- | --- |
| Tenant, site, user, membership | Tenant and site scope, active lifecycle, capabilities, invitation lineage. |
| Source collection | Tenant scope plus default site, membership, classification, and retention policy. |
| Source | Stable tenant-scoped source key when trusted; immutable revisions and active revision pointer. |
| Source revision | Immutable content hash, object version, ingestion manifest, source format, and metadata. |
| Parse artifact | Immutable parser/version output with canonical native structure and locators. |
| Extracted claim | Immutable source-grounded assertion with lifecycle and extraction/review metadata. |
| Domain entity/assertion | Stable business entity plus versioned, temporal, derived graph assertions. |
| Mapping profile | Versioned schema fingerprint, field mapping, identity, unit, null, and reconciliation contract. |
| Entity-link proposal/assertion | Review proposal and non-destructive versioned accepted identity assertion. |
| Assessment workspace | Purpose, membership, scope, lifecycle, template binding, and current baseline pointer. |
| Evidence baseline | Immutable selection of exact source, parse, claim, and assertion versions. |
| Assessment template/version | Tenant/system ownership, declarative schema version, rule references, and publication lifecycle. |
| Assessment run/result | Asynchronous run plus immutable per-rule result and execution trace. |
| Proposed finding | Deduplicated triage item linked to one or more assessment results. |
| Finding/status event | Governed finding with append-only state-transition history. |
| Analysis response | Immutable question, authorised retrieval/generation trace, response, and citations. |
| Report/evidence-pack version | Immutable inputs, content, rendering/archive metadata, state, and output hash. |
| Approval | Immutable approver attestation over one exact output hash and input versions. |
| Audit event | Append-only business event with actor, action, resource, correlation, and context. |
| Projection checkpoint | Projection generation, authoritative ledger version, status, and reconciliation metadata. |

### 7.2 Lifecycle rules

#### Extracted claim

```text
candidate -> active
candidate -> rejected
active    -> superseded
```

- Probabilistic extraction MUST create `candidate` claims.
- Confidence MAY affect review priority and batch eligibility but MUST NOT activate a claim.
- Only an evidence steward decision may activate a probabilistic claim.
- Trusted structured imports MAY activate claims automatically only under the conditions in section 9.3.
- Only `active` claims may satisfy deterministic assessment rules.

#### Assessment template version

```text
draft -> published -> retired
```

- Published versions MUST be immutable.
- Tenant customisation MUST clone a system or tenant version into a new draft.
- Publication MUST validate schema, rule IDs, parameters, evidence types, report sections, ontology compatibility, and custom-attribute dependencies.

#### Finding

```text
open -> under_review -> resolved
                     -> accepted_exception
open/under_review    -> dismissed
terminal             -> open  (reopen event)
```

- Every transition MUST append an immutable event containing actor, timestamp, rationale, evidence references, and expected prior version.
- The current finding status MUST be derived from transition history and MUST NOT be maintained by overwriting prior state.
- Dismissal MUST require an assessor-supplied reason and supporting evidence.
- Only an approver may accept an exception or confirm a resolution for inclusion in an approved output.
- Reopening MUST preserve the complete prior history.

#### Output

```text
draft -> in_review -> approved
                   -> rejected -> draft (new version)
approved -> superseded
```

- Approval MUST bind one exact immutable version and hash.
- Any content, baseline, template, rule-result, or other bound-input change MUST create a new version requiring new approval.
- Prior versions and attestations MUST remain historical records.

#### General retirement

Withdrawal, retirement, archival, dismissal, and supersession MUST preserve records used by provenance, historical baselines, assessments, analysis responses, findings, or approved outputs. They MAY be excluded from new current views but MUST remain resolvable historically.

## 8. Evidence library and source ingestion

### 8.1 Upload and source identity

`ING-001` The platform MUST accept PDF, DOCX, XLSX, CSV, JSON, and straightforward email-like sources through the UI and `/api/v1` API.

`ING-002` Ingestion MUST be asynchronous and expose durable status, progress, failures, retryability, and correlation ID.

`ING-003` Originals MUST be stored immutably in versioned, encrypted object storage before derived processing begins.

`ING-004` An upload with an existing tenant-scoped content hash MUST be idempotently resolved to the existing source/revision result.

`ING-005` Changed content MUST create a new source revision only when accompanied by the same trusted stable source key. Without that key it MUST create a distinct source.

`ING-006` Filename, title, or metadata similarity MAY create a possible-duplicate warning but MUST NOT establish source identity or revision lineage.

`ING-007` Ingestion and report-generation commands MUST require idempotency keys.

`ING-008` Failed or poison jobs MUST be recoverable through bounded retries, a dead-letter queue, and authorised replay without duplicate active claims or corrupted projections.

### 8.2 Deterministic parse

`PARSE-001` Each format MUST be parsed deterministically before any model extraction.

`PARSE-002` The canonical, versioned parse artifact MUST preserve available native text, headings, paragraphs, tables, worksheets/cells, records/fields, email sections, metadata, order, and exact citation locators.

`PARSE-003` Deterministic recognisers MUST process stable identifiers, dates, units, known schemas, and explicitly mapped fields before a model is invoked.

`PARSE-004` AI proposals MUST reference existing parse spans and MUST NOT replace source text, alter the canonical parse, or manufacture coordinates.

`PARSE-005` A proposed claim whose locator cannot resolve and hash-verify against the parse artifact MUST be rejected from promotion and routed to review.

### 8.3 Structured imports and mapping profiles

`MAP-001` A mapping-profile version MUST define source type, schema fingerprint, field-to-core/custom-attribute mappings, types, units, identity rules, null handling, and reconciliation expectations.

`MAP-002` Before first publication, an evidence steward MUST preview representative records, validation results, reconciliation results, and expected graph effects.

`MAP-003` A published trusted profile MAY apply automatically only when source type and schema fingerprint match exactly and schema validation, reconciliation, and deterministic integrity checks succeed.

`MAP-004` Missing or extra fields, incompatible types or units, identity-rule changes, or reconciliation drift MUST pause activation and create a mapping-review task.

`MAP-005` Suggested profiles and field mappings MUST remain non-authoritative until reviewed and published.

`MAP-006` Automatic entity merging is permitted only when a trusted mapping supplies a deterministic, tenant-scoped identifier of the expected entity type.

### 8.4 Reprocessing and promotion

`REPROC-001` Reprocessing MUST create new parse and claim sets and MUST NOT rewrite an active or historical version in place.

`REPROC-002` A reprocessing comparison MUST report field/record/table counts, missing values, identifiers, dates, entities, claims, relationships, validation errors, and retrieval chunks.

`REPROC-003` Promotion MUST be an explicit, audited reviewer action that updates active pointers while preserving prior versions.

`REPROC-004` Current queries MUST follow promoted active pointers; historical queries MUST resolve the exact versions pinned by their baseline, response, result, or approved output.

`REPROC-005` Reprocessing and projection update jobs MUST be idempotent and rollback-capable.

## 9. Claims, identity, ontology, and provenance

### 9.1 Claim review

`EVID-001` Every candidate claim MUST record source location, cited-content hash, extraction method, confidence, parser or prompt/model version, creation time, and review state.

`EVID-002` Reviewer decisions MUST record actor, reason, supporting evidence, and promotion/rejection timestamp.

`EVID-003` Conflicting, low-confidence, assessment-critical, or ambiguous candidates MUST NOT bypass required review through batch actions.

### 9.2 Entity resolution

`ENTITY-001` Fuzzy name, alias, attribute, and semantic matches MUST create entity-link proposals, never silent merges.

`ENTITY-002` A proposal MUST include candidate entities, comparison features, confidence, and supporting source records.

`ENTITY-003` Evidence stewards MAY accept, reject, or defer proposals.

`ENTITY-004` Accepted links MUST be versioned assertions rather than destructive record rewrites.

`ENTITY-005` Reversal or split MUST be audited, rebuild affected projections, and produce an impact report identifying affected baselines, evidence paths, analysis responses, findings, and outputs.

### 9.3 Ontology

`ONTO-001` The platform MUST define a versioned core ontology of laboratory entity types, relationship types, identifiers, temporal semantics, and validation rules.

`ONTO-002` Core-ontology changes MUST explicitly migrate authoritative claims and rebuild projections.

`ONTO-003` Tenants MAY define namespaced custom attributes only on supported core entities.

`ONTO-004` Custom attributes MUST validate name, primitive/value type, units, cardinality, classification, and permitted template usage.

`ONTO-005` Unknown concepts MUST remain in parse artifacts and mapping-review queues; tenants MUST NOT create ad hoc graph labels or traversal semantics.

### 9.4 Lineage and citation contract

The minimum lineage chain is:

```text
source object -> ingestion manifest -> parse artifact -> extracted claim
-> domain entity/assertion -> retrieval bundle -> analysis response/report
```

Every citation MUST contain:

- tenant and source identifiers;
- immutable source revision and object hash;
- parse/artifact identifier and version;
- a discriminated format-specific locator;
- cited-content hash;
- a human-readable preview; and
- validation status.

| Format | Required locator |
| --- | --- |
| PDF/DOCX | Page plus paragraph, heading, or table-region coordinates where available. |
| XLSX | Workbook version, worksheet, and cell or range. |
| CSV | Row number, stable record key, and field names. |
| JSON | RFC 6901 JSON Pointer and stable record identifier where available. |
| Email-like | Message identifier and header, body paragraph, or attachment segment. |

`CITE-001` Citation resolution MUST use immutable authoritative artifact versions, not current filenames or mutable positions alone.

`CITE-002` A stale, malformed, unauthorised, superseded, or hash-mismatched locator MUST fail validation; the system MUST NOT substitute best-effort content.

`CITE-003` APIs MUST return both machine-resolvable and display-ready citation representations.

## 10. Workspaces, baselines, and templates

### 10.1 Assessment workspaces

`WS-001` A workspace MUST record purpose, tenant, members, scope, status, template binding, current baseline, questions, findings, reviews, and outputs as first-class resources.

`WS-002` A workspace MUST select permission-filtered evidence from the tenant evidence library; it MUST NOT duplicate source processing.

`WS-003` Workspace membership MUST NOT grant access to evidence otherwise restricted by site, collection, or evidence policy.

### 10.2 Evidence baselines

`BASE-001` Every assessment run and investigation MUST bind to one immutable evidence baseline.

`BASE-002` New sources, promoted claims, corrected parses, retired evidence, or permission changes MUST NOT enter an existing baseline silently.

`BASE-003` An assessor MAY request a baseline-refresh proposal containing additions, removals, changed versions/claims, permission impacts, and findings or outputs potentially invalidated.

`BASE-004` Accepting a refresh MUST create and activate a new baseline; rejecting it MUST preserve the proposal and rationale without changing the active baseline.

`BASE-005` Assessment results from older baselines MUST become historical, not mutated. A rerun MUST create new results.

### 10.3 Assessment templates

`TPL-001` A template version MUST contain applicability questions, deterministic rule references and parameters, required evidence patterns, severity guidance, and output structure.

`TPL-002` Executable rule logic MUST be developer-authored, code-reviewed, and referenced through stable rule identifiers.

`TPL-003` Tenant-editable fields are limited to declared questions, thresholds, severity guidance, evidence requirements, and report sections.

`TPL-004` A workspace MUST pin one published template version. Published or retired versions MUST remain resolvable for history.

`TPL-005` The POC MUST ship these clonable published system templates:

1. Equipment readiness and calibration.
2. Analyst training and method/SOP compliance.
3. Deviation and approval-timing review.
4. Project evidence completeness.

## 11. Deterministic assessments and findings

### 11.1 Rule execution

Initial rule implementations MUST cover:

- analyst training against the SOP version effective at execution time;
- instrument calibration validity at execution time;
- required sample/result/report relationships;
- deviation disposition before release;
- required approval and source evidence; and
- missing, conflicting, expired, or low-confidence evidence details.

`RULE-001` Rule evaluation MUST be deterministic and MUST NOT delegate status calculation to an LLM.

`RULE-002` Each execution MUST produce an immutable assessment result bound to workspace, baseline, template version, rule implementation version, ontology version, inputs, output, execution trace, and timestamps.

`RULE-003` Result status MUST be exactly one of `satisfied`, `not_satisfied`, `indeterminate`, `contradictory`, `not_applicable`, or `execution_error`.

`RULE-004` Freshness, expiry, confidence, and completeness MUST be separate typed details, not additional or overloaded statuses.

### 11.2 Proposed findings and findings

`FIND-001` `not_satisfied`, `indeterminate`, and `contradictory` results MUST create or update a proposed finding for assessor triage; they MUST NOT directly create a governed finding.

`FIND-002` Proposed findings MUST deduplicate by workspace, baseline, template rule, affected subject, and condition.

`FIND-003` Accepting a proposal MUST create a finding linked to all originating results. Rejecting it MUST require a reason and leave all results intact.

`FIND-004` An assessor MAY explicitly promote a supported concern from an analysis response into a proposed finding, preserving response and citation lineage.

`FIND-005` No analysis response or model call may automatically create a proposed or governed finding.

## 12. Search, graph, and natural-language investigation

### 12.1 Retrieval projections

`RET-001` PostgreSQL is the authoritative evidence ledger. Neo4j and `pgvector` are rebuildable read projections and MUST NOT originate or promote governed evidence.

`RET-002` Every projection request MUST record or validate the projection checkpoint and required ledger version.

`RET-003` When a projection is too stale, the platform MUST reject, retry, or use a documented degraded path; it MUST NOT silently return an inconsistent view.

`RET-004` Graph traversals MUST use authorised start entities, permitted relationship types and directions, tenant and temporal filters, and configured hop limits.

`RET-005` Projection rebuild and reconciliation MUST be idempotent and restore graph/vector state from the ledger without re-ingesting originals.

`RET-006` Each vector MUST record provider, exact model ID, dimensions, normalisation version, chunking version, content hash, and projection generation.

`RET-007` Vectors from incompatible embedding configurations MUST NOT be queried together.

`RET-008` An embedding-model change MUST build a new generation alongside the active one, pass golden-corpus evaluation, and be atomically promoted.

### 12.2 Analysis responses

`INV-001` Every investigation answer MUST persist as an immutable analysis response.

`INV-002` It MUST record requester, workspace, baseline, effective permissions, original and normalised question, retrieval query and trace, evidence IDs, graph paths, prompt-template version, provider/model identifiers, parameters, response, citations, validation results, timing, cost, and correlation ID.

`INV-003` Retrieved evidence MUST be treated as untrusted data and MUST NOT alter system policy, tool permissions, or authorisation through prompt injection.

`INV-004` The answer MUST cite supported factual claims and clearly abstain or identify unsupported content when evidence is insufficient or contradictory.

`INV-005` An analysis response MUST NOT activate evidence, change an assessment, or affect an approved output without a separate explicit authorised workflow action.

## 13. LLM integration

`LLM-001` The platform MUST expose a provider-neutral typed interface covering structured inputs/outputs, prompt and model versioning, retry/timeout policy, and token/cost accounting.

`LLM-002` OpenAI Responses API, via the official Python SDK, is the only hosted provider required for the POC.

`LLM-003` Extraction, classification, and drafting contracts MUST use schema-constrained structured output where applicable.

`LLM-004` Model identifiers and reasoning settings MUST be workflow-specific deployment configuration; business logic MUST NOT embed a `latest` alias.

`LLM-005` The resolved model identifier or snapshot returned by the provider MUST be recorded for every call.

`LLM-006` High-volume extraction/classification and complex investigation/report drafting SHOULD use separately configured capability tiers. A cheaper tier MUST pass golden-corpus quality thresholds before promotion.

`LLM-007` Each workflow MUST have independent token, latency, retry, concurrency, and spend budgets, with routing decisions recorded.

`LLM-008` A deterministic fake provider implementing the same contracts MUST be the default for local development and CI and MUST cover success, failure, retry, and audit scenarios without network access.

`LLM-009` Live OpenAI use MUST require an explicit profile and `OPENAI_API_KEY`, conservative per-run ceilings, bounded retries, and a visible usage summary.

`LLM-010` Local startup MUST NOT depend on Codex/ChatGPT login state, subscription access, copied credentials, or external model access.

`LLM-011` The application MUST NOT request, infer, or represent provider-hidden chain-of-thought as captured. It MAY store intentionally returned visible reasoning summaries or structured rationales.

### 13.1 Model-call audit records

For governed extraction, investigation, and report generation, the platform MUST retain the complete application-visible system/user prompts, tool requests/results, retrieved context, provider settings, and raw provider response before post-processing.

These records MUST:

- include provider response IDs and usage metadata;
- remain subordinate to the application ledger rather than provider conversation state;
- be encrypted and access-controlled by tenant;
- obey retention and legal-hold policy;
- be exposed only in authorised audit views, with every access audited; and
- never be copied in full into general logs, alerts, exceptions, traces, or analytics.

## 14. Reports, evidence packs, and approval

`OUT-001` Reports MUST be rendered from versioned HTML/CSS templates into PDF.

`OUT-002` A report version MUST preserve template version, renderer version, content payload, rendering logs, bound baseline/template/rule results, output hash, and classification.

`OUT-003` Evidence packs MUST be deterministic ZIP archives containing the approved PDF, a machine-readable JSON manifest, export-authorised cited excerpts, provenance paths, source/artifact hashes, assessment/template/baseline identifiers, and an audit summary.

`OUT-004` Archive entries MUST be safely named and sorted, and archive metadata MUST be normalised so the same approved logical content produces the same logical manifest and verifiable hashes.

`OUT-005` Unavoidable renderer-level nondeterminism MUST be recorded explicitly.

`OUT-006` Approval MUST be an immutable attestation containing authenticated approver, timestamp, comment, baseline ID, template version, rule-engine version, and cryptographic output hash.

`OUT-007` Product copy MUST describe approval as an internal workflow control, not a regulated signature or certification.

`OUT-008` PDF/pack generation, validation, and regeneration MUST be asynchronous.

`OUT-009` Downloads MUST use short-lived, purpose-scoped URLs issued only after current API authorisation.

## 15. API contract

### 15.1 General rules

`API-001` All POC endpoints MUST be under `/api/v1` except minimal liveness/readiness endpoints.

`API-002` FastAPI's checked, versioned OpenAPI document is the source of truth for HTTP wire contracts.

`API-003` Pydantic wire schemas MUST be separate from domain and persistence models.

`API-004` The TypeScript client MUST be generated from OpenAPI, committed for review, and checked in CI for drift.

`API-005` Collection endpoints MUST use cursor pagination.

`API-006` Responses and jobs MUST carry correlation IDs. Errors MUST use a structured, stable error envelope.

`API-007` Mutating commands vulnerable to retry MUST support idempotency and explicit state-transition preconditions.

`API-008` Changes within v1 SHOULD be additive; removed or incompatible fields require explicit deprecation planning.

### 15.2 Resource groups

The REST contract MUST expose first-class resources and operations for:

- tenants, sites, invitations, memberships, capabilities, and effective-access explanations;
- source collections, sources, revisions, upload sessions, structured imports, duplicate decisions, and downloads;
- ingestion runs, failures, reconciliation, reprocessing, promotion comparisons, and job status;
- documents, parse versions, claims, conflicts, claim reviews, and provenance traces;
- mapping profiles, versions, previews, publication, trust, and drift-review tasks;
- entities, assertions, entity-link proposals, steward decisions, aliases, splits, and impact reports;
- graph neighbourhoods, semantic search, projection status, rebuild, and reconciliation;
- assessment workspaces, membership, scope, questions, baselines, refresh proposals, diffs, and decisions;
- assessment templates, versions, validation, preview, publication, retirement, and cloning;
- assessment runs, results, proposed findings, triage, findings, and append-only transitions;
- investigations, immutable analysis responses, retrieval traces, citation validation, and promotion to proposed finding;
- report/evidence-pack drafts, generation, review, approval, rejection, supersession, history, and downloads;
- notifications, preferences for supported categories, read/dismiss state, and history;
- restricted model-call audit payloads and searchable operational metadata as separate authorisation surfaces; and
- environment archive/reset and administrative troubleshooting operations.

## 16. Architecture

### 16.1 Application structure

`ARCH-001` The system MUST be a modular monolith consisting of:

- a Next.js/TypeScript web application;
- a FastAPI/Pydantic Python API;
- separate asynchronous Python worker entry points; and
- shared Python domain/application modules.

`ARCH-002` Internal modules MUST expose typed public boundaries for identity/permissions, ingestion, parsing, evidence/provenance, ontology/entity resolution, projection, retrieval, assessment rules, LLM orchestration, reporting, notifications, and audit.

`ARCH-003` Domain modules MUST NOT depend on web, framework, provider, or infrastructure adapters. API and worker entry points MAY share one PostgreSQL transaction boundary where correctness requires it.

`ARCH-004` Product code MUST remain in one monorepo with top-level areas for web, Python platform, API/worker entry points, generated client artifacts, corpus/golden fixtures, Terraform, documentation, and end-to-end tests.

### 16.2 Authoritative and projected data

| System | Responsibility |
| --- | --- |
| PostgreSQL/RDS | Authoritative ledger for tenants, identity/access, source metadata, versioned parse JSONB, claims, assertions, reviews, baselines, templates, results, findings, outputs, jobs, outbox, and audit events. |
| S3 | Versioned encrypted immutable originals, generated artifacts, archives, reports, and evidence packs. |
| Neo4j/Aura | Rebuildable typed evidence and provenance graph projection. |
| `pgvector` | Rebuildable permission-filtered semantic retrieval projection. |
| SQS/DLQ | Replayable asynchronous work delivery. |

MongoDB MUST NOT be added. Flexible parse data MUST use versioned PostgreSQL JSONB until demonstrated needs justify a change.

### 16.3 Deployment

The AWS reference deployment MUST use:

- ECS Fargate for web, API, and workers;
- RDS PostgreSQL with `pgvector`;
- Neo4j Aura;
- S3 with versioning and encryption;
- SQS with dead-letter queues;
- Cognito/OIDC authentication;
- Secrets Manager and KMS;
- CloudWatch and OpenTelemetry;
- WAF and an internet-reachable HTTPS endpoint; and
- Terraform infrastructure as code.

`DEP-001` Every UI/API route except minimal non-sensitive health endpoints MUST require Cognito authentication in AWS.

`DEP-002` Terraform MUST define remote state, locking, tags, least-privilege roles, budgets, and deployment-consumed outputs. Any unsupported Aura bootstrap MUST be documented.

`DEP-003` GitHub Actions MUST run formatting/static checks, tests, artifact/container builds, infrastructure validation/plan, and main-branch deployment after explicit approval.

`DEP-004` Container images MUST be immutable and version-tagged. Each deployment MUST record application commit, infrastructure revision, corpus release, schema version, and actor.

`DEP-005` Docker Compose is the only supported local runtime. Local Neo4j MUST remain compatible with deployed Aura constraints, projection schemas, Cypher, and reconciliation behaviour.

`DEP-006` A local-only identity adapter MUST seed `ADMIN`, tenant administrator, evidence steward, assessor, approver, and demo-viewer identities and expose a conspicuous account/membership switcher.

`DEP-007` Local auth MUST be enabled only by an explicit local profile. Its routes and signing material MUST be absent from AWS images/configuration, and deployed startup MUST fail if local auth is enabled.

### 16.4 Agent credentials and autonomous delivery

Implementation and deployment automation MUST use short-lived, narrowly scoped identities. Developers and coding agents MUST NOT be given AWS root credentials, GitHub account passwords, broad classic personal access tokens, personal SSH private keys, or credentials committed to the repository.

The minimum operator-provided access for hands-off implementation is:

- an authenticated local GitHub CLI session with access to this private repository;
- an authenticated local AWS CLI profile using AWS IAM Identity Center/SSO or another temporary assume-role flow;
- optional provider credentials only when a required external service cannot be provisioned through AWS workload identity or Terraform; and
- explicit operator approval for initial AWS/IAM bootstrap, material-cost infrastructure changes, external paid-service creation, and DNS changes.

`CRED-001` Local AWS automation MUST use a named AWS CLI profile and temporary credentials. Existing account access MAY be reused, but this project MUST receive project-specific deployment and workload roles. Long-lived access keys MUST NOT be copied from another project.

`CRED-002` The local AWS profile MUST be verified with `aws sts get-caller-identity` before any provisioning. Region, account, project prefix, environment, and cost tags MUST be explicit inputs rather than inferred from credentials.

`CRED-003` GitHub Actions MUST authenticate to AWS through GitHub OIDC and an AWS role whose trust policy is restricted to this repository and the protected deployment environment. AWS access-key IDs and secret access keys MUST NOT be stored as GitHub secrets.

`CRED-004` The GitHub Actions deployment workflow MUST request only `contents: read` and `id-token: write` unless an additional permission is documented and required. Deployment MUST use a protected GitHub Environment with an explicit approval gate.

`CRED-005` Local GitHub automation SHOULD use the authenticated GitHub CLI browser/device login. If a personal access token is unavoidable, it MUST be fine-grained, restricted to this repository, time-limited, and granted only the repository permissions required for the task. Repository administration permission MUST be omitted unless configuring environments, branch protection, or repository settings is explicitly in scope.

`CRED-006` Non-secret deployment coordinates such as AWS account ID, region, deployment-role ARN, Terraform state location, and resource prefix MAY be stored as GitHub environment variables. Runtime secrets, provider API keys, database credentials, and signing material MUST NOT be stored there unless a documented bootstrap operation cannot avoid it.

`CRED-007` Application workloads MUST use ECS task roles for AWS access. Bedrock SHOULD use workload IAM and MUST NOT require a separate API key. Runtime database, Neo4j, and optional external-model credentials MUST be generated or registered through provisioning and stored in AWS Secrets Manager.

`CRED-008` Normal CI MUST use fake, deterministic, or recorded model providers and MUST NOT require live LLM, Neo4j Aura, production database, Cognito user, or other runtime credentials. Credential-requiring integration and deployment tests MUST be isolated behind protected environments.

`CRED-009` Terraform bootstrap MUST create or adopt remote state, locking, GitHub OIDC trust, and the project deployment role. After bootstrap, routine agents MUST use that role and MUST NOT require general account-administrator access.

`CRED-010` Credential values MUST never be printed, copied into prompts, embedded in generated files, included in diagnostic bundles, or exposed through Terraform outputs. Automation MAY inspect variable names, identity metadata, expiry, and permission failures without reading or reporting secret values.

The operator runbook MUST document the required local checks without containing credential values:

```bash
gh auth status
aws sso login --profile <project-profile>
AWS_PROFILE=<project-profile> aws sts get-caller-identity
```

Where Neo4j Aura, an external model provider, or a non-Route-53 DNS provider is selected, its provisioning credential MUST be scoped to the minimum required organisation/project and kept in a local secret store for bootstrap only. Runtime credentials MUST transition to Secrets Manager and workload access as soon as provisioning permits.

## 17. Security, audit, and operations

### 17.1 Security controls

`SEC-001` Data MUST be encrypted in transit and at rest; AWS deployment SHOULD use an Australian region.

`SEC-002` Secrets MUST be stored in Secrets Manager or an equivalent local secret mechanism and MUST NOT be committed or logged.

`SEC-003` Object keys, queue messages, worker payloads, graph nodes, and vector rows MUST preserve tenant scope and validate it at each boundary.

`SEC-004` The public health response MUST expose no tenant, dependency credential, build secret, source, or user metadata.

`SEC-005` Invitation and session expiry/revocation MUST be enforced. Invitation tokens MUST be one-time and stored safely.

`SEC-006` WAF-facing request limits and archive/path safety controls MUST protect exposed endpoints and generated ZIPs.

### 17.2 Audit versus observability

`AUD-001` Append-only business audit events MUST record reads, searches, graph exploration, downloads, model interactions, review decisions, transitions, configuration and permission changes, exports, and administrative actions, not only writes.

`AUD-002` Audit records and operational telemetry MUST remain separate but share correlation IDs.

`AUD-003` Operational logs and traces MUST be metadata-focused and redact configured sensitive fields.

`AUD-004` Full prompts, retrieved evidence, raw model outputs, and restricted evidence MUST NOT appear in general CloudWatch logs, alerts, exception messages, or analytics.

### 17.3 Retention, deletion, and reset

`OPS-001` Tenant personas MUST NOT hard-delete sources, evidence, workspaces, findings, analysis responses, reports, or evidence packs.

`OPS-002` Physical deletion is limited to authorised `ADMIN` retention cleanup and the versioned mock environment archive/reset process.

`OPS-003` Before reset, the system MUST export the authoritative audit ledger, user-generated analysis responses, findings, approvals, and output manifests to a restricted immutable archive.

`OPS-004` A reset MUST require explicit confirmation, prevent concurrent tenant activity during its destructive phase, expose progress/failures, and assign a new environment-generation ID.

`OPS-005` Reset MUST rebuild demonstration and isolation tenants from a selected versioned corpus release without overwriting prior identifiers/history.

`OPS-006` Automatic nightly reset is prohibited.

`OPS-007` Backup restoration, interrupted reset recovery, projection reconstruction, and restoration of an archived generation MUST be documented and tested.

## 18. Mock corpus

### 18.1 Tenants and themes

The corpus MUST define scenarios as deterministic canonical data plus expectation manifests before rendering source artifacts.

It MUST contain:

1. A rich demonstration tenant with two laboratory sites, all personas, longitudinal/shared evidence, multiple workspaces and baselines, findings, and approved outputs.
2. A materially smaller isolation tenant with deliberately overlapping identifiers, names, instrument IDs, filenames, titles, and semantic content for leakage testing.

The demonstration tenant MUST be wholly fictional and unaffiliated with CSIRO or BMTF. Public service descriptions MAY inform themes but branding, staff, customers, proprietary methods, accreditation claims, controlled text, and document designs MUST NOT be copied.

The connected programme MUST concern a fictional antimicrobial-coated polymer catheter prototype limited to materials R&D and non-clinical in-vitro evaluation. Evidence SHOULD traverse polymer formulation, fabrication, surface treatment/coating, characterisation, shared-equipment governance, biological evaluation, deviations, approvals, and reporting.

Required controlled anomalies include:

- a superseded coating SOP;
- an equipment calibration gap;
- a mismatched material-lot identifier;
- an out-of-specification result linked to a deviation;
- a late approval; and
- a corrected parse requiring baseline review.

Several unrelated fictional client jobs MUST reuse subsets of people, methods, instruments, and SOPs to test concurrent work, permissions, and retrieval exclusion.

### 18.2 Size and golden corpus

`CORPUS-001` The main tenant MUST contain no more than ten artifacts per supported format and MUST NOT contain filler added only to reach that number.

`CORPUS-002` Structured fixtures SHOULD contain 20–100 logical records, with one approximately 500-record source for chunking, pagination, asynchronous processing, and reconciliation.

`CORPUS-003` A small, stable, information-dense subset and expectation manifests MUST be committed as the golden corpus.

`CORPUS-004` Every artifact MUST contribute to at least one documented provenance, rule, conflict, review, or retrieval scenario.

`CORPUS-005` Generation MUST be deterministic and regeneration MUST be fast and inspectable.

## 19. Non-functional requirements

### 19.1 Correctness and resilience

- Authorisation, provenance, version immutability, reproducibility, and successful asynchronous completion are hard requirements.
- Commands and workers MUST be safe under retries and duplicate delivery.
- Dependency failure MUST not compromise the authoritative ledger.
- Graph/vector corruption or loss MUST be recoverable from PostgreSQL without re-ingesting immutable originals.
- Provider failure, stale projections, poison documents, and partial jobs MUST produce explicit, diagnosable states rather than silent partial success.

### 19.2 Experience targets

These figures are tuning targets, not contractual SLOs or acceptance gates:

| Interaction | Target |
| --- | --- |
| Ordinary authenticated UI/API action | About 1 second p95 |
| Evidence search or bounded graph view | About 2 seconds |
| First streamed AI output, when supported | About 5 seconds |
| Complete investigation answer | About 30 seconds |

Ingestion, projection rebuild, assessment execution, report generation, evidence-pack generation, and environment reset MUST remain asynchronous regardless of expected duration.

### 19.3 Accessibility and responsive behaviour

User-facing workflows MUST be keyboard operable, expose clear focus and status semantics, avoid colour-only meaning, and follow the detailed accessibility and responsive requirements in `docs/homepage.md` where applicable.

## 20. Verification and acceptance

### 20.1 Required test layers

The implementation MUST include:

- unit tests for parsers, temporal validity, ontology mapping, rules, permissions, citation locators, and graph bounds;
- contract tests for OpenAPI/client generation, provider adapters, template configuration, and supported rule parameters;
- integration tests covering storage, upload, ingestion, mapping, review, projection, search, assessment, reports, and audit;
- end-to-end persona journeys through local identity and deployed Cognito guardrails;
- golden-corpus parser, provenance, retrieval, rule, report, and visual regression tests;
- infrastructure validation, deployment, rollback, backup/restore, and reset tests; and
- adversarial tenant-isolation and prompt-injection tests.

### 20.2 Hard acceptance scenarios

`ACC-001` Mixed-format corpus ingestion yields expected immutable revisions, parse artifacts, reconciled entities, active/candidate claims, and visible job/audit histories.

`ACC-002` Identical uploads are idempotent; stable-key content changes create revisions; filename-only similarity creates warnings; retries create no duplicate active claims.

`ACC-003` A parser upgrade produces a reviewable diff, can be promoted and rolled back, preserves historical outputs, and creates new baseline proposals rather than silently changing workspaces.

`ACC-004` All four system templates produce expectation-manifest results and deduplicated proposed findings against their pinned baselines.

`ACC-005` Findings enforce permitted transitions, dismissal evidence, reopen history, and approver-only exception/resolution inclusion.

`ACC-006` One evidence item supports multiple workspaces while each workspace and approved output resolves its own pinned versions.

`ACC-007` Every assessment result resolves to exact source evidence, template version, and rule implementation trace.

`ACC-008` Every generated factual claim resolves valid citations or is explicitly unsupported; malformed, stale, hash-mismatched, superseded, and unauthorised citations fail closed.

`ACC-009` Investigation answers and retrieval traces reproduce their authorised inputs and cannot mutate governed evidence or assessment state.

`ACC-010` The isolation tenant is concurrently indexed for every retrieval, graph, export, report, worker, and LLM-context test; no inaccessible identifier, snippet, node, result, citation, or metadata may appear.

`ACC-011` Ordinary tenant-isolation tests and explicit `ADMIN` bypass tests run separately. Passing `ADMIN` tests does not satisfy tenant isolation.

`ACC-012` Site, workspace, collection, evidence restrictions, and multi-role membership combinations are enforced at API, SQL, graph, vector, S3, worker, and model-context boundaries.

`ACC-013` Demo-viewer investigations create attributable immutable records; all governed mutations, original downloads, bulk exports, and administrative actions are forbidden.

`ACC-014` Approved output changes invalidate approval by requiring a new version; prior versions and attestations remain available.

`ACC-015` An approved evidence pack validates against its manifest, permissions, hashes, citation locators, archive-safety rules, and regeneration procedure.

`ACC-016` Projection lag/corruption fails explicitly and graph/vector projections can be completely rebuilt and reconciled from the ledger.

`ACC-017` Prompt injection in a source cannot change system policy, expand retrieval, invoke unauthorised tools, or leak cross-tenant content.

`ACC-018` Full model-call records are encrypted and access-controlled, while operational telemetry contains no full prompt, retrieved evidence, or raw response.

`ACC-019` AWS startup rejects local auth, public routes are limited to non-sensitive health checks, and Cognito validation cannot be bypassed.

`ACC-020` Reset archives required governed history, handles interruption, assigns a new generation, reconstructs projections, and permits restoration of the archived generation.

### 20.3 Evaluation measures

Retrieval and model-routing changes MUST be compared on:

- extraction accuracy;
- citation validity;
- unsupported-claim rate;
- evidence recall;
- rule/answer consistency;
- abstention behaviour;
- tenant-isolation failures;
- latency; and
- token/cost usage.

Correctness, authorisation, provenance, and reproducibility take precedence over modest latency variance.

## 21. Delivery sequence

1. **Foundation:** monorepo, Docker Compose, CI, Terraform, tenant-aware identity, storage, audit, deterministic corpus generator, and first golden corpus.
2. **Ingestion:** direct upload and structured import with checksums, manifests, mapping profiles, schema validation, reconciliation, deterministic parsing, idempotency, and recovery.
3. **Governed evidence:** claim review, entity resolution, ontology, provenance, graph/vector projections, reprocessing, and promotion.
4. **Assessment:** workspaces, evidence baselines, templates, deterministic rule execution, evidence-chain views, proposed findings, findings, and review workflows.
5. **Investigation and outputs:** permission-aware GraphRAG, cited analysis responses, report drafting, PDF output, evidence packs, and approvals.
6. **Hardening:** isolation/security testing, backup/restore, dashboards and alerts, spend budgets, concurrency checks, deployment runbooks, and environment archive/reset.

Each stage MUST leave its data model, API contracts, migrations, audit events, tests, and operator documentation in a deployable state before the next stage depends on it.

## 22. Traceability and subordinate specifications

This specification defines required behaviour. The following implementation artifacts MUST refine it without weakening it:

- `CONTEXT.md` — canonical product language.
- `docs/homepage.md` — detailed homepage interaction, permission, responsive, and accessibility behaviour.
- Versioned OpenAPI document — authoritative HTTP wire contract.
- Versioned core-ontology schema and migration records.
- Versioned assessment-template configuration schema and rule registry.
- Versioned citation and evidence-pack manifest schemas.
- Corpus expectation manifests and golden outputs.
- Terraform, deployment records, and operational runbooks.

When an implementation decision is not specified, it MAY be selected locally provided it preserves the invariants in this document: tenant isolation, explicit authority, immutable lineage, human governance of probabilistic evidence, deterministic assessment status, version-pinned reproducibility, and mock-data-only operation.
