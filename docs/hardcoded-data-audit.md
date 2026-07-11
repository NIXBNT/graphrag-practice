# Hardcoded data and analysis audit

This audit is the migration checklist for the evidence-backed POC. A line item is complete only when its value is derived from persisted records created by the corpus ingestion and analysis pipeline. Empty API results must render as empty states; they must never be replaced with display fixtures.

| Surface | Hardcoded or synthetic behaviour | Authoritative replacement |
| --- | --- | --- |
| Application state | `demoHome` is used as initial state and silently merged into successful API responses. | Empty loading state followed by the complete `/bootstrap` read model. |
| Home attention cards | Counts, age and health are literal values. | Aggregates over pending claims, proposed findings, reports, jobs and projection health. |
| Review queue | Every task, reason, severity and related record is a frontend fixture. | Review tasks projected from assessment results, proposed findings and report approvals. |
| Evidence library | Collection, site, revision, claim count, owner, status and hash are invented by frontend normalisers. | Joined `Source`, active `SourceRevision`, `ParseArtifact`, `Claim`, `SourceSite`, `Site` and audit data. |
| Evidence details | Parser version and provenance steps are static copy. | Persisted parse artifact version/hash and claim counts. |
| Workspaces | Names, template/baseline labels, counts, progress, activity and next action are fixtures or normaliser defaults. | Joined workspace/baseline/template/run/result/finding/report summaries. |
| Workspace detail | Results, baseline metrics, findings, workflow stages and activity are literal arrays. | Latest assessment run and results with cited claims, plus finding and audit projections. |
| Reviews | Comparison values, confidence, source excerpt and decisions are local UI state. | Typed review-detail payloads and persisted transition endpoints. |
| Investigations | Demo mode clones an unrelated answer and citations for any question. | Persisted `AnalysisResponse` records produced by bounded retrieval with validated locators. |
| Reports | Rows, hashes, preview and rule version are fixtures; reports accept a caller-written summary. | Reports assembled from the pinned baseline, assessment results and cited evidence; downloadable bytes and evidence pack from the API. |
| Administration | Membership/job/projection counts and health are literal values. | Tenant membership, job and projection health aggregates. |
| Personas | Development identities and display names are frontend fixtures. | Bootstrap principal joined to tenant membership and site scope. |
| Runtime seed | One inline CSV is created per tenant; the generated mixed-format corpus is ignored. | Load the deterministic corpus manifest and pass every file through `create_ingestion`. |
| Parsing | XLSX cells and JSON leaves lose record context; claim types are keyword-only. | Record-level canonical items plus schema-aware typed facts with resolvable native locators. |
| Assessment | Generic evidence-presence and negative-word matching. | Named deterministic rules that compare linked records and preserve exact evidence claim IDs. |
| Corpus expectations | Anomaly labels are checked only as generator metadata. | Golden tests that upload source bytes and assert discovered rules, citations and report content. |
| Evidence pack | Contains only a PDF and small manifest. | Manifest, canonical result JSON, cited source revisions and citation validation material. |

## Golden acceptance scenarios

The canonical scenario file declares setup and expected externally observable semantics, never database UUIDs or timestamps.

1. `Which instrument has a calibration gap?` surfaces the `INST-007` calibration row and a failed calibration rule.
2. `Which records disagree about material lot LOT-POLY-042?` surfaces the formulation and deviation records and a material-lot mismatch.
3. `What evidence links OOS assay ASSAY-004 to a deviation?` surfaces the assay and deviation records and an OOS/deviation rule result.
4. `Was approval timely?` surfaces the approval email and a late-approval result.
5. `Which coating SOP is active and which is superseded?` surfaces both exact SOP revisions and their version states.
6. `Who performed the second review?` returns an explicit unsupported response with no citations.
7. A tenant-isolation query returns only evidence owned by the active tenant even when identifiers overlap.

Stable assertions use source stable keys, content hashes, native locators, rule IDs and canonical report fields. Random IDs, relative times and correlation IDs are never golden values.
