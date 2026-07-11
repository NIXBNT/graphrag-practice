# Use an authoritative evidence ledger with rebuildable query projections

Status: accepted

Immutable source records are preserved in S3, while PostgreSQL is the authoritative ledger for source metadata, artifact versions, accepted claims, permissions, reviews, workspace baselines, and assessment results. Neo4j and `pgvector` are rebuildable query projections because graph traversal and semantic retrieval benefit from specialised indexes, but allowing those stores to originate governed evidence would make consistency, recovery, and auditability ambiguous.

## Considered Options

- Make PostgreSQL, Neo4j, and the vector index co-equal systems of record. Rejected because partial writes and divergent lifecycle rules would make governed evidence difficult to reconcile.
- Use PostgreSQL alone. Rejected because it removes useful graph and semantic-query capabilities from the POC solely to avoid projection management.
- Use S3 as the only system of record and reconstruct all state from files. Rejected because reviews, permissions, promotions, baselines, and assessments require an authoritative transactional ledger.

## Consequences

- Governed state changes commit to PostgreSQL and reach Neo4j and `pgvector` through versioned outbox events or equivalent records.
- Requests verify projection freshness and must reject, retry, or use an explicitly supported degraded path when required projections lag.
- Projection reconciliation and full rebuilds are required operational capabilities.
- Neo4j and vector-search availability can reduce query functionality but cannot change authoritative evidence state.
