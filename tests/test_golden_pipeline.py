import hashlib
import io
import json
import zipfile
from pathlib import Path

from pypdf import PdfReader
from sqlalchemy import select

from governed_evidence.database import SessionLocal
from governed_evidence.models import (
    AssessmentResult,
    AssessmentRun,
    Baseline,
    Source,
    SourceRevision,
    TemplateVersion,
    Workspace,
)

ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((ROOT / "corpus/scenarios/golden-cases.json").read_text())
MANIFEST = json.loads((ROOT / "corpus/generated/release-2026.07.1/manifest.json").read_text())
DEMO_HEADERS = {"X-Tenant-ID": "tenant-demo", "X-User-ID": "assessor-demo"}
APPROVER_HEADERS = {"X-Tenant-ID": "tenant-demo", "X-User-ID": "approver-demo"}


def _items(client, path: str, headers: dict[str, str]) -> list[dict]:
    response = client.get(path, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["items"]


def _workspace_by_name(client, name: str) -> dict:
    return next(
        workspace for workspace in _items(client, "/api/v1/workspaces", DEMO_HEADERS) if workspace["name"] == name
    )


def _manifest_by_id() -> dict[str, dict]:
    return {artifact["artifact_id"]: artifact for artifact in MANIFEST["artifacts"]}


def test_generated_files_are_ingested_and_hashed_without_importing_expected_anomalies(client):
    expected = _manifest_by_id()
    with SessionLocal() as db:
        sources = list(db.scalars(select(Source)))
        assert {source.stable_key for source in sources} == set(expected)
        for source in sources:
            revision = db.get(SourceRevision, source.active_revision_id)
            artifact = expected[source.stable_key]
            path = ROOT / "corpus/generated/release-2026.07.1" / artifact["path"]
            assert revision is not None
            assert revision.content == path.read_bytes()
            assert revision.content_hash == hashlib.sha256(path.read_bytes()).hexdigest() == artifact["sha256"]
            serialized = json.dumps(revision.ingestion_manifest)
            assert "anomalies" not in serialized
            assert not set(artifact["anomalies"]).intersection(serialized)


def test_golden_prompt_evidence_rule_report_and_pack_contract(client):
    expected_artifacts = _manifest_by_id()
    reports = _items(client, "/api/v1/reports", DEMO_HEADERS)
    investigations = _items(client, "/api/v1/investigations", DEMO_HEADERS)

    for case in CASES["workspaces"]:
        workspace = _workspace_by_name(client, case["name"])
        assert workspace["baselineRevisionCount"] == len(case["artifact_ids"])
        assert workspace["baselineClaimCount"] > 0
        result = next(row for row in workspace["results"] if row["rule"] == case["expected_rule"])
        assert result["status"] == case["expected_status"]
        assert result["evidence"]

        response = next(item for item in investigations if item["question"] == case["prompt"])
        citation_keys = {citation["source_key"] for citation in response["citations"]}
        assert set(case["expected_sources"]).issubset(citation_keys)
        for citation in response["citations"]:
            validation = client.post("/api/v1/citations/validate", headers=DEMO_HEADERS, json=citation)
            assert validation.status_code == 200
            assert validation.json()["validation_status"] == "valid"

        surfaced_text = "\n".join(
            [citation["preview"] for citation in response["citations"]]
            + [evidence["excerpt"] for evidence in result["evidence"]]
        )
        assert all(term in surfaced_text for term in case["expected_terms"])

        report = next(item for item in reports if item["workspace_id"] == workspace["id"])
        report_result = next(row for row in report["content"]["results"] if row["rule_id"] == case["expected_rule"])
        assert report_result["status"] == case["expected_status"]
        assert set(case["expected_sources"]).issubset(
            {evidence["source_key"] for evidence in report_result["evidence"]}
        )

        approval = client.post(
            f"/api/v1/reports/{report['id']}/approve",
            headers=APPROVER_HEADERS,
            json={"comment": "Golden verification of exact evidence-derived output"},
        )
        assert approval.status_code == 200, approval.text
        pdf = client.get(f"/api/v1/reports/{report['id']}/download", headers=APPROVER_HEADERS)
        assert pdf.status_code == 200
        assert hashlib.sha256(pdf.content).hexdigest() == report["hash"].removeprefix("sha256:")
        pdf_text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf.content)).pages)
        assert case["expected_rule"] in pdf_text
        assert case["expected_status"] in pdf_text

        pack = client.get(f"/api/v1/reports/{report['id']}/evidence-pack", headers=APPROVER_HEADERS)
        assert pack.status_code == 200
        with zipfile.ZipFile(io.BytesIO(pack.content)) as archive:
            assert {"manifest.json", "assessment-results.json", "report.pdf"}.issubset(archive.namelist())
            pack_manifest = json.loads(archive.read("manifest.json"))
            assert pack_manifest["report_sha256"] == report["hash"].removeprefix("sha256:")
            assert set(case["artifact_ids"]) == {source["source_key"] for source in pack_manifest["sources"]}
            for artifact_id in case["artifact_ids"]:
                record = expected_artifacts[artifact_id]
                name = next(name for name in archive.namelist() if name.startswith(f"sources/{artifact_id}/"))
                assert hashlib.sha256(archive.read(name)).hexdigest() == record["sha256"]


def test_additional_golden_prompts_include_sop_lineage_and_explicit_abstention(client):
    for scenario in CASES["additional_prompts"]:
        workspace_case = next(case for case in CASES["workspaces"] if case["key"] == scenario["workspace"])
        workspace = _workspace_by_name(client, workspace_case["name"])
        response = client.post(
            "/api/v1/investigations",
            headers=DEMO_HEADERS,
            json={"workspace_id": workspace["id"], "question": scenario["prompt"]},
        )
        assert response.status_code == 201, response.text
        payload = response.json()
        if scenario.get("unsupported"):
            assert payload["answer"].startswith("Unsupported:")
            assert payload["citations"] == []
            assert payload["retrieval_trace"]["unsupported"] is True
        else:
            keys = {citation["source_key"] for citation in payload["citations"]}
            assert set(scenario["expected_sources"]).issubset(keys)
            text = "\n".join(citation["preview"] for citation in payload["citations"])
            assert all(term in text for term in scenario["expected_terms"])


def test_overlapping_isolation_prompt_never_returns_demo_tenant_evidence(client):
    isolation = {"X-Tenant-ID": "tenant-isolation", "X-User-ID": "assessor-isolation"}
    template = next(
        item for item in _items(client, "/api/v1/templates", isolation) if item["key"] == "project-completeness"
    )
    workspace = client.post(
        "/api/v1/workspaces",
        headers=isolation,
        json={
            "name": "Isolation evidence check",
            "purpose": "Verify overlapping identifiers remain tenant scoped",
            "template_version_id": template["id"],
            "member_user_ids": ["assessor-isolation"],
        },
    )
    assert workspace.status_code == 201, workspace.text
    source_ids = [source["id"] for source in _items(client, "/api/v1/sources", isolation)]
    revision_ids = [
        revision["id"]
        for source_id in source_ids
        for revision in _items(client, f"/api/v1/sources/{source_id}/revisions", isolation)
    ]
    baseline = client.post(
        f"/api/v1/workspaces/{workspace.json()['id']}/baselines",
        headers=isolation,
        json={"revision_ids": revision_ids},
    )
    assert baseline.status_code == 201, baseline.text
    response = client.post(
        "/api/v1/investigations",
        headers=isolation,
        json={
            "workspace_id": workspace.json()["id"],
            "question": "INST-007 LOT-POLY-042 Coating SOP Avery Chen catheter surface assay",
        },
    )
    assert response.status_code == 201, response.text
    payload = response.json()
    # A live model may safely abstain (including when grounding validation rejects
    # its output). Otherwise, every surfaced citation must remain tenant-scoped.
    if payload["citations"]:
        assert all(citation["tenant_id"] == "tenant-isolation" for citation in payload["citations"])
        assert all(str(citation["source_key"]).startswith("isolation-") for citation in payload["citations"])
    else:
        assert payload["answer"].startswith("Unsupported:")
        assert payload["retrieval_trace"]["unsupported"] is True
    assert "tenant-demo" not in json.dumps(payload)


def test_seeded_assessment_inputs_pin_published_templates_and_exact_revisions(client):
    with SessionLocal() as db:
        for case in CASES["workspaces"]:
            workspace = db.scalar(select(Workspace).where(Workspace.name == case["name"]))
            baseline = db.get(Baseline, workspace.current_baseline_id)
            template = db.get(TemplateVersion, workspace.template_version_id)
            run = db.scalar(select(AssessmentRun).where(AssessmentRun.workspace_id == workspace.id))
            result = db.scalar(
                select(AssessmentResult).where(
                    AssessmentResult.run_id == run.id, AssessmentResult.rule_id == case["expected_rule"]
                )
            )
            source_keys = set(
                db.scalars(
                    select(Source.stable_key)
                    .join(SourceRevision, SourceRevision.source_id == Source.id)
                    .where(SourceRevision.id.in_(baseline.revision_ids))
                )
            )
            assert template.key == case["template"] and template.state == "published"
            assert source_keys == set(case["artifact_ids"])
            assert result.status == case["expected_status"]


def test_pre_corpus_display_seed_is_retained_but_excluded_from_current_views(client):
    with SessionLocal() as db:
        db.add(
            Source(
                tenant_id="tenant-demo",
                title="shared-equipment.csv",
                stable_key="shared-equipment-ledger",
                content_hash="0" * 64,
            )
        )
        db.add(
            Workspace(
                tenant_id="tenant-demo",
                name="Shared equipment readiness",
                purpose="Legacy display seed",
                status="archived",
                member_user_ids=["assessor-demo"],
            )
        )
        db.commit()

    assert all(
        source["stable_key"] != "shared-equipment-ledger" for source in _items(client, "/api/v1/sources", DEMO_HEADERS)
    )
    assert all(
        workspace["name"] != "Shared equipment readiness"
        for workspace in _items(client, "/api/v1/workspaces", DEMO_HEADERS)
    )
