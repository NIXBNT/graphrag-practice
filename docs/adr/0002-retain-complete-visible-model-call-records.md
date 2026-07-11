# Retain complete application-visible model-call records

Status: accepted

For governed extraction, investigation, and report-generation calls, retain the complete application-visible prompts, retrieved context, tool interactions, request settings, and raw provider responses. This was chosen because regulated users must be able to reconstruct what evidence a model received and what it returned, while strict separation from operational telemetry limits the privacy and access risks created by retaining that content.

## Considered Options

- Retain only model metadata and hashes. Rejected because it cannot reproduce or investigate unsupported, incomplete, or permission-sensitive outputs.
- Put complete prompts and responses in ordinary application logs. Rejected because support access, log replication, alerting, and analytics would create uncontrolled paths to tenant evidence.
- Retain only final user-facing answers. Rejected because post-processing can hide the provider response and retrieval context needed to diagnose model behaviour.

## Consequences

- Full model-call payloads require encryption, tenant-scoped authorisation, configurable retention, legal holds, and audited access.
- Operational logs, traces, alerts, and exception messages contain redacted metadata rather than full prompts or evidence.
- Provider-hidden chain-of-thought is not requested, inferred, or represented as retained; only application-visible structured rationales or reasoning summaries are stored.
- Deletion, export, backup, and incident-response procedures must account for restricted model-call records as customer evidence-bearing data.
