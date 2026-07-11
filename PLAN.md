# Production-Like Governed-Evidence SaaS POC

## Summary

Build a cloud-hosted governed-evidence platform for regulated laboratory work. The POC will ingest laboratory records, construct a governed evidence graph, apply deterministic assessment rules, and generate cited AI explanations and reproducible reports and evidence packs.

The plan will target a production-like, AWS-deployed SaaS POC: multi-tenant, secure, observable, and explicit about the boundary between demonstrated capabilities and future enterprise work. It will provide reusable platform capabilities for different users and workflows rather than centring the product on one pre-packaged audit-readiness journey. Every source, identity, organisation, and output in the POC is generated mock data; onboarding real customer data is prohibited.

## Product and User Experience

- Organise work around an **assessment workspace**: a bounded collection of evidence, participants, rules or controls, questions, findings, reviews, and generated outputs. A workspace can represent an accreditation audit, method review, deviation investigation, or ongoing compliance programme without hard-coding one workflow.
- Ingest and govern evidence in a tenant-level **evidence library** so the same source and derived evidence can be reused across multiple assessment workspaces without duplicate processing.
- Group ingested sources into **source collections** that carry default lab/site scope, membership, classification, and retention settings inherited by their evidence unless explicitly restricted further.
- Make each workspace reference a permission-filtered selection from the evidence library. Pin the exact source, parse, claim, graph assertion, and rule versions used by approved outputs so later evidence changes do not alter historical conclusions.
- Give each workspace an explicit **evidence baseline**. New sources, corrected parses, and promoted claims in the evidence library never enter an existing baseline silently.
- Let an assessor request a baseline refresh, inspect additions, removals, changed claims, permission impacts, and invalidated findings, then explicitly accept or reject the proposed baseline.
- Instantiate workspace assessment logic from an immutable, versioned **assessment template** containing applicability questions, deterministic rules, required evidence patterns, severity guidance, and output structure.
- Pin the template version used by every assessment result. Tenants customise a template by cloning it into a new draft and publishing a new immutable version; published templates are never edited in place.
- Provide a constrained template editor for tenant-configurable questions, thresholds, severity guidance, evidence requirements, and report sections. Persist configuration in a versioned declarative schema with validation and preview before publication.
- Keep executable rule logic in developer-supplied, code-reviewed rule implementations referenced by stable rule identifiers. Do not execute tenant-authored code or build a general-purpose visual rules engine in the POC.
- Support multiple user journeys over the same governed evidence layer: platform and tenant administration, data onboarding, extraction review, evidence exploration, assessment execution, investigation, finding resolution, and report or evidence-pack approval.
- Support four initial personas through composable permissions; one user may hold several roles:
  - **Tenant administrator** manages users, sites, tenant policies, and integration settings.
  - **Evidence steward** uploads data and resolves extraction, conflict, and entity-resolution issues.
  - **Assessor** scopes workspaces, runs assessments, investigates evidence, and records findings.
  - **Approver** reviews findings and approves reports or evidence packs.
- Add one global `ADMIN` role for the POC platform operator. `ADMIN` can enter every tenant, impersonate or inspect each persona's effective view, read all evidence and restricted model-call records, inspect projections and jobs, and perform troubleshooting actions.
- Give `ADMIN` an explicit environment-reset operation that archives the current generated tenants and rebuilds fresh demonstration and isolation tenants from a selected, versioned corpus release.
- Support laboratory uploads and API imports for PDF, DOCX, XLSX, CSV, JSON, and straightforward email-like records covering samples, results, SOPs, training, instruments, calibration, deviations, approvals, and reports.
- Generate and ship the complete initial mocked laboratory evidence collection; no external example files are assumed. It will include internally consistent records plus deliberate missing, expired, contradictory, superseded, and low-confidence evidence.
- Display a persistent **MOCK DATA / NON-PRODUCTION** environment banner and include the same classification in generated reports, evidence packs, exports, API metadata, and administrator views.
- Define each fictional scenario first as deterministic canonical data plus an expectation manifest, then render that data into realistic PDF, DOCX, XLSX, CSV, JSON, and straightforward email-like artifacts. Do not include scanned images, handwriting, degraded OCR, or other difficult-to-generate document classes in the POC.
- Cap the main demonstration tenant at ten source artifacts per supported format: PDF, DOCX, XLSX, CSV, JSON, and email-like files. Use fewer where the scenario does not justify ten; do not generate filler solely to reach the cap.
- Keep structured CSV, XLSX, and JSON fixtures typically between 20 and 100 logical records, with one approximately 500-record source to exercise pagination, chunking, asynchronous ingestion, and reconciliation.
- Keep the isolation tenant materially smaller while retaining deliberately overlapping identifiers and semantic content needed for leakage tests.
- Commit a small stable subset of generated artifacts and their expectation manifests as the initial golden corpus for parser regression, provenance, graph, rule, and visual checks. Optimise for fast, inspectable regeneration and information-dense scenarios rather than load-test volume.
- Model two fictional tenants in the mocked corpus:
  - A rich demonstration tenant modelled thematically on a biomedical materials translational facility, with two laboratory sites, longitudinal records, all four personas, shared evidence, multiple assessment workspaces, baseline refreshes, findings, and approved outputs.
  - A smaller isolation tenant with deliberately overlapping sample IDs, personnel names, instrument IDs, filenames, document titles, and semantic content to act as a cross-tenant leakage canary.
- Keep the demonstration tenant wholly fictional and unaffiliated with CSIRO or BMTF. Use public BMTF service descriptions only as thematic research; do not copy branding, staff, customers, proprietary methods, accreditation claims, document layouts, or controlled text.
- Cover a representative subset of four linked capability themes rather than recreating the full facility:
  - Polymer development: formulation or synthesis batches, processing/fabrication, and selected FTIR, DSC, GPC, rheology, or mechanical-characterisation records.
  - Surface engineering: spray/dip/spin or plasma-based coating work, process parameters, and selected surface-characterisation results.
  - Biological evaluation: non-clinical in-vitro screening and biocompatibility-style assay records using fictional materials and cell/sample identifiers, with no patient data.
  - Shared equipment governance: equipment registry, qualification/calibration/maintenance, booking or use logs, analyst authorisation, and method/SOP applicability.
- Generate connected evidence across projects, material lots, device prototypes, methods, people, instruments, sites, deviations, approvals, and reports so graph paths cross capability themes without requiring comprehensive scientific simulation.
- Anchor the demonstration corpus in one connected biomedical-device development programme that moves through polymer development, prototype fabrication, surface treatment, material characterisation, biological evaluation, and reviewed reporting.
- Make that programme the development of a wholly fictional antimicrobial-coated polymer catheter prototype, limited to materials R&D and non-clinical in-vitro evaluation.
- Trace its evidence through material requirements, polymer formulation and synthesis lots, extrusion/fabrication batches, plasma or spray surface preparation, coating batches, FTIR/DSC/mechanical characterisation, equipment use and calibration, analyst training, in-vitro cytotoxicity and antimicrobial screening, deviations, approvals, and project reports.
- Introduce controlled anomalies such as a superseded coating SOP, an equipment calibration gap, a mismatched material-lot identifier, an out-of-specification result with a linked deviation, a late approval, and a corrected parse so the corpus exercises review, baseline refresh, findings, and reproducibility.
- Add several smaller independent fictional client jobs that use subsets of the same people, methods, instruments, and SOPs. These jobs exercise concurrent work, shared evidence, different permissions, and unrelated workspaces so retrieval and rules cannot depend on one scripted programme.
- Use the connected programme across multiple assessment workspaces—for example equipment readiness, method/SOP compliance, deviation investigation, project evidence completeness, and report review—so each workspace reuses the tenant evidence library with its own baseline and template.
- Provide reusable product surfaces:
  - Tenant and user administration.
  - Assessment workspace creation, membership, status, and scope management.
  - Source upload and ingestion-run monitoring.
  - Extraction, conflict, and entity-resolution review queues.
  - Evidence search, graph exploration, and provenance inspection.
  - Configurable assessments with complete, incomplete, contradictory, and review-required evidence chains.
  - Natural-language investigation with claim-level citations and graph paths.
  - Finding management and reviewer-controlled report or evidence-pack generation.
- Make the authenticated homepage a role-aware work queue plus recent assessment workspaces. Prioritise actionable review items over vanity metrics and show only data/actions permitted by the user's effective tenant, site, workspace, and evidence access.
- Provide in-app notifications and work-queue badges generated from durable workflow events. Notifications link to the exact governed resource, record per-user unread/read/dismissed state, and respect current permissions when displayed or opened.
- Do not implement email, SMS, push, Slack, Teams, or webhook notification delivery in the POC.
- Use stable primary navigation areas: **Home**, **Evidence**, **Workspaces**, **Reviews**, **Investigations**, and **Reports**. Show **Administration** only to tenant administrators and global `ADMIN`; hide any area for which a user has no relevant capability.
- Keep persona differences inside page content, queues, and allowed actions rather than creating separate applications or navigation taxonomies for each role.
- Follow the detailed homepage product and interaction specification in `docs/homepage.md`, using `docs/homepage.png` as the visual design reference during implementation. The written specification remains authoritative for behaviour, permissions, accessibility, and responsive states.
- Treat assessments as decision support, not regulatory certification. Deterministic rules calculate statuses; AI extracts candidate facts, retrieves evidence, explains gaps, and drafts cited content.
- Give findings an append-only lifecycle: `open → under_review → resolved | accepted_exception`, with `dismissed` allowed only when an assessor records a reason and supporting evidence.
- Reopening a terminal finding appends a new status event and preserves prior decisions. Only an approver may accept an exception or confirm a resolution for inclusion in an approved output.
- Make every deterministic rule execution produce an immutable **assessment result** bound to the evidence baseline, template version, rule implementation version, inputs, outputs, and execution trace.
- Convert failed, indeterminate, and contradictory assessment results into **proposed findings** for assessor triage rather than immediately adding them to the governed finding register. Accepting a proposal creates a finding linked to its originating results; rejection records a reason and leaves the results intact.
- Deduplicate proposed findings by workspace, baseline, template rule, affected subject, and condition so retries or reruns do not flood review queues.
- Route uncertain extractions, conflicts, entity-resolution ambiguity, and consequential outputs through a human-review queue.
- Treat probabilistically extracted document claims as **candidate evidence** until an evidence steward approves them. Confidence influences queue priority and batch-review eligibility but never independently promotes AI output into governed evidence.
- Allow structured CSV, XLSX, and JSON imports to activate automatically only when their trusted source mapping, schema validation, reconciliation, and deterministic integrity checks all succeed.
- Represent structured source mappings as versioned **mapping profiles** that define source schema fingerprints, field-to-core/custom-attribute mappings, types, units, identity rules, null handling, and reconciliation expectations.
- Let the system suggest a mapping profile or candidate field matches, but require an evidence steward to preview representative records, validation results, and expected graph effects before first publication.
- Automatically apply a published trusted profile only when the incoming schema fingerprint and declared source type match. Pause ingestion on missing/extra fields, incompatible types or units, identity-rule changes, or reconciliation drift and create a mapping-review task.
- Merge records into an existing domain entity automatically only when a trusted source mapping supplies a deterministic, tenant-scoped identifier of the expected entity type.
- Turn fuzzy name, alias, attribute, or semantic matches into **entity-link proposals** with candidate entities, comparison features, confidence, and supporting records. Evidence stewards accept, reject, or defer proposals; no probabilistic match may silently merge graph identity.
- Implement accepted links as versioned assertions rather than destructive record rewrites. Support audited split/reversal, rebuild affected projections, and identify workspaces or outputs whose evidence paths used the changed link.

## Architecture and Implementation

- Build a modular monolith rather than premature microservices:
  - Next.js/TypeScript web application.
  - FastAPI/Pydantic Python API.
  - Separate asynchronous Python workers connected through SQS.
  - Typed internal boundaries for ingestion, parsing, provenance, graph construction, retrieval, rules, LLM orchestration, reporting, permissions, and auditing.
- Keep all product code in one monorepo with top-level areas for the web application, Python platform package, API and worker entry points, generated/shared API client artifacts, corpus generator and golden fixtures, Terraform, documentation, and end-to-end tests.
- Share the same Python domain/application modules between API and worker processes; deploy them as separate container entry points without treating them as independent services or repositories.
- Enforce module dependency direction and public interfaces inside the modular monolith so later extraction remains possible, while allowing one transactional PostgreSQL boundary where correctness benefits from it.
- Use AWS as the reference deployment:
  - ECS Fargate for API, web, and workers.
  - RDS PostgreSQL for tenants, users, permissions, jobs, source metadata, versioned artifacts, rules, reviews, reports, and append-only audit events.
  - `pgvector` for permission-filtered semantic retrieval.
  - Neo4j Aura for deployed typed evidence and provenance projections, with a Docker-hosted Neo4j instance for local development and CI where graph integration is required.
  - S3 with versioning and encryption for immutable originals, generated artifacts, and evidence packs.
  - SQS plus dead-letter queues for replayable ingestion.
  - Cognito/OIDC for authentication, with an interface suitable for later enterprise SAML/Entra integration.
  - Secrets Manager, KMS, CloudWatch, OpenTelemetry, WAF, and infrastructure as code.
- Define AWS infrastructure in Terraform, including remote state, locking, tagged resources, least-privilege roles, budgets, and outputs consumed by deployment workflows. Manage Aura configuration through Terraform where supported and document any small manual bootstrap step explicitly.
- Use GitHub Actions for formatting/static checks, unit and integration tests, artifact and container builds, infrastructure validation/plan, and deployment to one shared POC environment after an explicit approval gate on the main branch.
- Build immutable version-tagged container images and record the application commit, infrastructure revision, corpus release, schema version, and deployment actor for every deployment.
- Keep Docker Compose as the supported local runtime and do not attempt to emulate AWS networking, WAF, Cognito, or every managed-service behaviour locally.
- Provide a local-only identity adapter seeded with `ADMIN`, tenant-administrator, evidence-steward, assessor, approver, and demo-viewer accounts. Expose a conspicuous development toolbar for switching among them and their site/workspace memberships.
- Select the identity adapter only through an explicit local environment profile. Exclude its routes and signing keys from AWS images/configuration, fail deployed startup if local auth is enabled, and require validated Cognito JWTs for every deployed authenticated request.
- Expose the deployed POC through an internet-reachable HTTPS application endpoint behind WAF. Require Cognito authentication for every UI and API route except a minimal non-sensitive liveness/readiness endpoint.
- Support one trusted external **demo viewer** as a named user within the generated demonstration tenant. The viewer can experience the application but receives no tenant-administration, evidence-steward, assessor, approver, configuration, upload, promotion, triage, state-transition, projection, or troubleshooting capabilities.
- Allow the demo viewer to search authorised evidence, inspect documents and provenance, explore bounded graph views, run natural-language investigations, and inspect their resulting citations and audit traces.
- Allow the demo viewer to download approved reports and evidence packs that are visible within their workspace permissions. Permit in-application preview of cited source documents, but deny original-source download and bulk export.
- Treat viewer investigations as the sole permitted record-creating action: they create immutable analysis-response and audit records but cannot promote concerns, change baselines, run or configure assessments, create findings, or affect approved outputs.
- Keep local Docker development and the AWS deployment as the only supported runtime paths; do not add VPN-only, customer-network, desktop, or on-premises variants.
- Treat immutable objects in S3 as source records and PostgreSQL as the authoritative ledger for source metadata, artifact versions, accepted claims, permissions, reviews, workspace baselines, and assessment results.
- Treat Neo4j and `pgvector` as rebuildable read projections derived from versioned PostgreSQL events or outbox records. Neither projection may originate or independently promote governed evidence.
- Put embeddings behind a separate typed provider interface. Use a small, pinned local embedding model for local development and CI without API credentials; allow the deployed embedding provider and model to be selected through configuration.
- Record embedding provider, exact model identifier, dimensions, normalisation and chunking versions, content hash, and projection version for every vector. Never query across vectors produced by incompatible embedding configurations.
- Treat an embedding-model change as a new projection generation: build it alongside the active generation, evaluate retrieval against the golden corpus, atomically promote it, and retain or remove the old generation according to projection-retention policy.
- Keep Cypher queries, constraints, projection schemas, and reconciliation behaviour compatible between local Neo4j and Aura; provision Aura credentials and network access through Secrets Manager and least-privilege deployment configuration.
- Record projection checkpoints and the authoritative ledger version required by each request. Reject, retry, or use an explicitly supported degraded path when a projection is too stale; never silently return an inconsistent evidence view.
- Provide idempotent projection rebuild and reconciliation jobs that can restore Neo4j and vector state from the authoritative ledger without re-ingesting immutable source files.
- Do not add MongoDB in the POC. Store flexible parse payloads as versioned JSONB artifacts in PostgreSQL until demonstrated scale or query patterns justify another datastore.
- Make every tenant-owned object carry `tenant_id`; enforce tenant and resource permissions in API, SQL, graph, vector retrieval, object-storage paths, background jobs, and model-context assembly.
- Implement authorisation as composable capabilities and workspace membership rather than assuming one role per user.
- Resolve access as the intersection of tenant membership, optional lab/site membership, workspace membership, and source-collection or evidence restrictions. Explicit restrictions may narrow inherited access but never broaden it.
- Provision tenants through an invite-only pilot workflow. A platform operator creates a tenant and its first tenant administrator; tenant administrators then invite users and assign site, workspace, and capability access.
- Provision the demo viewer through a unique, expiring invitation; do not create shared demo credentials or a general external-evaluator onboarding programme.
- Keep `ADMIN` separate from tenant roles in the data model even though it bypasses tenant, site, workspace, and source-collection restrictions in the POC. Require explicit entry into a tenant context and display a persistent global-admin banner.
- Audit every `ADMIN` read, search, impersonation, export, model-call inspection, state change, projection repair, and tenant-context switch with actor, reason, target tenant, and correlation ID.
- Before reset, export the authoritative audit ledger, user-generated analysis responses, findings, approvals, and output manifests to a restricted immutable archive. Assign the rebuilt data a new environment-generation identifier rather than overwriting prior identifiers or history.
- Do not perform automatic nightly resets. Require explicit confirmation, display reset progress and failures, and prevent concurrent tenant activity while the destructive phase runs.
- Disable public registration, self-service tenant creation, subscription checkout, usage billing, plan enforcement, and automated tenant deletion in the POC.
- Apply the same resolved evidence-ID allow-list or equivalent predicate before search, graph traversal, citation display, export assembly, and LLM context construction; UI filtering is not an authorisation control.
- Preserve immutable source files and version all derived artifacts. Reprocessing creates a new parse and claim set, compares it with the active version, records reviewer promotion, and never silently rewrites evidence used by an existing report.
- Parse each supported format deterministically first, preserving native text, headings, paragraphs, tables, worksheets/cells, records/fields, message sections, metadata, order, and exact citation locators in a canonical versioned parse artifact.
- Treat an upload with an existing tenant-scoped content hash as an idempotent duplicate and return the existing source/revision result. Create a new revision only when changed content is accompanied by the same trusted stable source key; otherwise create a distinct source.
- Use filename, title, and metadata similarity only to warn about a possible duplicate or revision and route it for review. Never infer source identity or version lineage from filename similarity alone.
- Apply typed deterministic recognisers for stable identifiers, dates, units, known schemas, and explicitly mapped structured fields before invoking a model.
- Use AI only to propose document classifications, higher-level claims, semantic relationships, and mappings that deterministic processing cannot establish. AI output references existing parse spans and may not replace the canonical parse, manufacture coordinates, or alter source text.
- Reject AI-proposed claims whose cited spans cannot be resolved and hash-verified against the parse artifact; route unsupported or ambiguous proposals to evidence-steward review.
- Record candidate creation, reviewer decision, reason, supporting source location, extraction method, confidence, prompt/model or parser version, and promotion or rejection timestamp.
- On parser or transformation upgrades, select affected revisions by recorded version, enqueue idempotent reprocessing, and compare field counts, missing values, records/tables, identifiers, dates, entities, claims, relationships, validation errors, and retrieval chunks before promotion.
- Expose separate current and historical query semantics: current views follow promoted parse/claim pointers, while historical views resolve the exact versions pinned by a baseline, analysis response, assessment result, or approved output.
- Separate evidence lifecycle from workspace lifecycle: retiring evidence from active use must not remove it from historical workspace snapshots or approved outputs.
- Do not expose hard deletion of sources, evidence, findings, workspaces, analysis responses, reports, or evidence packs to tenant personas. Provide explicit withdraw, retire, archive, dismiss, or supersede transitions with actor, reason, timestamp, and impact information as appropriate.
- Preserve withdrawn or retired records wherever they remain part of provenance, a historical baseline, an assessment result, an analysis response, a finding, or an approved output. Exclude them from new current views according to lifecycle rules rather than erasing them.
- Limit physical deletion to global `ADMIN` retention cleanup and the versioned environment archive/reset process for this mock-data POC.
- Mark assessment results derived from an older baseline as historical rather than mutating them in place; rerunning against an accepted baseline creates a new result version.
- Model lineage as:
  `source object → ingestion manifest → parse artifact → extracted claim → domain entity/relationship → retrieval bundle → generated answer/report`.
- Give every citation a typed, format-specific locator plus source-object hash, artifact/parse version, cited-content hash, and human-readable preview:
  - PDF/DOCX: page and paragraph, heading, or table-region coordinates where available.
  - XLSX: workbook version, worksheet, and cell/range.
  - CSV: row number plus stable record key and field names.
  - JSON: RFC 6901 JSON Pointer plus stable record identifier where present.
  - Email-like artifact: message identifier and header, body paragraph, or attachment segment.
- Resolve citations through authoritative artifact versions rather than current filenames or mutable row positions alone. A stale or unverifiable locator must fail validation instead of producing a best-effort citation.
- Give graph claims validity and derivation metadata so parser upgrades can supersede assertions without duplicating stable business entities.
- Use bounded, semantically constrained graph traversals: known start entities, permitted relationship types and directions, temporal filters, tenant filters, and configured hop limits.
- Use non-binding experience targets to guide implementation and demo tuning: ordinary authenticated UI/API actions around one second at p95, evidence search and bounded graph views around two seconds, first streamed AI output around five seconds when supported, and complete investigation answers around thirty seconds.
- Keep ingestion, projection rebuilds, assessment runs, report generation, evidence-pack creation, and environment resets asynchronous with visible status and progress rather than holding request connections open.
- Define a provider-neutral LLM interface with prompt/model versioning, structured outputs, retry and timeout policy, token/cost accounting, and a default hosted model configured through deployment settings.
- Implement OpenAI as the first hosted provider through the Responses API, using the official Python SDK and schema-constrained structured outputs for extraction, classification, and drafting contracts.
- Keep model identifiers and reasoning settings deployment-configurable and workflow-specific rather than embedding a `latest` alias in business logic. Record the resolved model identifier or snapshot returned for every call.
- Route model workloads by evaluated capability: use a smaller configured model for high-volume extraction and classification, and a flagship configured model for complex investigation and report drafting. Permit a workflow to move to a cheaper tier only after its golden-corpus evaluation meets defined quality thresholds.
- Apply independent per-workflow token, latency, retry, concurrency, and spend budgets. Record routing decisions so cost or quality regressions can be traced to the configuration in effect.
- Implement a deterministic fake provider that consumes the same typed request contracts and returns fixture-controlled outputs for unit, integration, failure, retry, and audit tests without network access.
- Do not implement a second hosted provider in the POC. Prove provider neutrality through contract tests and the fake adapter rather than unused production integrations.
- Make the deterministic fake provider the default for local development and CI. Local startup must succeed without Codex, ChatGPT, OpenAI login state, copied Codex credentials, or external model access.
- Enable live OpenAI execution only when an explicit environment/profile selection and `OPENAI_API_KEY` are present. Apply conservative per-run token and spend ceilings, disabled automatic retries beyond the configured budget, and a visible usage summary.
- Never invoke the Codex CLI as an application model backend or read/reuse Codex's locally stored authentication material. Codex/ChatGPT subscription access is separate from the application's OpenAI API integration.
- Keep deterministic validation outside the LLM. Initial rule templates will check:
  - Analyst training against the SOP version effective at execution time.
  - Instrument calibration validity at execution time.
  - Required sample/result/report relationships.
  - Deviation disposition before release.
  - Required approval and source evidence.
  - Missing, conflicting, expired, or low-confidence evidence.
- Ship four published system assessment templates, each clonable into a tenant draft:
  - **Equipment readiness and calibration** checks qualification, calibration/maintenance validity at use time, equipment status, use logs, and authorised operators.
  - **Analyst training and method/SOP compliance** checks competency/training against the effective method and SOP version at execution time.
  - **Deviation and approval-timing review** checks exception linkage, disposition, closure, required approvals, and whether release or reporting occurred prematurely.
  - **Project evidence completeness** checks the catheter programme's configured evidence pattern across requirements, material lots, fabrication, coating, characterisation, biological evaluation, deviations, approvals, and reports.
- Give each rule result one explicit status: `satisfied`, `not_satisfied`, `indeterminate`, `contradictory`, `not_applicable`, or `execution_error`. Keep evidence freshness/expiry, confidence, and completeness as separate typed details rather than overloading the status.
- Make generated answers and reports reproducible by storing the question, authorised retrieval bundle, graph paths, rule-set version, prompt version, model identifier, output, citations, reviewer actions, and timestamps.
- Render approved reports from versioned HTML/CSS templates into PDF, preserving the template version, renderer version, content payload, output hash, and rendering logs.
- Generate evidence packs as deterministic ZIP archives containing the approved PDF, a machine-readable JSON manifest, cited source excerpts permitted for export, provenance paths, source and artifact hashes, assessment/template/baseline identifiers, and an audit summary.
- Sort entries and normalise archive metadata so regenerating the same approved output produces the same logical manifest and verifiable hashes; record any unavoidable renderer-level nondeterminism explicitly.
- Persist every natural-language investigation answer as an immutable **analysis response** with the requesting user, workspace, evidence baseline, effective permissions, normalised question, retrieval query and trace, evidence IDs and graph paths, prompt-template version, model/provider identifier, parameters, citations, response, validation results, timing, cost, and correlation ID.
- For every governed extraction, investigation, and report-generation model call, retain the complete application-visible system and user prompts, tool requests and results, retrieved context, provider request settings, and raw provider response before post-processing.
- Store OpenAI response identifiers and usage metadata alongside the full application-visible audit record, but keep the application ledger authoritative rather than depending on provider-side conversation state or retention.
- Encrypt full model-call records with tenant-scoped access controls and apply the tenant's retention and legal-hold policy. Expose them only through authorised audit views and record every access.
- Keep operational logs and traces metadata-focused and redact configured sensitive fields; never copy full prompts or retrieved evidence into general CloudWatch logs, alerts, exception messages, or analytics.
- Keep append-only business audit events separate from engineering observability. Both share correlation identifiers, but audit records prove who did what while logs, metrics, and traces diagnose why a component behaved as it did.
- Do not request, infer, or store provider-hidden chain-of-thought. Store only reasoning summaries or structured rationales intentionally returned through the application's visible response contract.
- Keep analysis responses non-authoritative: they cannot activate evidence, alter assessment status, or create findings automatically. An assessor may explicitly promote a supported concern into a proposed finding, preserving a link to the original response and cited evidence.
- Audit reads, searches, graph exploration, downloads, model interactions, review decisions, state transitions, configuration changes, permission changes, exports, and administrative actions in addition to write operations.
- Implement approval as an immutable internal attestation over one exact output version. Record the authenticated approver, timestamp, comment, evidence-baseline identifier, assessment-template version, rule-engine version, and cryptographic output hash.
- Any content, baseline, template, or assessment-result change creates a new output version that requires a new approval; retain prior versions and attestations as historical records rather than editing or deleting them.
- Label approval clearly as an internal workflow control. Do not represent it as a 21 CFR Part 11, EU Annex 11, or other regulated electronic signature.

## Interfaces and Data Contracts

- Specify versioned REST endpoints for:
  - Sources, upload sessions, and structured imports.
  - Ingestion runs, failures, reconciliation, and reprocessing.
  - Documents, parse versions, extracted claims, conflicts, and reviews.
  - Evidence entities, bounded graph neighbourhoods, and provenance traces.
  - Assessment scopes, runs, results, proposed findings, and summaries.
  - Investigations, analysis responses, citations, and retrieval traces.
  - Draft, review, approval, and export of reports.
- Treat FastAPI's checked, versioned OpenAPI document as the source of truth for external HTTP request and response contracts.
- Generate the frontend's typed TypeScript client from OpenAPI in CI, commit generated artifacts for review, and fail validation when regeneration differs from the committed client.
- Keep Pydantic wire schemas separate from internal domain models and persistence records so API compatibility does not force the domain or database shape.
- Use `/api/v1` for the POC. Prefer additive changes and explicit deprecation; supporting multiple live major API versions is out of scope.
- Define stable identifiers and schemas for tenants, labs/sites, sources, documents, artifact versions, evidence claims, domain entities, graph assertions, rule evaluations, answers, reports, and audit events.
- Define lifecycle transitions and tombstone metadata for every governed aggregate; reject direct database-style delete operations through product APIs.
- Define source identity mappings, entity-link proposals, steward decisions, entity aliases, and link/split impact reports as first-class resources.
- Define stable source keys, immutable source revisions, duplicate decisions, possible-duplicate warnings, active revision/parse pointers, and promotion diffs as first-class resources.
- Define mapping profiles, immutable profile versions, schema fingerprints, preview results, publication decisions, trust status, and drift-review tasks as first-class resources.
- Define a discriminated citation schema for each supported source format and return both machine-resolvable and display-ready citation forms.
- Expose immutable analysis-response history, retrieval-trace inspection, citation validation, and promote-to-proposed-finding operations.
- Issue short-lived, purpose-scoped download URLs only after API authorisation; distinguish source preview, original download, approved-output download, and bulk export as separate capabilities.
- Separate the restricted model-call audit payload from searchable operational metadata so support personnel do not gain evidence access through observability tooling.
- Define assessment runs, immutable assessment results, proposed findings, triage decisions, and governed findings as separate resources with explicit lineage.
- Expose draft, submit-for-approval, approve, reject, supersede, and version-history operations for reports and evidence packs, with state-transition preconditions and idempotency.
- Expose asynchronous PDF and evidence-pack generation, validation, approval, and short-lived download operations; do not offer editable DOCX output in the POC.
- Give extracted claims an explicit candidate/active/rejected/superseded lifecycle. Only active evidence may satisfy deterministic assessment rules; candidate evidence may appear in clearly labelled investigation and review views.
- Define the tenant evidence library, assessment workspaces, workspace memberships, version-pinned evidence selections, questions, findings, reviews, and outputs as first-class resources rather than encoding them inside one audit endpoint.
- Model finding status as immutable transition events with actor, timestamp, rationale, evidence references, and optimistic concurrency; derive current status rather than overwriting history.
- Define assessment templates, template versions, tenant ownership, draft/published/retired lifecycle, and workspace template bindings as first-class resources.
- Version the template configuration schema and reject publication when referenced rule identifiers, parameters, evidence types, or output sections are invalid.
- Require templates and rules to declare compatible core-ontology versions and custom-attribute dependencies before publication.
- Provide baseline proposal, diff, acceptance, rejection, and assessment-rerun operations with complete audit events.
- Expose persona-appropriate queues and actions from the same APIs; do not create separate service stacks for administrators, evidence stewards, assessors, and approvers.
- Define notification preferences only for supported in-app event categories and expose paginated notification history; dismissal does not delete the originating workflow event or required task.
- Expose effective-access explanations to authorised administrators so permission failures can be diagnosed without revealing restricted evidence metadata.
- Provide invitation issue, expiry, resend, acceptance, revocation, and membership-deactivation flows with audit events and one-time tokens.
- Require idempotency keys for ingestion and report-generation commands, cursor pagination for collections, correlation IDs, structured errors, and asynchronous job-status resources.
- Include sample request/response payloads for the critical happy path and reprocessing path without turning `PLAN.md` into a complete OpenAPI specification.
- Document the initial lab ontology and its extension mechanism so customer-specific fields can be mapped without changing the core model.
- Version a fixed core ontology of laboratory entities, relationships, identifiers, temporal semantics, and validation rules. Migrate authoritative claims and rebuild projections explicitly when a core ontology version changes.
- Permit tenant-namespaced custom attributes on supported core entities and versioned source-field mappings into those attributes. Validate names, primitive/value types, units, cardinality, classification, and allowed template usage.
- Do not permit tenants to create entity types, relationship types, executable constraints, or graph traversal semantics in the POC. Preserve unknown source concepts in parse artifacts and mapping-review queues rather than creating ad hoc graph labels.

## Delivery Sequence

1. Establish the repository, local Docker environment, CI, infrastructure definitions, tenant-aware identity, storage, audit logging, the deterministic corpus generator, and the first committed golden corpus.
2. Implement direct uploads and CSV/XLSX/JSON imports with checksums, manifests, schema validation, idempotency, reconciliation, versioned parsing, and failure recovery.
3. Add claim review, entity resolution, provenance, graph construction, semantic indexing, and safe reprocessing/promotion.
4. Implement assessment workspaces, scoped evidence collections, deterministic rule execution, evidence-chain visualisation, findings, and reviewer workflows.
5. Add permission-aware GraphRAG, cited investigations, report drafting, reproducible evidence packs, and PDF export.
6. Harden the deployed POC with security tests, backup/restore verification, operational dashboards, alerts, cost budgets, light concurrency testing, deployment runbooks, and the versioned archive-and-reset workflow.

## Test and Acceptance Plan

- Unit-test parsers, temporal validity, ontology mapping, rule evaluation, permission predicates, and graph-query bounds.
- Test deterministic parse fidelity and locator preservation independently from AI extraction, including model proposals with missing, fabricated, stale, or hash-mismatched spans.
- Test ontology migration, incompatible template publication, custom-attribute validation, unmapped source fields, and projection rebuilds across ontology versions.
- Test deterministic identity rules, cross-tenant identifier collisions, ambiguous matches, proposal deduplication, accepted-link reversal, projection rebuilds, and downstream impact reporting.
- Test mapping suggestions, steward preview/publication, trusted repeat imports, schema drift, unit/type incompatibility, reconciliation failure, and profile-version rollback.
- Test permitted and forbidden finding transitions, dismissal evidence requirements, reopen history, and approver-only exception acceptance and resolution confirmation.
- Test assessment-result immutability, proposed-finding deduplication, triage decisions, reruns against new baselines, and lineage from findings back to all originating results.
- Contract-test every configurable template field against its backing rule implementation and render a complete preview before publication.
- Validate all four system templates against expected assessment results and proposed findings in the golden corpus, including reuse of the same evidence across different workspace baselines.
- Add contract and integration tests across upload, ingestion, version promotion, indexing, retrieval, reporting, and audit logging.
- Validate OpenAPI generation, breaking-change detection, TypeScript client regeneration, and representative frontend calls against the running FastAPI contract.
- Use golden documents and expected evidence paths to test extraction changes and prevent silent parser regressions.
- Validate generated files structurally and render PDF, DOCX, and XLSX fixtures for visual QA before accepting them into the golden corpus.
- Verify exact record counts, stable keys, cross-file references, and expected anomalies for the 20–100-record fixtures and the approximately 500-record ingestion fixture.
- Verify that model confidence alone cannot activate evidence and that assessment-critical, conflicting, and low-confidence candidates cannot bypass review through batch actions.
- Use the mocked evidence collection to exercise several workspace types and user journeys against the same underlying evidence instead of validating only one packaged audit flow.
- Include acceptance questions that require both cross-capability traversal within the connected programme and strict exclusion of scientifically similar but unrelated jobs.
- Require every source artifact to contribute to at least one documented provenance, rule, conflict, review, or retrieval scenario.
- Run every retrieval, graph, export, report, and model-context acceptance scenario with the isolation tenant indexed concurrently; fail the suite if any inaccessible tenant identifier, snippet, node, embedding result, citation, or metadata appears.
- Verify that retries and duplicate submissions do not create duplicate active claims or corrupt graph state.
- Test withdrawal, retirement, archival, supersession, historical resolution, current-view exclusion, forbidden tenant hard deletion, and `ADMIN` retention/reset deletion boundaries.
- Test identical-content deduplication, changed content with and without a stable source key, filename-only warnings, revision promotion, current versus historical queries, and preservation of previously approved outputs.
- Verify output hashes, approval-state transitions, rejection/resubmission, supersession, and invalidation after any version-bound input changes.
- Validate PDF rendering and evidence-pack contents against golden outputs, JSON schema, citation permissions, hashes, archive safety, and regeneration checks.
- Prove tenant isolation with negative API, SQL, graph, vector, S3, worker, and LLM-context tests.
- Run tenant-isolation tests for ordinary users separately from explicit `ADMIN` bypass tests; never treat possession of `ADMIN` as evidence that tenant filtering works.
- Include adversarial queries using ambiguous and overlapping identifiers from both mocked tenants, including administrator/support workflows and projection rebuilds.
- Test site, workspace, collection, and explicit evidence restrictions in combination, including users with multiple roles and memberships.
- Test notification creation, deduplication, permission loss, deep links, read/dismiss state, and absence of restricted metadata in badges and previews.
- Test unauthenticated route denial, expired/revoked invitations and sessions, WAF-facing request limits, demo-viewer read boundaries, forbidden mutation endpoints, and absence of sensitive metadata from the public health endpoint.
- Test all persona flows through the local adapter, plus deployment guardrails proving local identity routes and credentials are absent and Cognito validation cannot be bypassed in AWS configuration.
- Verify that demo-viewer questions produce attributable analysis records while every governed-state mutation and administrative API remains forbidden.
- Verify that the viewer can download only approved outputs, cannot obtain original-source or bulk-export URLs, and cannot turn a preview URL into a direct S3 access path.
- Test prompt injection in source documents and ensure retrieved content cannot alter system policy or authorisation.
- Run provider contract tests against the deterministic fake on every CI run and a small credential-gated OpenAI smoke/evaluation suite separately to detect API, model, and structured-output drift.
- Run deterministic retrieval tests against the pinned local embedding model, and run provider-specific retrieval evaluations before promoting any deployed embedding configuration.
- Compare candidate routing changes against extraction accuracy, citation validity, unsupported-claim rate, abstention behaviour, latency, and cost before promotion.
- Test encryption, audit-view authorisation, retention expiry, legal holds, redaction, and absence of full model content from operational telemetry.
- Evaluate answers for citation validity, unsupported claims, evidence recall, rule/answer consistency, and abstention when support is insufficient.
- Test every citation type for exact resolution, hash mismatch, superseded artifacts, permission denial, malformed locators, table/cell references, and round-trip opening from analysis responses and evidence packs.
- Verify that analysis responses and retrieval traces remain reproducible and auditable but cannot mutate governed evidence or assessment state without an explicit authorised workflow action.
- Exercise partial failures, poison documents, DLQ replay, model-provider failure, graph unavailability, stale indexes, backup restoration, and report reproduction.
- Validate Terraform formatting and plans, container provenance, deployment approvals, rollback instructions, and drift detection for the single shared POC environment.
- Measure and report the experience targets in development and the deployed POC, but do not fail acceptance solely for modest latency variance. Correctness, authorisation, provenance, reproducibility, and successful job completion remain hard acceptance criteria.
- Test reset preconditions, archive completeness, interrupted rebuild recovery, environment-generation isolation, projection reconstruction, and restoration of the previously archived generation.
- Inject projection lag and corruption to verify freshness rejection, reconciliation, and complete graph/vector rebuild from PostgreSQL state.
- Define POC acceptance as:
  - The generated mixed-format laboratory corpus can be ingested and reconciled through the same product interfaces intended for future real records.
  - Every assessment result traces to source evidence and a versioned rule.
  - Every generated claim is cited or explicitly marked unsupported.
  - A parser upgrade can be compared, reviewed, promoted, rolled back, and audited.
  - No cross-tenant evidence reaches retrieval or model context.
  - An approved evidence pack can be regenerated from its recorded evidence baseline and manifest.
  - One evidence item can support several workspaces without duplicate ingestion, while each approved output remains bound to its original versions.
  - Library changes do not affect a workspace until an assessor accepts a visible evidence-baseline diff.
  - An assessment can be reproduced using its pinned evidence baseline, assessment-template version, and rule-engine version.
  - Operators can diagnose a missing-evidence complaint through one correlated trace.

## Assumptions and Boundaries

- The initial domain is regulated laboratory evidence, but the product model is a reusable assessment workspace rather than a single audit-readiness package or a fully generic investigation platform.
- Scientific values and pass/fail criteria in the fictional corpus are illustrative and internally consistent, not clinical, safety, or regulatory guidance.
- Do not generate patient records, human-subject data, clinical-trial conclusions, animal-study records, manufacturing-release claims, or assertions that the fictional catheter is safe, effective, sterile, or approved for use.
- The repository will contain generated documents and structured exports for development and acceptance testing; real customer data onboarding is explicitly out of scope and prohibited for this POC.
- The main tenant contains at most ten source files of each supported format; enterprise-scale corpus benchmarks are not acceptance criteria.
- Performance figures are tuning targets, not contractual SLOs or hard release gates for the POC.
- The first release supports uploads and structured imports; SharePoint, email, LIMS vendor connectors, SFTP, and customer webhooks remain extension points and roadmap items.
- Commercial account management, public onboarding, payments, invoicing, trials, entitlements, and subscription tiers are out of scope for the POC.
- Search-engine indexing, anonymous demos, shared public links, and unauthenticated evidence-pack access are out of scope.
- Outbound notification channels and third-party messaging integrations are out of scope.
- The global `ADMIN` evidence bypass is a mock-data POC simplification and is not an acceptable production support-access model for real customer data.
- Tenant configurability does not include arbitrary expressions, scripts, model prompts, graph queries, or executable plugins in the POC.
- Tenant ontology customisation is limited to namespaced attributes and field mappings; custom entity and relationship types are deferred.
- The POC uses a fixed hierarchical permission model and does not implement a general-purpose ABAC policy language.
- The platform is a production-like mock-data POC but does not claim pilot approval, GxP validation, ISO certification, electronic-signature compliance, or automated regulatory approval.
- Human reviewers remain accountable for resolving extraction ambiguity and approving exported reports.
- Managed SaaS is implemented first. On-premises portability is preserved through provider adapters, containers, and documented data boundaries, but on-prem deployment is not part of the initial POC.
- Operate one shared AWS POC environment. Separate staging/production accounts, blue-green deployment, multi-region failover, and elaborate environment-promotion pipelines are deferred.
- Neo4j and vector search are query accelerators, not additional systems of record; availability degradation must not compromise the authoritative evidence ledger.
- Operating a production Neo4j cluster on AWS is out of scope; Aura is the deployed POC graph service and local Docker provides developer parity.
- Australian-region AWS deployment, encryption in transit and at rest, configurable retention, and no customer-data training by model providers are the defaults.
- Full application-visible model inputs and outputs are retained for governed workflows, subject to tenant retention and legal-hold controls; provider-hidden reasoning is out of scope and must not be represented as captured.
- OpenAI API credentials are deployment secrets and are not required for local deterministic tests. The POC does not use provider-hosted file search as the evidence store because tenant permissions, baselines, provenance, and retrieval traces remain application responsibilities.
- ChatGPT or Codex subscription usage is not a runtime dependency and does not substitute for separately provisioned OpenAI API access.
- All tenant, user, laboratory, customer, project, sample, material, equipment, and document data is fictional. Any future move to real customer data requires a separate security/privacy review, removal of global `ADMIN` evidence access, production support controls, validated retention/deletion processes, and revised deployment approval.
- Upload and import interfaces must warn that only mock data is permitted. Documentation and seeded tenant terms repeat this restriction; automated content classification is not required.
- OCR and scanned-image ingestion are intentionally deferred. The architecture may expose a future parser adapter, but no OCR service, OCR evaluation set, or scan-quality workflow is required for the POC.
- Editable DOCX report export is intentionally deferred; HTML is the versioned report source and PDF is the approved human-readable artifact.

## Corpus Research References

- [CSIRO BMTF polymer development](https://research.csiro.au/bmtf/services/polymer-development/)
- [CSIRO BMTF surface engineering](https://research.csiro.au/bmtf/services/surface-engineering/)
- [CSIRO BMTF biological evaluation](https://research.csiro.au/bmtf/services/biological-evaluation/)
- [CSIRO BMTF equipment](https://research.csiro.au/bmtf/services/equipment/)

## AI Provider References

- [OpenAI models and model-selection guidance](https://developers.openai.com/api/docs/models)
- [OpenAI Responses API](https://developers.openai.com/api/reference/resources/responses)
