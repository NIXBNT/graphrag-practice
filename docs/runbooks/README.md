# Governed Evidence POC operations

These runbooks apply only to the **MOCK DATA / NON-PRODUCTION** POC in `ap-southeast-2`. They do not authorize use with real customer, patient, confidential, or operational data.

| Runbook | Purpose |
| --- | --- |
| [bootstrap-and-deploy.md](bootstrap-and-deploy.md) | Establish remote state/OIDC and deploy through the protected GitHub Environment. |
| [backup-restore.md](backup-restore.md) | Test RDS, S3, and generation archive restoration. |
| [environment-reset.md](environment-reset.md) | Archive and reset a versioned mock environment safely. |
| [incident-response.md](incident-response.md) | Trace a complaint, inspect queues, and contain service failures without disclosing evidence. |
| [rollback.md](rollback.md) | Roll back immutable images/infrastructure and reconstruct projections. |
| [neo4j-aura.md](neo4j-aura.md) | Register optional externally bootstrapped Aura credentials. |

Operational logs must remain metadata-only. Never paste credentials, source content, model prompts, retrieved evidence, or raw model output into commands, tickets, logs, or diagnostic bundles.

