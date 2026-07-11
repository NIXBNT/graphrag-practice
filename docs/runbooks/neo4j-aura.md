# Optional Neo4j Aura projection

The POC is fully operable with `graph_backend=postgres`. Aura is a rebuildable read projection and must never originate or promote governed evidence.

Aura tenant/project creation is not supported by the AWS Terraform provider and remains an explicitly approved external bootstrap:

1. Create a smallest-suitable Aura instance in an Australian region when available, with a project-scoped operator identity.
2. Restrict network access and record the exact Aura version/edition and backup policy. Local development must remain on compatible Neo4j 5 Cypher and schema behavior.
3. Put `{"uri":"neo4j+s://...","username":"...","password":"..."}` in a mode-600 local file, then run `scripts/configure-external-secret.sh neo4j /secure/path/aura.json`. Delete the local copy through the approved secret-store workflow.
4. Set `graph_backend=neo4j`, deploy, rebuild a new projection generation from PostgreSQL, reconcile it, and promote it atomically.

If Aura is unavailable, stale, or corrupt, fail graph-specific operations explicitly and switch back to the PostgreSQL graph fallback. Do not re-ingest originals or accept projection state as authoritative.

