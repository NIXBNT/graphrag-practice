# Deployment rollback

Images are immutable Git commit tags. Never retag or overwrite an image.

1. Identify the last accepted deployment manifest in `s3://<artifact-bucket>/deployments/` and its application commit, infrastructure revision, corpus release, and schema version.
2. Re-run the protected deployment workflow at that commit or set `image_tag` to the recorded commit and produce a new reviewed Terraform plan.
3. If the release included a backward-incompatible migration, restore the pre-change RDS snapshot to a new instance and validate it following `backup-restore.md`; do not run destructive down-migrations on the only ledger.
4. Apply the saved plan, wait for ECS deployment stability, and verify health, Cognito guardrails, golden corpus, tenant isolation, citations, and audit traces.
5. For projection regressions, leave PostgreSQL/S3 untouched, create a new projection generation, rebuild/reconcile it, and atomically promote only after checks pass.

Terraform state version rollback is an emergency procedure, not normal application rollback. It requires a change record and comparison against actual AWS resources before selecting an older S3 state version.

