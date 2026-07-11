# Backup and restore

## Backup coverage

- RDS automated backups retain one day in the target AWS free-plan account; take a manual snapshot before schema changes or resets and retain governed reset history in the Object Lock archive.
- S3 originals/artifacts use KMS encryption and versioning. The environment archive bucket additionally uses seven-year governance-mode Object Lock.
- Terraform state is KMS-encrypted and versioned in a separate bootstrap bucket with DynamoDB locking.
- Neo4j and vector data are projections, not backups. Rebuild them from the PostgreSQL ledger.

## Quarterly restore exercise

1. Record a change ticket and stop mutating traffic by scaling API/worker services to zero or enabling the application maintenance gate.
2. Restore the selected RDS snapshot to a new identifier and private subnet group. Never overwrite the source instance.
3. Create a new database secret version pointing at the restored endpoint; do not print it. Deploy one API task with the restored secret and `desired_count=0` until validation.
4. Verify ledger counts, immutable source-revision hashes, audit sequence continuity, approved-output hashes, and environment-generation ID.
5. Restore required S3 object versions into a separate validation prefix. Verify manifests and hashes before exposing them.
6. Rebuild graph/vector projections from the ledger, reconcile counts and checkpoints, then run golden and cross-tenant isolation checks.
7. Route normal tasks to the restored database only after approval. Preserve the prior instance until the exercise is signed off.

If a restore is interrupted, retain both endpoints, identify the last durable migration/projection checkpoint, and resume idempotently. Never improvise by copying current projection state over the authoritative ledger.
