# Governed Evidence Platform

This context defines the shared language for organising regulated evidence and assessment work in Governed Evidence.

## Language

**Assessment workspace**:
A bounded collection of evidence, participants, rules or controls, questions, findings, reviews, and generated outputs for a defined regulated purpose.
_Avoid_: Audit package, project, case, engagement

**Evidence library**:
A tenant's governed collection of source material and traceable derived evidence, reusable across assessment workspaces subject to permissions and version selection.
_Avoid_: Document repository, workspace files, knowledge base

**Source collection**:
A governed grouping of ingested sources that establishes their default lab/site scope, membership, classification, and retention settings.
_Avoid_: Folder, bucket, workspace files

**Evidence baseline**:
The explicit, version-pinned selection of authorised evidence against which a workspace's assessments and findings are produced. Changes in the evidence library affect it only after an assessor accepts a reviewed refresh.
_Avoid_: Snapshot, latest evidence, workspace copy

**Assessment template**:
A versioned definition of an assessment's applicability questions, rules, required evidence patterns, severity guidance, and output structure. A workspace pins a published version, while tenant-specific changes are made through a new draft and version.
_Avoid_: Audit package, checklist, rule set

**System assessment template**:
A published assessment template supplied with the platform and available for tenants to use or clone without changing the original version.
_Avoid_: Mandatory audit, hard-coded workflow, tenant template

**Candidate evidence**:
A source-grounded claim produced by probabilistic extraction that has not yet been accepted as governed evidence by an evidence steward. Confidence prioritises review but does not establish truth.
_Avoid_: AI fact, unverified evidence, active claim

**Entity-link proposal**:
A reviewable suggestion that two source records refer to the same domain entity when trusted deterministic identity is unavailable. It has no effect until an evidence steward accepts it.
_Avoid_: Automatic merge, fuzzy match, duplicate entity

**Mapping profile**:
A versioned, steward-approved definition of how a recognised structured source schema maps fields, identities, units, and reconciliation expectations into the governed evidence model.
_Avoid_: Import script, column mapping, parser configuration

**Source revision**:
An immutable version of a source identified through a trusted stable source key and changed content. Similar filenames alone do not establish revision lineage.
_Avoid_: Replacement file, duplicate upload, latest document

**Finding**:
A reviewed issue within an assessment workspace whose lifecycle, rationale, supporting evidence, and disposition are preserved as an append-only history.
_Avoid_: Failed rule, alert, AI conclusion

**Assessment result**:
The immutable outcome of executing one deterministic assessment rule against a specific evidence baseline and template version. It records what the system evaluated but is not itself a finding.
_Avoid_: Finding, alert, compliance decision

**Proposed finding**:
An assessment exception awaiting assessor triage before it can enter the governed finding register.
_Avoid_: Finding, failed rule, automatic issue

**Analysis response**:
An immutable, reproducible answer produced during natural-language investigation, together with its authorised retrieval and generation trace. It is neither governed evidence nor an assessment finding.
_Avoid_: AI evidence, conclusion, finding

**Mock data**:
Wholly fictional organisations, identities, laboratory records, documents, and outputs generated for the POC. It must not contain customer, patient, confidential, or other real operational data.
_Avoid_: Sample customer data, anonymised production data, pilot data

**Accepted exception**:
A finding that remains unresolved but an approver has explicitly accepted, with rationale, for a particular assessment output.
_Avoid_: Ignored finding, waived error, false positive

**Tenant administrator**:
A participant responsible for a tenant's users, sites, policies, and integration settings.
_Avoid_: Superuser, system administrator

**Platform operator**:
A service-side participant holding the POC's global `ADMIN` role, with unrestricted access across mock-data tenants for provisioning and troubleshooting.
_Avoid_: Tenant administrator, support user

**Demo viewer**:
A trusted external participant with named, attributable access to explore the mock-data POC and run audited natural-language investigations without changing governed evidence, configuration, assessments, findings, or approvals.
_Avoid_: Guest, evaluator, shared demo user

**Evidence steward**:
A participant responsible for onboarding evidence and resolving extraction, conflict, and entity-resolution issues.
_Avoid_: Data uploader, data operator

**Assessor**:
A participant who scopes assessment work, investigates evidence, applies rules or controls, and records findings.
_Avoid_: Investigator, auditor, analyst

**Approver**:
A participant accountable for reviewing findings and approving reports or evidence packs.
_Avoid_: Reviewer, signatory

**Approval**:
An internal, immutable attestation by an approver over one exact version of a report or evidence pack and its recorded inputs. It is a workflow control, not a regulated electronic signature.
_Avoid_: Sign-off, electronic signature, certification
