#!/usr/bin/env python3
"""Verify corpus determinism, format coverage, golden hashes, and tenant overlap."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from generate_corpus import DEFAULT_OUTPUT, EXPECTATIONS, GOLDEN, generate, sha256


def main() -> None:
    expected = json.loads(EXPECTATIONS.read_text())
    committed = json.loads((DEFAULT_OUTPUT / "manifest.json").read_text())
    with tempfile.TemporaryDirectory() as directory:
        regenerated_path = generate(Path(directory) / "release", clean=True, update_golden=False)
        regenerated = json.loads(regenerated_path.read_text())

    committed_hashes = {item["artifact_id"]: item["sha256"] for item in committed["artifacts"]}
    regenerated_hashes = {item["artifact_id"]: item["sha256"] for item in regenerated["artifacts"]}
    if committed_hashes != regenerated_hashes:
        raise SystemExit("Corpus is not deterministic; run scripts/generate_corpus.py --clean --update-golden")

    formats = {item["format"] for item in committed["artifacts"]}
    if formats != set(expected["required_formats"]):
        raise SystemExit(f"Format coverage differs: {sorted(formats)}")
    if len({item["tenant_id"] for item in committed["artifacts"]}) != expected["tenant_count"]:
        raise SystemExit("Expected exactly two tenants")

    golden = json.loads((GOLDEN / "manifest.json").read_text())
    for item in golden["artifacts"]:
        path = GOLDEN / item["path"]
        if sha256(path) != item["sha256"]:
            raise SystemExit(f"Golden hash mismatch: {path}")
    artifact_count = len(committed["artifacts"])
    golden_count = len(golden["artifacts"])
    print(f"verified release={committed['release']} artifacts={artifact_count} golden={golden_count}")


if __name__ == "__main__":
    main()
