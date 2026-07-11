from dataclasses import dataclass

import jwt
from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from governed_evidence.config import get_settings
from governed_evidence.database import get_db
from governed_evidence.models import Membership

VIEW_EVIDENCE = "evidence:view"
UPLOAD_EVIDENCE = "evidence:upload"
MANAGE_WORKSPACE = "workspace:manage"
RUN_ASSESSMENT = "assessment:run"
INVESTIGATE = "investigation:create"
GENERATE_REPORT = "report:generate"
APPROVE_REPORT = "report:approve"
VIEW_AUDIT = "audit:view"
ADMIN = "tenant:admin"
ALL_CAPABILITIES = {
    VIEW_EVIDENCE,
    UPLOAD_EVIDENCE,
    MANAGE_WORKSPACE,
    RUN_ASSESSMENT,
    INVESTIGATE,
    GENERATE_REPORT,
    APPROVE_REPORT,
    VIEW_AUDIT,
    ADMIN,
}


def _validate_cognito(token: str) -> dict[str, object]:
    settings = get_settings()
    issuer = f"https://cognito-idp.{settings.aws_region}.amazonaws.com/{settings.cognito_user_pool_id}"
    key_client = jwt.PyJWKClient(f"{issuer}/.well-known/jwks.json")
    signing_key = key_client.get_signing_key_from_jwt(token)
    claims = jwt.decode(
        token,
        signing_key.key,
        algorithms=["RS256"],
        audience=settings.cognito_client_id,
        issuer=issuer,
        options={"require": ["exp", "iss", "sub"]},
    )
    if claims.get("token_use") != "id":
        raise jwt.InvalidTokenError("Only Cognito ID tokens are accepted")
    return claims


@dataclass(frozen=True)
class Principal:
    tenant_id: str
    user_id: str
    capabilities: frozenset[str]


def current_principal(
    request: Request,
    db: Session = Depends(get_db),
    x_tenant_id: str | None = Header(default=None),
    x_user_id: str | None = Header(default=None),
    x_capabilities: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
) -> Principal:
    settings = get_settings()
    claims: dict[str, object] = {}
    if settings.app_profile == "aws":
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Bearer authentication required")
        try:
            claims = _validate_cognito(authorization.removeprefix("Bearer "))
        except jwt.PyJWTError as exc:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid bearer token") from exc
    tenant_id = x_tenant_id or ("tenant-demo" if settings.local_auth_enabled else None)
    user_id = x_user_id or ("assessor-demo" if settings.local_auth_enabled else None)
    if settings.app_profile == "aws":
        # Cognito ``sub`` is the durable identity fallback.  The signed POC-only
        # app_user_id claim maps provisioned Cognito users to the seeded domain
        # identities used by the mock corpus.
        user_id = str(claims.get("custom:app_user_id") or claims["sub"])
        claimed_tenant = claims.get("custom:tenant_id")
        if claimed_tenant and str(claimed_tenant) != tenant_id:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Tenant context does not match token")
    if not tenant_id or not user_id:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Tenant and user context required")
    membership = db.scalar(
        select(Membership).where(
            Membership.tenant_id == tenant_id,
            Membership.user_id == user_id,
            Membership.active.is_(True),
        )
    )
    if membership:
        capabilities = frozenset(membership.capabilities)
    elif settings.local_auth_enabled and x_capabilities:
        capabilities = frozenset(part.strip() for part in x_capabilities.split(",") if part.strip())
    else:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No active tenant membership")
    principal = Principal(tenant_id, user_id, capabilities)
    request.state.principal = principal
    return principal


def require(*capabilities: str):
    def dependency(principal: Principal = Depends(current_principal)) -> Principal:
        if not set(capabilities).issubset(principal.capabilities):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Required capability is not granted")
        return principal

    return dependency


def assert_tenant(resource_tenant_id: str, principal: Principal) -> None:
    if resource_tenant_id != principal.tenant_id:
        # Fail closed without disclosing whether the resource exists in another tenant.
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Resource not found")
