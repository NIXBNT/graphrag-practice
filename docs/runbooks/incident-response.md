# Incident response and troubleshooting

Start with one correlation ID. Query metadata-focused CloudWatch logs, X-Ray traces, ECS service events, SQS message age/DLQ counts, RDS health, projection checkpoints, and the append-only audit event. Do not log or copy restricted snippets to general observability systems.

For a missing-evidence complaint:

1. Verify actor, tenant context, capability, site/workspace/collection/evidence restriction resolution, and evidence-ID allow-list from the audited effective-access explanation.
2. Follow the ingestion job and outbox event to its source revision, parse artifact, active/candidate claim, projection generation, and checkpoint.
3. Compare SQL results with graph/vector projection reconciliation for only the authorized evidence IDs.
4. Validate the exact citation locator and artifact hash. Fail closed on stale, malformed, superseded, mismatched, or unauthorized locators.
5. If a poison job reached the DLQ, preserve its correlation metadata, fix the cause, and redrive only that message after confirming handler idempotency.

Contain cross-tenant suspicion immediately: disable affected API/worker services, preserve logs and audit state, revoke relevant Cognito sessions, and do not use `ADMIN` tests as evidence that ordinary isolation works.

CloudWatch alarms cover API health, target 5xx, worker task count, DLQ depth, and RDS free storage. Budget alerts are cost controls, not service-health signals.

