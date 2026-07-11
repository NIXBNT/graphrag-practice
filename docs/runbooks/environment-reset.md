# Environment archive and reset

Automatic nightly reset is prohibited. A reset requires `ADMIN`, an explicit tenant/platform context, a reason, operator approval, and the exact corpus release.

1. Announce a maintenance window and activate the application maintenance gate so no tenant mutation can start.
2. Confirm no ingestion, assessment, report, evidence-pack, projection, or prior reset job is running.
3. Create an RDS manual snapshot.
4. Run `scripts/reset-environment.sh`. It first requests an immutable export of the authoritative audit ledger, user analysis responses, findings, approvals, and output manifests, then requests reset with a new time-derived generation ID. It will not proceed without `CONFIRM_RESET=RESET-MOCK-ENVIRONMENT`.
5. Monitor both asynchronous jobs by correlation ID. Do not manually delete ledger rows.
6. Verify the archive manifest and Object Lock retention, reconstruct the selected corpus under new identifiers, rebuild projections, and run tenant-isolation/golden checks.
7. Remove the maintenance gate only when all projection checkpoints are current and acceptance checks pass.

The archive/reset endpoints are a required application contract. If either endpoint is unavailable, stop: a database truncate plus reseed is not an acceptable substitute because it loses governed history.

To recover an interrupted reset, keep maintenance enabled, query the durable reset job and environment-generation ledger, and resume its idempotent phase. To restore an archived generation, follow `backup-restore.md`, validate its archive manifest, and restore to a separate environment generation before any cutover.

