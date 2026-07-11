from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from governed_evidence.config import get_settings
from governed_evidence.database import get_db
from governed_evidence.models import AuditEvent, Membership, MembershipSite, Tenant

VIEW_EVIDENCE = "evidence:view"
UPLOAD_EVIDENCE = "evidence:upload"
MANAGE_WORKSPACE = "workspace:manage"
RUN_ASSESSMENT = "assessment:run"
INVESTIGATE = "investigation:create"
GENERATE_REPORT = "report:generate"
APPROVE_REPORT = "report:approve"
VIEW_AUDIT = "audit:view"
TENANT_ADMIN = "tenant:admin"
GLOBAL_ADMIN = "global:admin"
# Compatibility name for platform-only operations. Global ADMIN is deliberately
# not granted through tenant membership capabilities.
ADMIN = GLOBAL_ADMIN
ALL_CAPABILITIES = {
    VIEW_EVIDENCE,
    UPLOAD_EVIDENCE,
    MANAGE_WORKSPACE,
    RUN_ASSESSMENT,
    INVESTIGATE,
    GENERATE_REPORT,
    APPROVE_REPORT,
    VIEW_AUDIT,
    TENANT_ADMIN,
}
ADMIN_CONTEXT_HEADER = "X-Admin-Context"
ADMIN_CONTEXT_AUDIENCE = "governed-evidence-admin-context"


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
    is_global_admin: bool = False
    admin_reason: str | None = None
    admin_context_id: str | None = None
    site_ids: frozenset[str] = frozenset()

    @property
    def bypass_active(self) -> bool:
        return self.is_global_admin and self.admin_context_id is not None


@dataclass(frozen=True)
class AuthenticatedIdentity:
    user_id: str
    is_global_admin: bool


def _claim_is_true(value: object) -> bool:
    return value is True or (isinstance(value, str) and value.lower() == "true")


def authenticated_identity(
    request: Request,
    x_user_id: str | None = Header(default=None),
    x_global_admin: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
) -> AuthenticatedIdentity:
    settings = get_settings()
    claims: dict[str, object] = {}
    if settings.app_profile == "aws":
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Bearer authentication required")
        try:
            claims = _validate_cognito(authorization.removeprefix("Bearer "))
        except jwt.PyJWTError as exc:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid bearer token") from exc
        identity = AuthenticatedIdentity(
            user_id=str(claims.get("custom:app_user_id") or claims["sub"]),
            is_global_admin=_claim_is_true(claims.get("custom:global_admin")),
        )
        request.state.cognito_claims = claims
    else:
        user_id = x_user_id or ("assessor-demo" if settings.local_auth_enabled else None)
        if not user_id:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User context required")
        identity = AuthenticatedIdentity(
            user_id=user_id,
            is_global_admin=settings.local_auth_enabled and _claim_is_true(x_global_admin),
        )
    request.state.identity = identity
    return identity


def issue_admin_context(identity: AuthenticatedIdentity, tenant_id: str, reason: str) -> tuple[str, str, datetime]:
    now = datetime.now(UTC)
    context_id = str(uuid4())
    expires_at = now + timedelta(minutes=60)
    token = jwt.encode(
        {
            "sub": identity.user_id,
            "tenant_id": tenant_id,
            "reason": reason,
            "jti": context_id,
            "iat": now,
            "exp": expires_at,
            "aud": ADMIN_CONTEXT_AUDIENCE,
        },
        get_settings().admin_context_signing_secret,
        algorithm="HS256",
    )
    return token, context_id, expires_at


def decode_admin_context(token: str, identity: AuthenticatedIdentity, db: Session) -> dict[str, object]:
    if not identity.is_global_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Global ADMIN claim required")
    try:
        claims = jwt.decode(
            token,
            get_settings().admin_context_signing_secret,
            algorithms=["HS256"],
            audience=ADMIN_CONTEXT_AUDIENCE,
            options={"require": ["sub", "tenant_id", "reason", "jti", "exp"]},
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired ADMIN tenant context") from exc
    if claims["sub"] != identity.user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "ADMIN context belongs to another actor")
    if not str(claims["reason"]).strip():
        raise HTTPException(status.HTTP_403_FORBIDDEN, "ADMIN context reason is required")
    revoked = db.scalar(
        select(AuditEvent.id).where(
            AuditEvent.actor_id == identity.user_id,
            AuditEvent.action.in_(["admin.context.exit", "admin.context.switch"]),
            AuditEvent.context["context_id"].as_string() == str(claims["jti"]),
        )
    )
    if revoked:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "ADMIN tenant context has ended")
    if not db.get(Tenant, str(claims["tenant_id"])):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tenant context not found")
    return claims


def current_principal(
    request: Request,
    db: Session = Depends(get_db),
    identity: AuthenticatedIdentity = Depends(authenticated_identity),
    x_tenant_id: str | None = Header(default=None),
    x_capabilities: str | None = Header(default=None),
    x_admin_context: str | None = Header(default=None, alias=ADMIN_CONTEXT_HEADER),
) -> Principal:
    settings = get_settings()
    claims: dict[str, object] = getattr(request.state, "cognito_claims", {})
    if identity.is_global_admin:
        if not x_admin_context:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Global ADMIN must explicitly enter a tenant context")
        context = decode_admin_context(x_admin_context, identity, db)
        tenant_id = str(context["tenant_id"])
        if x_tenant_id and x_tenant_id != tenant_id:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Tenant header does not match active ADMIN context")
        principal = Principal(
            tenant_id=tenant_id,
            user_id=identity.user_id,
            capabilities=frozenset(ALL_CAPABILITIES | {GLOBAL_ADMIN}),
            is_global_admin=True,
            admin_reason=str(context["reason"]),
            admin_context_id=str(context["jti"]),
        )
        db.add(
            AuditEvent(
                tenant_id=tenant_id,
                actor_id=identity.user_id,
                action="admin.bypass.request",
                resource_type="api_route",
                resource_id=tenant_id,
                correlation_id=getattr(request.state, "correlation_id", str(uuid4())),
                context={
                    "context_id": principal.admin_context_id,
                    "reason": principal.admin_reason,
                    "method": request.method,
                    "path": request.url.path,
                    "target_tenant_id": tenant_id,
                },
            )
        )
        db.commit()
        request.state.principal = principal
        return principal
    tenant_id = x_tenant_id or ("tenant-demo" if settings.local_auth_enabled else None)
    user_id = identity.user_id
    if settings.app_profile == "aws":
        # Cognito ``sub`` is the durable identity fallback.  The signed POC-only
        # app_user_id claim maps provisioned Cognito users to the seeded domain
        # identities used by the mock corpus.
        claimed_tenant = claims.get("custom:tenant_id")
        if not claimed_tenant or str(claimed_tenant) != tenant_id:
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
        site_ids = frozenset(
            db.scalars(
                select(MembershipSite.site_id).where(
                    MembershipSite.tenant_id == tenant_id,
                    MembershipSite.user_id == user_id,
                )
            )
        )
    elif settings.local_auth_enabled and x_capabilities:
        capabilities = frozenset(part.strip() for part in x_capabilities.split(",") if part.strip())
        site_ids = frozenset()
    else:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No active tenant membership")
    principal = Principal(tenant_id, user_id, capabilities, site_ids=site_ids)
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
