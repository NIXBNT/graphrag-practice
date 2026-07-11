from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import Request
from sqlalchemy import select

from governed_evidence import auth
from governed_evidence.config import Settings
from governed_evidence.database import SessionLocal
from governed_evidence.models import Membership


def test_aws_profile_rejects_local_auth_and_missing_cognito_configuration():
    with pytest.raises(ValueError, match="LOCAL_AUTH_ENABLED"):
        Settings(app_profile="aws", local_auth_enabled=True)
    with pytest.raises(ValueError, match="COGNITO_USER_POOL_ID"):
        Settings(app_profile="aws", local_auth_enabled=False)
    with pytest.raises(ValueError, match="EAGER_JOBS"):
        Settings(
            app_profile="aws",
            local_auth_enabled=False,
            cognito_user_pool_id="pool",
            cognito_client_id="client",
        )
    with pytest.raises(ValueError, match="S3_BUCKET"):
        Settings(
            app_profile="aws",
            local_auth_enabled=False,
            eager_jobs=False,
            cognito_user_pool_id="pool",
            cognito_client_id="client",
        )
    settings = Settings(
        app_profile="aws",
        local_auth_enabled=False,
        eager_jobs=False,
        cognito_user_pool_id="pool",
        cognito_client_id="client",
        s3_bucket="artifacts",
        sqs_queue_url="https://sqs.ap-southeast-2.amazonaws.com/123/jobs",
        admin_context_signing_secret="test-only-explicit-admin-context-secret",
    )
    assert settings.app_profile == "aws"
    with pytest.raises(ValueError, match="Input should be 'local' or 'aws'"):
        Settings(app_profile="production")


def test_cognito_validator_verifies_signature_issuer_audience_and_token_use(monkeypatch):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    issuer = "https://cognito-idp.ap-southeast-2.amazonaws.com/pool-123"
    settings = SimpleNamespace(
        aws_region="ap-southeast-2",
        cognito_user_pool_id="pool-123",
        cognito_client_id="client-123",
    )

    class FakeJwkClient:
        def __init__(self, url):
            assert url == f"{issuer}/.well-known/jwks.json"

        def get_signing_key_from_jwt(self, _token):
            return SimpleNamespace(key=public_key)

    monkeypatch.setattr(auth, "get_settings", lambda: settings)
    monkeypatch.setattr(jwt, "PyJWKClient", FakeJwkClient)
    claims = {
        "sub": "user-123",
        "iss": issuer,
        "aud": "client-123",
        "token_use": "id",
        "exp": datetime.now(UTC) + timedelta(minutes=5),
    }
    token = jwt.encode(claims, private_key, algorithm="RS256")
    assert auth._validate_cognito(token)["sub"] == "user-123"

    wrong_audience = jwt.encode(claims | {"aud": "other-client"}, private_key, algorithm="RS256")
    with pytest.raises(jwt.InvalidAudienceError):
        auth._validate_cognito(wrong_audience)


def test_signed_cognito_app_user_id_maps_to_domain_membership(monkeypatch, client):
    settings = SimpleNamespace(app_profile="aws", local_auth_enabled=False)
    monkeypatch.setattr(auth, "get_settings", lambda: settings)
    monkeypatch.setattr(
        auth,
        "_validate_cognito",
        lambda _token: {
            "sub": "cognito-generated-sub",
            "custom:app_user_id": "assessor-demo",
            "custom:tenant_id": "tenant-demo",
        },
    )
    request = Request({"type": "http", "headers": []})
    with SessionLocal() as db:
        assert db.scalar(
            select(Membership).where(Membership.tenant_id == "tenant-demo", Membership.user_id == "assessor-demo")
        )
        identity = auth.authenticated_identity(request, authorization="Bearer signed-token")
        principal = auth.current_principal(request, db, identity=identity, x_tenant_id="tenant-demo")
    assert principal.user_id == "assessor-demo"


def test_only_signed_cognito_claim_establishes_global_admin_in_aws(monkeypatch):
    settings = SimpleNamespace(app_profile="aws", local_auth_enabled=False)
    monkeypatch.setattr(auth, "get_settings", lambda: settings)
    request = Request({"type": "http", "headers": []})
    monkeypatch.setattr(
        auth,
        "_validate_cognito",
        lambda _token: {"sub": "operator", "custom:global_admin": "true"},
    )
    identity = auth.authenticated_identity(
        request,
        x_global_admin="false",
        authorization="Bearer signed-token",
    )
    assert identity.is_global_admin is True

    monkeypatch.setattr(
        auth,
        "_validate_cognito",
        lambda _token: {"sub": "tenant-admin", "custom:global_admin": "false"},
    )
    ordinary = auth.authenticated_identity(
        request,
        x_global_admin="true",
        authorization="Bearer signed-token",
    )
    assert ordinary.is_global_admin is False


def test_openapi_exposes_only_health_outside_v1(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert "/healthz" in paths and "/readyz" in paths
    assert all(path in {"/healthz", "/readyz"} or path.startswith("/api/v1/") for path in paths)
