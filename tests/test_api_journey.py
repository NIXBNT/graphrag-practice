import io
import json
import zipfile
from pathlib import Path

from sqlalchemy import select

from governed_evidence.config import get_settings
from governed_evidence.database import SessionLocal
from governed_evidence.models import Source, TemplateVersion


def upload_csv(client, steward_headers, content=b"record,sample,result,report\n1,S-001,pass,approved\n"):
    return client.post(
        "/api/v1/sources/upload",
        headers={**steward_headers, "Idempotency-Key": "upload-1"},
        files={"file": ("results.csv", content, "text/csv")},
        data={"stable_source_key": "results-ledger"},
    )


def make_workspace_and_baseline(client, assessor_headers, revision_id, members=None):
    template = next(
        item
        for item in client.get("/api/v1/templates", headers=assessor_headers).json()["items"]
        if item["key"] == "project-completeness"
    )
    workspace = client.post(
        "/api/v1/workspaces",
        headers=assessor_headers,
        json={
            "name": "Catheter evidence completeness",
            "purpose": "Verify mock materials R&D evidence",
            "template_version_id": template["id"],
            "member_user_ids": members or ["assessor-demo", "approver-demo"],
        },
    ).json()
    baseline = client.post(
        f"/api/v1/workspaces/{workspace['id']}/baselines",
        headers=assessor_headers,
        json={"revision_ids": [revision_id]},
    ).json()
    return workspace, baseline


def test_complete_governed_evidence_journey(client, steward_headers, assessor_headers):
    health = client.get("/healthz")
    assert health.json() == {"status": "ok"}
    assert "X-Correlation-ID" in health.headers

    uploaded = upload_csv(client, steward_headers)
    assert uploaded.status_code == 202, uploaded.text
    upload = uploaded.json()
    assert upload["job"]["status"] == "completed"

    replay = upload_csv(client, steward_headers)
    assert replay.json()["idempotent_replay"] is True
    assert replay.json()["revision_id"] == upload["revision_id"]

    workspace, baseline = make_workspace_and_baseline(client, assessor_headers, upload["revision_id"])
    assert baseline["claim_ids"]

    run = client.post(
        f"/api/v1/workspaces/{workspace['id']}/assessment-runs",
        headers={**assessor_headers, "Idempotency-Key": "assessment-1"},
    )
    assert run.status_code == 202, run.text
    results = client.get(f"/api/v1/assessment-runs/{run.json()['id']}/results", headers=assessor_headers).json()[
        "items"
    ]
    assert [result["status"] for result in results] == ["satisfied"]
    assert results[0]["evidence_claim_ids"]

    investigation = client.post(
        "/api/v1/investigations",
        headers=assessor_headers,
        json={"workspace_id": workspace["id"], "question": "What sample result and report evidence exists?"},
    )
    assert investigation.status_code == 201, investigation.text
    citation = investigation.json()["citations"][0]
    assert citation["validation_status"] == "valid"
    original = client.get(f"/api/v1/revisions/{citation['revision_id']}/original", headers=assessor_headers)
    assert original.status_code == 200
    assert original.content == b"record,sample,result,report\n1,S-001,pass,approved\n"
    assert original.headers["content-type"].startswith("text/csv")
    assert "inline" in original.headers["content-disposition"]
    assert "results.csv" in original.headers["content-disposition"]
    assert (
        client.post("/api/v1/citations/validate", headers=assessor_headers, json=citation).json()["validation_status"]
        == "valid"
    )
    tampered = citation | {"cited_content_hash": "0" * 64}
    assert (
        client.post("/api/v1/citations/validate", headers=assessor_headers, json=tampered).json()["validation_status"]
        == "invalid"
    )

    report = client.post(
        "/api/v1/reports",
        headers={**assessor_headers, "Idempotency-Key": "report-1"},
        json={"workspace_id": workspace["id"], "title": "Completeness assessment", "summary": "Mock evidence summary"},
    )
    assert report.status_code == 201, report.text
    approver = {"X-Tenant-ID": "tenant-demo", "X-User-ID": "approver-demo"}
    approval = client.post(
        f"/api/v1/reports/{report.json()['id']}/approve", headers=approver, json={"comment": "Approved internally"}
    )
    assert approval.status_code == 200
    pdf = client.get(f"/api/v1/reports/{report.json()['id']}/download", headers=approver)
    assert pdf.content.startswith(b"%PDF")
    pack = client.get(f"/api/v1/reports/{report.json()['id']}/evidence-pack", headers=approver)
    with zipfile.ZipFile(io.BytesIO(pack.content)) as archive:
        assert {"manifest.json", "assessment-results.json", "report.pdf"}.issubset(archive.namelist())
        assert any(name.startswith("sources/") for name in archive.namelist())
        manifest = json.loads(archive.read("manifest.json"))
        assert manifest["report_sha256"] == report.json()["output_hash"]


def test_tenant_and_persona_isolation(client, steward_headers, assessor_headers):
    upload = upload_csv(client, steward_headers).json()
    workspace, _ = make_workspace_and_baseline(
        client, assessor_headers, upload["revision_id"], ["assessor-demo", "viewer-demo"]
    )
    isolation = {"X-Tenant-ID": "tenant-isolation", "X-User-ID": "assessor-isolation"}
    isolation_sources = client.get("/api/v1/sources", headers=isolation).json()["items"]
    assert isolation_sources
    assert all(source["tenant_id"] == "tenant-isolation" for source in isolation_sources)
    assert client.get(f"/api/v1/sources/{upload['source']['id']}", headers=isolation).status_code == 404
    assert client.get(f"/api/v1/revisions/{upload['revision_id']}/original", headers=isolation).status_code == 404
    assert all(
        item["tenant_id"] == "tenant-isolation"
        for item in client.get("/api/v1/search?q=S-001", headers=isolation).json()["items"]
    )

    viewer = {"X-Tenant-ID": "tenant-demo", "X-User-ID": "viewer-demo"}
    denied = client.post(
        "/api/v1/sources/upload",
        headers={**viewer, "Idempotency-Key": "denied"},
        files={"file": ("x.csv", b"id\n1\n", "text/csv")},
    )
    assert denied.status_code == 403
    investigation = client.post(
        "/api/v1/investigations",
        headers=viewer,
        json={"workspace_id": workspace["id"], "question": "What sample result exists?"},
    )
    assert investigation.status_code == 201
    assert investigation.json()["requester_id"] == "viewer-demo"


def test_filename_similarity_does_not_create_lineage(client, steward_headers):
    first = upload_csv(client, steward_headers).json()
    second = client.post(
        "/api/v1/sources/upload",
        headers={**steward_headers, "Idempotency-Key": "upload-2"},
        files={"file": ("results.csv", b"record,value\n2,different\n", "text/csv")},
    ).json()
    assert first["source"]["id"] != second["source"]["id"]

    changed = client.post(
        "/api/v1/sources/upload",
        headers={**steward_headers, "Idempotency-Key": "upload-3"},
        files={"file": ("renamed.csv", b"record,sample,result\n2,S-002,pass\n", "text/csv")},
        data={"stable_source_key": "results-ledger"},
    ).json()
    assert changed["source"]["id"] == first["source"]["id"]
    revisions = client.get(f"/api/v1/sources/{first['source']['id']}/revisions", headers=steward_headers).json()[
        "items"
    ]
    assert [revision["version"] for revision in revisions] == [1, 2]


def test_reupload_of_historical_revision_resolves_without_duplicate(client, steward_headers):
    original = upload_csv(client, steward_headers).json()
    changed = client.post(
        "/api/v1/sources/upload",
        headers={**steward_headers, "Idempotency-Key": "upload-changed"},
        files={"file": ("results.csv", b"record,sample,result\n2,S-002,pass\n", "text/csv")},
        data={"stable_source_key": "results-ledger"},
    ).json()
    replay = client.post(
        "/api/v1/sources/upload",
        headers={**steward_headers, "Idempotency-Key": "upload-original-again"},
        files={"file": ("results.csv", b"record,sample,result,report\n1,S-001,pass,approved\n", "text/csv")},
        data={"stable_source_key": "results-ledger"},
    )
    assert replay.status_code == 202, replay.text
    assert replay.json()["revision_id"] == original["revision_id"]
    assert replay.json()["source"]["active_revision_id"] == changed["revision_id"]


def test_idempotency_keys_cannot_be_reused_for_other_commands(client, steward_headers, assessor_headers):
    uploaded = upload_csv(client, steward_headers)
    conflict = client.post(
        "/api/v1/sources/upload",
        headers={**steward_headers, "Idempotency-Key": "upload-1"},
        files={"file": ("other.csv", b"id\n2\n", "text/csv")},
    )
    assert conflict.status_code == 409

    first_workspace, _ = make_workspace_and_baseline(client, assessor_headers, uploaded.json()["revision_id"])
    second_workspace, _ = make_workspace_and_baseline(client, assessor_headers, uploaded.json()["revision_id"])
    first_run = client.post(
        f"/api/v1/workspaces/{first_workspace['id']}/assessment-runs",
        headers={**assessor_headers, "Idempotency-Key": "shared-assessment-key"},
    )
    assert first_run.status_code == 202
    second_run = client.post(
        f"/api/v1/workspaces/{second_workspace['id']}/assessment-runs",
        headers={**assessor_headers, "Idempotency-Key": "shared-assessment-key"},
    )
    assert second_run.status_code == 409

    first_report = client.post(
        "/api/v1/reports",
        headers={**assessor_headers, "Idempotency-Key": "shared-report-key"},
        json={"workspace_id": first_workspace["id"], "title": "First", "summary": "First summary"},
    )
    assert first_report.status_code == 201
    changed_report = client.post(
        "/api/v1/reports",
        headers={**assessor_headers, "Idempotency-Key": "shared-report-key"},
        json={"workspace_id": second_workspace["id"], "title": "Second", "summary": "Second summary"},
    )
    assert changed_report.status_code == 409


def test_cross_tenant_template_and_newly_restricted_evidence_fail_closed(client, steward_headers, assessor_headers):
    uploaded = upload_csv(client, steward_headers).json()
    with SessionLocal() as db:
        foreign_template = TemplateVersion(
            tenant_id="tenant-isolation",
            key="foreign-template",
            name="Foreign tenant template",
            rule_ids=["source_fact"],
        )
        db.add(foreign_template)
        db.commit()
        foreign_template_id = foreign_template.id
    denied_workspace = client.post(
        "/api/v1/workspaces",
        headers=assessor_headers,
        json={
            "name": "Should be denied",
            "purpose": "Cross-tenant template",
            "template_version_id": foreign_template_id,
        },
    )
    assert denied_workspace.status_code == 422

    workspace, _ = make_workspace_and_baseline(client, assessor_headers, uploaded["revision_id"])
    with SessionLocal() as db:
        source = db.scalar(select(Source).where(Source.id == uploaded["source"]["id"]))
        source.allowed_users = ["steward-demo"]
        db.commit()
    admin = {"X-Tenant-ID": "tenant-demo", "X-User-ID": "admin-demo"}
    restricted_duplicate = client.post(
        "/api/v1/sources/upload",
        headers={**admin, "Idempotency-Key": "restricted-duplicate"},
        files={
            "file": (
                "results.csv",
                b"record,sample,result,report\n1,S-001,pass,approved\n",
                "text/csv",
            )
        },
        data={"stable_source_key": "results-ledger"},
    )
    assert restricted_duplicate.status_code == 403
    restricted_revision = client.post(
        "/api/v1/sources/upload",
        headers={**admin, "Idempotency-Key": "restricted-revision"},
        files={"file": ("results.csv", b"record,value\n2,changed\n", "text/csv")},
        data={"stable_source_key": "results-ledger"},
    )
    assert restricted_revision.status_code == 403
    investigation = client.post(
        "/api/v1/investigations",
        headers=assessor_headers,
        json={"workspace_id": workspace["id"], "question": "What sample result exists?"},
    )
    assert investigation.status_code == 201
    assert investigation.json()["answer"].startswith("Unsupported:")
    assert investigation.json()["retrieval_trace"]["candidate_claim_ids"] == []


def test_citation_validation_rejects_malformed_and_wrong_parser_version(client, steward_headers, assessor_headers):
    uploaded = upload_csv(client, steward_headers).json()
    workspace, _ = make_workspace_and_baseline(client, assessor_headers, uploaded["revision_id"])
    citation = client.post(
        "/api/v1/investigations",
        headers=assessor_headers,
        json={"workspace_id": workspace["id"], "question": "What sample result exists?"},
    ).json()["citations"][0]
    malformed = citation | {"parse_artifact_id": ["not", "an", "id"]}
    assert client.post("/api/v1/citations/validate", headers=assessor_headers, json=malformed).json() == {
        "validation_status": "invalid"
    }
    wrong_parser = citation | {"parser_version": "untrusted-parser"}
    assert client.post("/api/v1/citations/validate", headers=assessor_headers, json=wrong_parser).json() == {
        "validation_status": "invalid"
    }


def test_admin_reset_archives_history_and_projection_reconcile_is_audited(
    client, assessor_headers, monkeypatch, tmp_path
):
    monkeypatch.setattr(get_settings(), "object_store_path", str(tmp_path))
    global_headers = {"X-User-ID": "operator-demo", "X-Global-Admin": "true"}
    context = client.post(
        "/api/v1/admin/contexts",
        headers=global_headers,
        json={"tenant_id": "tenant-demo", "reason": "Exercise governed reset and projection recovery"},
    )
    assert context.status_code == 201, context.text
    admin_headers = {
        **global_headers,
        "X-Tenant-ID": "tenant-demo",
        "X-Admin-Context": context.json()["context_token"],
    }
    viewer = {"X-Tenant-ID": "tenant-demo", "X-User-ID": "viewer-demo"}
    assert (
        client.post(
            "/api/v1/admin/projections/reconcile",
            headers={**viewer, "Idempotency-Key": "projection-denied"},
        ).status_code
        == 403
    )
    projection = client.post(
        "/api/v1/admin/projections/reconcile",
        headers={**admin_headers, "Idempotency-Key": "projection-1"},
    )
    assert projection.status_code == 202
    assert projection.json()["result"]["status"] == "consistent"
    assert projection.json()["result"]["projection_checkpoint"]

    before_generation = client.get("/api/v1/bootstrap", headers=assessor_headers).json()["environment_generation_id"]
    reset = client.post(
        "/api/v1/admin/environment-reset",
        headers={**admin_headers, "Idempotency-Key": "reset-1"},
        json={"confirmation": "RESET MOCK ENVIRONMENT"},
    )
    assert reset.status_code == 202, reset.text
    result = reset.json()["result"]
    assert reset.json()["status"] == "completed"
    assert result["archived_generation_id"] == before_generation
    assert result["environment_generation_id"] != before_generation
    archive = Path(result["archive_uri"])
    assert archive.exists()
    archive_payload = json.loads(archive.read_text())
    assert archive_payload["environment_generation_id"] == before_generation
    assert archive_payload["audit_events"]
    assert archive_payload["jobs"]

    replay = client.post(
        "/api/v1/admin/environment-reset",
        headers={**admin_headers, "Idempotency-Key": "reset-1"},
        json={"confirmation": "RESET MOCK ENVIRONMENT"},
    )
    assert replay.status_code == 202
    assert replay.json()["id"] == reset.json()["id"]
