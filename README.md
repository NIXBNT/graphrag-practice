# Governed Evidence POC

Governed Evidence is a mock-data, non-production proof of concept for evidence-backed laboratory assessments. It ingests generated PDF, DOCX, XLSX, CSV, JSON and EML records, preserves native provenance, creates immutable evidence baselines, runs deterministic rules, answers bounded questions with validated citations, and renders versioned reports and evidence packs.

The application does not use display fixtures for domain data. The polished UI is populated only by records that have passed through the source → revision → parse → claim → baseline → assessment/investigation/report pipeline. If the API is unavailable or returns an empty collection, the UI shows that state and does not substitute demo rows.

> **MOCK DATA / NON-PRODUCTION.** Do not upload customer, patient, confidential or operational records.

## What the POC demonstrates

- Deterministic mixed-format corpus generation for two intentionally overlapping tenants.
- Immutable source revisions, content hashes and optional S3 copies.
- Deterministic parsing with native PDF/DOCX paragraphs, XLSX rows/cells, CSV rows/fields, JSON pointers and email headers/body locators.
- Typed record claims for calibration, assays, material traceability, deviations and approvals.
- Tenant-, site- and user-filtered source access, search and graph projections.
- Explicit workspace baselines that pin exact revision and claim IDs.
- Named deterministic rules that discover calibration gaps, material-lot conflicts, OOS/deviation links, late approvals and active/superseded SOP evidence.
- Immutable proposed findings and assessment execution traces.
- Bounded investigations with typed, claim-level attribution; every returned factual claim is validated against supplied citation indices and resolved back to source hashes and locators.
- Evidence-derived PDF reports and ZIP evidence packs containing canonical assessment JSON and the exact pinned source files.
- A frontend read model assembled from persisted resources only.
- Golden tests for prompt → evidence bundle → rule → report validity, unsupported questions and tenant isolation.

The complete product and security contract is in [SPEC.md](SPEC.md). The removed hardcodes and their authoritative replacements are tracked in [docs/hardcoded-data-audit.md](docs/hardcoded-data-audit.md).

## End-to-end data flow

```mermaid
flowchart LR
    A[Generated scenario] --> B[PDF / DOCX / XLSX / CSV / JSON / EML]
    B --> C[Source upload service]
    C --> D[Immutable source revision + SHA-256]
    D --> E[Deterministic parse artifact]
    E --> F[Typed claims with native locators]
    F --> G[Permission-filtered projections]
    F --> H[Workspace evidence baseline]
    H --> I[Deterministic assessment rules]
    I --> J[Results + proposed findings]
    H --> K[Bounded investigation]
    K --> L[Validated citations]
    I --> M[Evidence-derived report]
    L --> M
    M --> N[PDF + evidence-pack ZIP]
    C --> O[API read models]
    J --> O
    L --> O
    N --> O
    O --> P[Next.js application]
```

The scenario manifest supplies tenancy and setup metadata, not discovered answers. Expected anomaly labels are never copied into ingestion manifests, claims, rule results or reports. Rules operate only on parsed source content.

## Quick start

### Supported local stack

Requirements: Docker with Compose.

```bash
make compose-up
```

Open [http://localhost:3000](http://localhost:3000). The API is at [http://localhost:8000](http://localhost:8000), and `GET /readyz` reports database readiness.

The first API startup loads `corpus/generated/release-2026.07.1/manifest.json`, submits every artifact through the normal ingestion service, completes deterministic parsing, creates four evidence-backed demo workspaces, executes their rules, runs their canonical investigations and creates in-review reports. The isolation tenant receives the same identifiers and concepts in tenant-scoped source records.

Stop the stack with:

```bash
make compose-down
```

To destroy only the local mock-data volumes and rebuild from the corpus:

```bash
make compose-reset
make compose-up
```

### Run services directly

Requirements: Python 3.12+, [uv](https://docs.astral.sh/uv/), and Node.js 22.

```bash
make install
uv run governed-evidence-api
```

In another terminal:

```bash
npm --prefix web run dev
```

Development mode proxies `/api/v1` to `http://127.0.0.1:8000`. Override that origin with `API_ORIGIN` if required.

## Deterministic corpus

The canonical generator inputs live in:

- `corpus/scenarios/release-2026.07.1.json` — tenant, site, volume and anomaly-generating inputs.
- `corpus/scenarios/golden-cases.json` — workspace setup, canonical prompts and externally observable expectations.
- `corpus/expectations/release-2026.07.1.json` — generator completeness and isolation checks.

Generated artifacts are committed under `corpus/generated/release-2026.07.1`; the compact regression subset is under `corpus/golden`.

Regenerate and verify the full release:

```bash
make corpus
```

To intentionally refresh the golden bytes after reviewing a scenario change:

```bash
uv run python scripts/generate_corpus.py --clean --update-golden
uv run python scripts/verify_corpus.py
```

Generation uses fixed timestamps, sorted archive members, stable metadata and a versioned seed. Hash changes are therefore reviewable source changes, not incidental file noise.

## Golden scenarios

`tests/test_golden_pipeline.py` verifies these flows against a fresh database:

| Prompt | Required surfaced evidence | Deterministic result |
| --- | --- | --- |
| Which instrument has a calibration gap? | `demo-calibrations`, `INST-007`, `status=GAP` | `equipment-calibration: not_satisfied` |
| Which records disagree about material lot `LOT-POLY-042`? | formulations and deviation records, including `LOT-POLY-042A` | `material-lot-consistency: not_satisfied` |
| What evidence links OOS assay `ASSAY-004` to a deviation? | assay JSON record and deviation DOCX paragraphs | `oos-deviation: not_satisfied` |
| Was approval timely? | approval EML plus pending disposition | `approval-timeliness: not_satisfied` |
| Which coating SOP is active and which is superseded? | exact v1 and v2 SOP source spans | cited lineage response |
| Who performed the second review? | no supporting claim | explicit unsupported response, zero citations |

The suite also approves each generated report, verifies the downloaded PDF hash, extracts and checks its rule text, opens the evidence pack, and hashes every packed source against the corpus manifest. A separate overlapping-identifier query proves that isolation citations contain only isolation-tenant source keys and metadata.

Run just the golden contract:

```bash
uv run pytest -q tests/test_golden_pipeline.py
```

## Verification

```bash
# Python formatting, lint and type analysis
make lint

# Backend unit, security, integration and golden tests
make test

# Frontend contract/component tests, typecheck, lint and production build
npm --prefix web test -- --run
npm --prefix web run typecheck
npm --prefix web run lint
npm --prefix web run build

# Browser navigation against an already-running Compose stack
make e2e
```

The browser tests visit every primary route against the live API. The frontend contract tests separately prove that empty and failed bootstrap responses never resurrect display fixtures.

## Main API surfaces

| Area | Endpoints |
| --- | --- |
| Bootstrap/read model | `GET /api/v1/bootstrap`, `GET /api/v1/homepage` |
| Evidence | `GET /api/v1/sources`, `POST /api/v1/sources/upload`, revision parse/claim endpoints |
| Workspaces | workspace create/list/summary, baseline creation, assessment run and result endpoints |
| Investigation | investigation list/create/detail and `POST /api/v1/citations/validate` |
| Search/graph | `GET /api/v1/search`, `GET /api/v1/graph/neighbourhood`, projection status |
| Reports | report create/list, approve, PDF download and evidence-pack download |
| Operations | audited ADMIN context, projection reconcile/rebuild and environment archive/reset |

Local authentication is header-based and exists only for development. The UI identity switcher maps to seeded memberships and capabilities. AWS mode rejects local authentication and uses Cognito configuration; see the runbooks under `docs/runbooks`.

## Repository map

```text
src/governed_evidence/   FastAPI, persistence, parsing, rules, projections and read models
web/                     Next.js application; no domain display fixtures
corpus/                  scenario inputs, deterministic outputs and golden subset
tests/                   backend, security, journey and golden contracts
e2e/                     Playwright navigation checks
scripts/                 corpus, local environment and deployment utilities
infra/                   AWS bootstrap and application Terraform
docs/                    ADRs, runbooks, UX reference and hardcode audit
```

## Honest POC boundaries

This remains a non-production proof of concept. It does not claim regulatory validation, GxP compliance, certification or electronic signatures. Parsing targets generated text-native records and does not provide OCR. Domain rules cover the checked-in fictional scenarios, not arbitrary laboratory schemas. Source collections, mapping review, entity resolution, invitations and several enterprise controls in `SPEC.md` are not presented as working UI actions until their persisted workflows exist.

AI output is never promoted to governed evidence and cannot change assessment status or create a governed finding. The offline provider is deterministic for testability. Live investigations require `LLM_PROFILE=live`, an explicit provider, and a pinned model ID (aliases containing `latest` are rejected):

- OpenAI: `LLM_PROVIDER=openai`, `OPENAI_API_KEY`, and `LLM_INVESTIGATION_MODEL`.
- Anthropic: `LLM_PROVIDER=anthropic`, `ANTHROPIC_API_KEY`, and `ANTHROPIC_MODEL`.
- Amazon Bedrock: `LLM_PROVIDER=bedrock`, AWS credentials/role access, `AWS_REGION`, and `BEDROCK_TEXT_MODEL_ID`. The AWS application profile selects Bedrock by default when the provider is `auto`.

The standard test suite clears inherited provider credentials and forces automatic provider selection back to the deterministic fake provider, so a developer's local `.env` cannot accidentally make tests nondeterministic or billable.
