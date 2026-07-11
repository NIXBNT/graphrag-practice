# Environment archive and reset

Automatic nightly reset is prohibited. The implemented operation is a single `POST /api/v1/admin/environment-reset` request. It requires an authenticated user with the tenant `ADMIN` capability, `X-Tenant-ID`, `Idempotency-Key`, and the exact JSON confirmation `{"confirmation":"RESET MOCK ENVIRONMENT"}`.

Although the endpoint returns HTTP `202`, the current POC executes archive and reset synchronously before responding. A successful response therefore has `kind=environment_reset`, `status=completed`, `progress=100`, an archive hash/URI, the archived generation ID, and the newly active generation ID. The script fails closed if the response is merely queued or running.

## Before the reset

1. Record operator approval, change ticket/reason, selected corpus release, tenant context, and maintenance window.
2. Activate the application maintenance gate and confirm no ingestion, assessment, report, evidence-pack, projection, or prior reset is running.
3. Create an RDS manual snapshot and record its identifier in the change ticket.
4. Choose one unique idempotency key and preserve it for retries. Include the change ticket and corpus release, for example `reset-CHG-1042-2026.07.1`. Reusing the same key returns the original completed job and prevents a second reset; changing the key authorizes a distinct operation.
5. Obtain a short-lived Cognito ID token for a named user whose active tenant membership includes `tenant:admin`. Never place it in shell history or a ticket.

## Execute once

Export the operational inputs without printing them:

```bash
export APPLICATION_URL=https://example.cloudfront.net
export ADMIN_BEARER_TOKEN='<short-lived Cognito ID token>'
export TENANT_ID=tenant-demo
export RESET_IDEMPOTENCY_KEY=reset-CHG-1042-2026.07.1
export ADMIN_REASON='CHG-1042 approved demonstration refresh'
export CORPUS_RELEASE=2026.07.1
export CONFIRM_RESET='RESET MOCK ENVIRONMENT'
./scripts/reset-environment.sh
unset ADMIN_BEARER_TOKEN
```

The script sends exactly one archive-and-reset operation. It does not call a separate archive endpoint. `ADMIN_REASON` and `CORPUS_RELEASE` are forwarded as operational headers, while the implemented API durably stores the idempotency key on the reset job; include the change ticket and corpus release in that key. The current API request schema otherwise accepts only the confirmation field, so retain the full reason, approval, snapshot ID, and script output in the operator change record rather than claiming they are persisted as reset payload fields.

## Verify and release maintenance

1. Record the returned job ID, correlation ID, old/new generation IDs, and archive hash.
2. Verify the archive object exists in the restricted archive bucket, its hash matches, and Object Lock retention is active.
3. Confirm the newly seeded generation uses new governed identifiers and the expected corpus release.
4. Run projection reconciliation, golden-corpus checks, and tenant-isolation tests.
5. Remove the maintenance gate only after the database, object archive, and projections are consistent.

If the request fails or returns anything other than completed progress, keep maintenance active and investigate by correlation/job ID. Retry with the same idempotency key; do not generate a new key unless an operator has explicitly approved a second reset. A database truncate or direct reseed is not an acceptable substitute because it bypasses the required immutable archive.

To restore an archived generation, follow `backup-restore.md`, validate its archive manifest, and restore into a separate environment generation before cutover.

