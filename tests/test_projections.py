from sqlalchemy import delete, select

from governed_evidence.auth import UPLOAD_EVIDENCE, VIEW_EVIDENCE
from governed_evidence.database import SessionLocal
from governed_evidence.models import (
    LedgerCheckpoint,
    Membership,
    MembershipSite,
    ProjectionGeneration,
    ProjectionVector,
)
from governed_evidence.projections import projection_health, rebuild_projection


def _upload_site_evidence(client, text: bytes = b"record,sample,result\n1,SITE-A-UNIQUE,pass\n"):
    response = client.post(
        "/api/v1/sources/upload",
        headers={
            "X-Tenant-ID": "tenant-demo",
            "X-User-ID": "steward-demo",
            "Idempotency-Key": "site-a-projection-upload",
        },
        files={"file": ("site-a.csv", text, "text/csv")},
        data={"stable_source_key": "site-a-projection-source", "site_id": "site-demo-a"},
    )
    assert response.status_code == 202, response.text
    return response.json()


def test_semantic_projection_records_generation_configuration_and_enforces_tenant_and_site(client):
    upload = _upload_site_evidence(client)
    with SessionLocal() as db:
        generation = db.scalar(
            select(ProjectionGeneration).where(
                ProjectionGeneration.tenant_id == "tenant-demo", ProjectionGeneration.status == "active"
            )
        )
        assert generation and generation.ledger_version > 0
        vectors = list(db.scalars(select(ProjectionVector).where(ProjectionVector.generation_id == generation.id)))
        assert vectors
        assert all(
            vector.provider == "deterministic-local"
            and vector.model_id == generation.embedding_model_id
            and vector.dimensions == len(vector.embedding) == generation.dimensions
            and vector.normalisation_version == "l2-v1"
            and vector.chunking_version == "claim-text-v1"
            and len(vector.content_hash) == 64
            for vector in vectors
        )
        db.add(
            Membership(
                tenant_id="tenant-demo",
                user_id="site-b-viewer",
                display_name="Site B viewer",
                capabilities=[VIEW_EVIDENCE],
            )
        )
        db.add(MembershipSite(tenant_id="tenant-demo", user_id="site-b-viewer", site_id="site-demo-b"))
        db.add(
            Membership(
                tenant_id="tenant-demo",
                user_id="site-b-steward",
                display_name="Site B steward",
                capabilities=[VIEW_EVIDENCE, UPLOAD_EVIDENCE],
            )
        )
        db.add(MembershipSite(tenant_id="tenant-demo", user_id="site-b-steward", site_id="site-demo-b"))
        db.commit()

    steward_results = client.get(
        "/api/v1/search?q=SITE-A-UNIQUE",
        headers={"X-Tenant-ID": "tenant-demo", "X-User-ID": "steward-demo"},
    )
    assert steward_results.status_code == 200, steward_results.text
    assert any(item["revision_id"] == upload["revision_id"] for item in steward_results.json()["items"])
    checkpoint = steward_results.json()["projection_checkpoint"]
    assert checkpoint["generation_id"] == generation.id
    assert checkpoint["embedding_model_id"] == generation.embedding_model_id

    site_b_results = client.get(
        "/api/v1/search?q=SITE-A-UNIQUE",
        headers={"X-Tenant-ID": "tenant-demo", "X-User-ID": "site-b-viewer"},
    )
    assert site_b_results.status_code == 200
    assert all(item["revision_id"] != upload["revision_id"] for item in site_b_results.json()["items"])
    denied_upload = client.post(
        "/api/v1/sources/upload",
        headers={
            "X-Tenant-ID": "tenant-demo",
            "X-User-ID": "site-b-steward",
            "Idempotency-Key": "site-a-denied-upload",
        },
        files={"file": ("denied.csv", b"id,value\n1,denied\n", "text/csv")},
        data={"site_id": "site-demo-a"},
    )
    assert denied_upload.status_code == 403

    isolation_results = client.get(
        "/api/v1/search?q=SITE-A-UNIQUE",
        headers={"X-Tenant-ID": "tenant-isolation", "X-User-ID": "assessor-isolation"},
    )
    assert isolation_results.status_code == 200
    assert all(item["tenant_id"] == "tenant-isolation" for item in isolation_results.json()["items"])


def test_graph_traversal_is_bounded_evidence_grounded_and_site_filtered(client):
    upload = _upload_site_evidence(client)
    steward = {"X-Tenant-ID": "tenant-demo", "X-User-ID": "steward-demo"}
    graph = client.get(
        "/api/v1/graph/neighbourhood",
        headers=steward,
        params={"start_type": "source", "start_id": upload["source"]["id"], "hops": 2, "direction": "out"},
    )
    assert graph.status_code == 200, graph.text
    payload = graph.json()
    assert {node["type"] for node in payload["nodes"]} == {"source", "revision", "claim"}
    assert {edge["relationship_type"] for edge in payload["edges"]} == {"HAS_REVISION", "HAS_CLAIM"}
    assert all(node["resource_id"] != "assessor-isolation" for node in payload["nodes"])
    assert (
        client.get(
            "/api/v1/graph/neighbourhood",
            headers=steward,
            params={"start_type": "source", "start_id": upload["source"]["id"], "hops": 4},
        ).status_code
        == 422
    )

    with SessionLocal() as db:
        db.add(
            Membership(
                tenant_id="tenant-demo",
                user_id="graph-site-b-viewer",
                display_name="Graph Site B viewer",
                capabilities=[VIEW_EVIDENCE],
            )
        )
        db.add(MembershipSite(tenant_id="tenant-demo", user_id="graph-site-b-viewer", site_id="site-demo-b"))
        db.commit()
    denied = client.get(
        "/api/v1/graph/neighbourhood",
        headers={"X-Tenant-ID": "tenant-demo", "X-User-ID": "graph-site-b-viewer"},
        params={"start_type": "source", "start_id": upload["source"]["id"], "hops": 2},
    )
    assert denied.status_code == 404


def test_projection_lag_and_corruption_fail_closed_then_rebuild_idempotently(client):
    _upload_site_evidence(client)
    headers = {"X-Tenant-ID": "tenant-demo", "X-User-ID": "steward-demo"}
    with SessionLocal() as db:
        checkpoint = db.get(LedgerCheckpoint, "tenant-demo")
        checkpoint.version += 1
        db.commit()
    stale = client.get("/api/v1/search?q=SITE-A-UNIQUE", headers=headers)
    assert stale.status_code == 409
    assert "projection_unavailable" in stale.text

    with SessionLocal() as db:
        first, rebuilt = rebuild_projection(db, "tenant-demo")
        assert rebuilt is True
        db.commit()
        same, rebuilt = rebuild_projection(db, "tenant-demo")
        assert same.id == first.id and rebuilt is False
        vector_id = db.scalar(select(ProjectionVector.id).where(ProjectionVector.generation_id == first.id).limit(1))
        db.execute(delete(ProjectionVector).where(ProjectionVector.id == vector_id))
        db.commit()
        assert projection_health(db, "tenant-demo")["status"] == "corrupt"
    corrupt = client.get("/api/v1/search?q=SITE-A-UNIQUE", headers=headers)
    assert corrupt.status_code == 409

    with SessionLocal() as db:
        repaired, rebuilt = rebuild_projection(db, "tenant-demo")
        assert rebuilt is True and repaired.id != first.id
        db.commit()
        assert projection_health(db, "tenant-demo")["status"] == "consistent"
        promoted, rebuilt = rebuild_projection(db, "tenant-demo", "deterministic-hash-embedding-v2", force=True)
        assert rebuilt is True and promoted.id != repaired.id
        assert promoted.embedding_model_id == "deterministic-hash-embedding-v2"
        assert repaired.status == "retired"
        db.commit()
    assert client.get("/api/v1/search?q=SITE-A-UNIQUE", headers=headers).status_code == 200
