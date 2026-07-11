from sqlalchemy import select

from governed_evidence.database import SessionLocal
from governed_evidence.models import AuditEvent

GLOBAL_HEADERS = {"X-User-ID": "operator-demo", "X-Global-Admin": "true"}
TENANT_ADMIN_HEADERS = {"X-Tenant-ID": "tenant-demo", "X-User-ID": "admin-demo"}


def enter_context(client, tenant_id="tenant-demo", reason="Investigate incident INC-1042", previous=None):
    headers = dict(GLOBAL_HEADERS)
    if previous:
        headers["X-Admin-Context"] = previous
    response = client.post(
        "/api/v1/admin/contexts",
        headers=headers,
        json={"tenant_id": tenant_id, "reason": reason},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_tenant_admin_is_not_global_admin_and_global_admin_has_no_implicit_tenant_data(client):
    assert client.get("/api/v1/admin/contexts/tenants", headers=TENANT_ADMIN_HEADERS).status_code == 403
    assert (
        client.post(
            "/api/v1/admin/contexts",
            headers=TENANT_ADMIN_HEADERS,
            json={"tenant_id": "tenant-demo", "reason": "Tenant role must not bypass"},
        ).status_code
        == 403
    )
    no_context = client.get(
        "/api/v1/sources",
        headers={**GLOBAL_HEADERS, "X-Tenant-ID": "tenant-demo"},
    )
    assert no_context.status_code == 403
    assert "explicitly enter" in no_context.json()["error"]["message"]
    assert (
        client.post(
            "/api/v1/admin/contexts",
            headers=GLOBAL_HEADERS,
            json={"tenant_id": "tenant-demo", "reason": "short"},
        ).status_code
        == 422
    )


def test_global_admin_enter_switch_bypass_and_exit_are_audited_and_revoked(client):
    tenants = client.get("/api/v1/admin/contexts/tenants", headers=GLOBAL_HEADERS)
    assert tenants.status_code == 200
    assert {tenant["id"] for tenant in tenants.json()} == {"tenant-demo", "tenant-isolation"}

    first = enter_context(client)
    first_headers = {
        **GLOBAL_HEADERS,
        "X-Tenant-ID": "tenant-demo",
        "X-Admin-Context": first["context_token"],
    }
    demo_sources = client.get("/api/v1/sources", headers=first_headers)
    assert demo_sources.status_code == 200
    assert demo_sources.json()["items"]
    assert {source["tenant_id"] for source in demo_sources.json()["items"]} == {"tenant-demo"}

    second = enter_context(
        client,
        tenant_id="tenant-isolation",
        reason="Compare isolation controls for ACC-011",
        previous=first["context_token"],
    )
    assert client.get("/api/v1/sources", headers=first_headers).status_code == 401
    second_headers = {
        **GLOBAL_HEADERS,
        "X-Tenant-ID": "tenant-isolation",
        "X-Admin-Context": second["context_token"],
    }
    isolation_sources = client.get("/api/v1/sources", headers=second_headers)
    assert isolation_sources.status_code == 200
    assert {source["tenant_id"] for source in isolation_sources.json()["items"]} == {"tenant-isolation"}

    exited = client.post("/api/v1/admin/contexts/exit", headers=second_headers)
    assert exited.status_code == 204
    assert client.get("/api/v1/sources", headers=second_headers).status_code == 401

    with SessionLocal() as db:
        events = list(
            db.scalars(
                select(AuditEvent).where(
                    AuditEvent.actor_id == "operator-demo",
                    AuditEvent.action.in_(
                        ["admin.context.enter", "admin.context.switch", "admin.bypass.request", "admin.context.exit"]
                    ),
                )
            )
        )
    actions = [event.action for event in events]
    assert actions.count("admin.context.enter") == 2
    assert "admin.context.switch" in actions
    assert actions.count("admin.bypass.request") >= 2
    assert "admin.context.exit" in actions
    bypass = next(event for event in events if event.action == "admin.bypass.request")
    assert bypass.context["reason"] == "Investigate incident INC-1042"
    assert bypass.context["target_tenant_id"] == bypass.tenant_id
    assert bypass.correlation_id
