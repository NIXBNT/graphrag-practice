# Deterministic mock corpus

This corpus is entirely fictional and is restricted to **MOCK DATA / NON-PRODUCTION** use.

- `scenarios/` is the canonical input and must be reviewed before rendered artifacts.
- `expectations/` defines anomalies, overlap tokens, assessment outcomes, and the stable golden selection.
- `generated/` contains the complete two-tenant release.
- `golden/` contains the small information-dense regression subset.

Regenerate and verify with `make corpus`. Generation uses fixed timestamps, sorted ZIP members, stable PDF metadata, and a versioned random seed. The isolation tenant deliberately reuses identifiers and semantic content; it must always be indexed during tenant-isolation tests.

