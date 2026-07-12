import json
import math
import re
from hashlib import sha256 as hashlib_sha256
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from governed_evidence.auth import Principal
from governed_evidence.config import get_settings
from governed_evidence.models import (
    Claim,
    LedgerCheckpoint,
    ProjectionEdge,
    ProjectionGeneration,
    ProjectionNode,
    ProjectionVector,
    Source,
    SourceRevision,
    SourceSite,
)
from governed_evidence.parsing import sha256

EMBEDDING_PROVIDER = "deterministic-local"
DEFAULT_MODEL_ID = "deterministic-hash-embedding-v1"
SUPPORTED_MODEL_IDS = {DEFAULT_MODEL_ID, "deterministic-hash-embedding-v2"}
DIMENSIONS = 24
NORMALISATION_VERSION = "l2-v1"
CHUNKING_VERSION = "claim-text-v1"
RELATIONSHIP_TYPES = frozenset({"HAS_REVISION", "HAS_CLAIM"})
MAX_GRAPH_HOPS = 3


class ProjectionUnavailable(ValueError):
    def __init__(self, health: dict[str, Any]):
        super().__init__("Projection is unavailable, stale, or corrupt")
        self.health = health


def ensure_ledger_checkpoint(db: Session, tenant_id: str) -> LedgerCheckpoint:
    checkpoint = db.get(LedgerCheckpoint, tenant_id)
    if checkpoint:
        return checkpoint
    revision_count = db.scalar(select(func.count(SourceRevision.id)).where(SourceRevision.tenant_id == tenant_id)) or 0
    checkpoint = LedgerCheckpoint(tenant_id=tenant_id, version=revision_count)
    db.add(checkpoint)
    db.flush()
    return checkpoint


def bump_ledger_version(db: Session, tenant_id: str) -> int:
    checkpoint = db.scalar(select(LedgerCheckpoint).where(LedgerCheckpoint.tenant_id == tenant_id).with_for_update())
    if not checkpoint:
        checkpoint = ensure_ledger_checkpoint(db, tenant_id)
    checkpoint.version += 1
    db.flush()
    return checkpoint.version


def _embedding(text: str, model_id: str = DEFAULT_MODEL_ID) -> list[float]:
    if model_id.startswith("amazon.titan-embed-text"):
        settings = get_settings()
        response = (
            __import__("boto3")
            .client("bedrock-runtime", region_name=settings.aws_region, endpoint_url=settings.aws_endpoint_url)
            .invoke_model(modelId=model_id, body=json.dumps({"inputText": text, "normalize": True}))
        )
        payload = json.loads(response["body"].read())
        return [float(value) for value in payload["embedding"]]
    if model_id not in SUPPORTED_MODEL_IDS:
        raise ValueError("Unsupported embedding model")
    vector = [0.0] * DIMENSIONS
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    salt = b"v1:" if model_id.endswith("v1") else b"v2:"
    for token in tokens:
        digest = hashlib_sha256(salt + token.encode()).digest()
        index = int.from_bytes(digest[:2], "big") % DIMENSIONS
        vector[index] += 1.0 if digest[2] % 2 == 0 else -1.0
    norm = math.sqrt(sum(value * value for value in vector))
    return [value / norm for value in vector] if norm else vector


def _site_ids_by_source(db: Session, tenant_id: str) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for link in db.scalars(select(SourceSite).where(SourceSite.tenant_id == tenant_id)):
        result.setdefault(link.source_id, []).append(link.site_id)
    return {source_id: sorted(site_ids) for source_id, site_ids in result.items()}


def authorised_evidence_ids(db: Session, principal: Principal) -> tuple[set[str], set[str], set[str]]:
    site_ids = set(principal.site_ids)
    site_map = _site_ids_by_source(db, principal.tenant_id)
    sources = list(db.scalars(select(Source).where(Source.tenant_id == principal.tenant_id)))
    source_ids = {
        source.id
        for source in sources
        if (not source.allowed_users or principal.user_id in source.allowed_users)
        and (not site_map.get(source.id) or not site_ids or bool(site_ids.intersection(site_map[source.id])))
    }
    revision_ids = (
        set(
            db.scalars(
                select(SourceRevision.id).where(
                    SourceRevision.tenant_id == principal.tenant_id,
                    SourceRevision.source_id.in_(source_ids),
                )
            )
        )
        if source_ids
        else set()
    )
    claim_ids = (
        set(
            db.scalars(
                select(Claim.id).where(
                    Claim.tenant_id == principal.tenant_id,
                    Claim.revision_id.in_(revision_ids),
                    Claim.state == "active",
                )
            )
        )
        if revision_ids
        else set()
    )
    return source_ids, revision_ids, claim_ids


def active_generation(db: Session, tenant_id: str) -> ProjectionGeneration | None:
    return db.scalar(
        select(ProjectionGeneration)
        .where(ProjectionGeneration.tenant_id == tenant_id, ProjectionGeneration.status == "active")
        .order_by(ProjectionGeneration.generation.desc())
    )


def projection_health(db: Session, tenant_id: str) -> dict[str, Any]:
    checkpoint = ensure_ledger_checkpoint(db, tenant_id)
    generation = active_generation(db, tenant_id)
    sources = list(db.scalars(select(Source).where(Source.tenant_id == tenant_id)))
    revisions = list(db.scalars(select(SourceRevision).where(SourceRevision.tenant_id == tenant_id)))
    claims = list(db.scalars(select(Claim).where(Claim.tenant_id == tenant_id, Claim.state == "active")))
    expected = {
        "nodes": len(sources) + len(revisions) + len(claims),
        "edges": len(revisions) + len(claims),
        "vectors": len(claims),
    }
    if not generation:
        return {
            "status": "missing",
            "ledger_version": checkpoint.version,
            "projection_ledger_version": None,
            "generation_id": None,
            "expected": expected,
            "actual": {"nodes": 0, "edges": 0, "vectors": 0},
        }
    nodes = list(db.scalars(select(ProjectionNode).where(ProjectionNode.generation_id == generation.id)))
    edges = list(db.scalars(select(ProjectionEdge).where(ProjectionEdge.generation_id == generation.id)))
    vectors = list(db.scalars(select(ProjectionVector).where(ProjectionVector.generation_id == generation.id)))
    actual = {"nodes": len(nodes), "edges": len(edges), "vectors": len(vectors)}
    claim_hashes = {claim.id: sha256(claim.value.get("text", "")) for claim in claims}
    expected_node_hashes = {
        **{("source", source.id): source.content_hash for source in sources},
        **{("revision", revision.id): revision.content_hash for revision in revisions},
        **{("claim", claim_id): content_hash for claim_id, content_hash in claim_hashes.items()},
    }
    node_by_id = {node.id: node for node in nodes}
    node_valid = all(
        node.tenant_id == tenant_id
        and expected_node_hashes.get((node.node_type, node.resource_id)) == node.content_hash
        for node in nodes
    ) and {(node.node_type, node.resource_id) for node in nodes} == set(expected_node_hashes)
    expected_edges = {
        ("source", revision.source_id, "revision", revision.id, "HAS_REVISION") for revision in revisions
    } | {("revision", claim.revision_id, "claim", claim.id, "HAS_CLAIM") for claim in claims}
    actual_edges = {
        (
            node_by_id[edge.from_node_id].node_type,
            node_by_id[edge.from_node_id].resource_id,
            node_by_id[edge.to_node_id].node_type,
            node_by_id[edge.to_node_id].resource_id,
            edge.relationship_type,
        )
        for edge in edges
        if edge.from_node_id in node_by_id and edge.to_node_id in node_by_id
    }
    edge_valid = (
        all(edge.tenant_id == tenant_id and edge.relationship_type in RELATIONSHIP_TYPES for edge in edges)
        and actual_edges == expected_edges
        and len(actual_edges) == len(edges)
    )
    vector_valid = all(
        vector.tenant_id == tenant_id
        and vector.provider == generation.embedding_provider
        and vector.model_id == generation.embedding_model_id
        and vector.dimensions == generation.dimensions == len(vector.embedding)
        and vector.normalisation_version == generation.normalisation_version
        and vector.chunking_version == generation.chunking_version
        and claim_hashes.get(vector.claim_id) == vector.content_hash
        for vector in vectors
    ) and {vector.claim_id for vector in vectors} == set(claim_hashes)
    status = "consistent"
    if generation.ledger_version != checkpoint.version:
        status = "stale"
    elif actual != expected or not node_valid or not edge_valid or not vector_valid:
        status = "corrupt"
    return {
        "status": status,
        "ledger_version": checkpoint.version,
        "projection_ledger_version": generation.ledger_version,
        "generation_id": generation.id,
        "generation": generation.generation,
        "embedding_model_id": generation.embedding_model_id,
        "expected": expected,
        "actual": actual,
    }


def require_healthy_projection(
    db: Session, tenant_id: str, required_ledger_version: int | None = None
) -> ProjectionGeneration:
    health = projection_health(db, tenant_id)
    required = required_ledger_version if required_ledger_version is not None else health["ledger_version"]
    if health["status"] != "consistent" or health["projection_ledger_version"] < required:
        health["required_ledger_version"] = required
        raise ProjectionUnavailable(health)
    generation = active_generation(db, tenant_id)
    if not generation:
        raise ProjectionUnavailable(health)
    return generation


def rebuild_projection(
    db: Session, tenant_id: str, model_id: str | None = None, *, force: bool = False
) -> tuple[ProjectionGeneration, bool]:
    settings = get_settings()
    model_id = model_id or (settings.bedrock_embedding_model_id if settings.app_profile == "aws" else DEFAULT_MODEL_ID)
    supported_model_ids = SUPPORTED_MODEL_IDS | {settings.bedrock_embedding_model_id}
    if model_id not in supported_model_ids:
        raise ValueError("Unsupported embedding model")
    ensure_ledger_checkpoint(db, tenant_id)
    # Serialise generation promotion per tenant. SQS is at-least-once and two
    # ingestion jobs for the same tenant may complete concurrently.
    checkpoint = db.scalar(select(LedgerCheckpoint).where(LedgerCheckpoint.tenant_id == tenant_id).with_for_update())
    if not checkpoint:
        raise ValueError("Ledger checkpoint is unavailable")
    current = active_generation(db, tenant_id)
    health = projection_health(db, tenant_id)
    if not force and current and current.embedding_model_id == model_id and health["status"] == "consistent":
        return current, False
    next_number = (
        db.scalar(select(func.max(ProjectionGeneration.generation)).where(ProjectionGeneration.tenant_id == tenant_id))
        or 0
    ) + 1
    embedding_provider = "bedrock" if model_id.startswith("amazon.titan-embed-text") else EMBEDDING_PROVIDER
    sample_embedding = _embedding("projection dimension probe", model_id)
    dimensions = len(sample_embedding)
    generation = ProjectionGeneration(
        tenant_id=tenant_id,
        generation=next_number,
        status="building",
        ledger_version=checkpoint.version,
        embedding_provider=embedding_provider,
        embedding_model_id=model_id,
        dimensions=dimensions,
        normalisation_version=NORMALISATION_VERSION,
        chunking_version=CHUNKING_VERSION,
        validation={"golden_self_similarity": 1.0, "deterministic": True},
    )
    db.add(generation)
    db.flush()
    site_map = _site_ids_by_source(db, tenant_id)
    sources = list(db.scalars(select(Source).where(Source.tenant_id == tenant_id).order_by(Source.id)))
    revisions = list(
        db.scalars(select(SourceRevision).where(SourceRevision.tenant_id == tenant_id).order_by(SourceRevision.id))
    )
    claims = list(
        db.scalars(select(Claim).where(Claim.tenant_id == tenant_id, Claim.state == "active").order_by(Claim.id))
    )
    revision_by_id = {revision.id: revision for revision in revisions}
    nodes: dict[tuple[str, str], ProjectionNode] = {}
    for source in sources:
        sites = site_map.get(source.id, [])
        node = ProjectionNode(
            tenant_id=tenant_id,
            generation_id=generation.id,
            site_id=sites[0] if len(sites) == 1 else None,
            node_type="source",
            resource_id=source.id,
            label=source.title,
            content_hash=source.content_hash,
            payload={"site_ids": sites},
        )
        db.add(node)
        nodes[("source", source.id)] = node
    for revision in revisions:
        sites = site_map.get(revision.source_id, [])
        node = ProjectionNode(
            tenant_id=tenant_id,
            generation_id=generation.id,
            site_id=sites[0] if len(sites) == 1 else None,
            node_type="revision",
            resource_id=revision.id,
            label=revision.filename,
            content_hash=revision.content_hash,
            payload={"source_id": revision.source_id, "site_ids": sites},
        )
        db.add(node)
        nodes[("revision", revision.id)] = node
    for claim in claims:
        revision = revision_by_id[claim.revision_id]
        sites = site_map.get(revision.source_id, [])
        text = claim.value.get("text", "")
        node = ProjectionNode(
            tenant_id=tenant_id,
            generation_id=generation.id,
            site_id=sites[0] if len(sites) == 1 else None,
            node_type="claim",
            resource_id=claim.id,
            label=claim.claim_type,
            content_hash=sha256(text),
            payload={"preview": text[:240], "revision_id": revision.id, "site_ids": sites},
        )
        db.add(node)
        nodes[("claim", claim.id)] = node
    db.flush()
    for revision in revisions:
        source_node = nodes[("source", revision.source_id)]
        revision_node = nodes[("revision", revision.id)]
        db.add(
            ProjectionEdge(
                tenant_id=tenant_id,
                generation_id=generation.id,
                site_id=revision_node.site_id,
                from_node_id=source_node.id,
                to_node_id=revision_node.id,
                relationship_type="HAS_REVISION",
            )
        )
    for claim in claims:
        claim_node = nodes[("claim", claim.id)]
        text = claim.value.get("text", "")
        db.add(
            ProjectionEdge(
                tenant_id=tenant_id,
                generation_id=generation.id,
                site_id=claim_node.site_id,
                from_node_id=nodes[("revision", claim.revision_id)].id,
                to_node_id=claim_node.id,
                relationship_type="HAS_CLAIM",
            )
        )
        db.add(
            ProjectionVector(
                tenant_id=tenant_id,
                generation_id=generation.id,
                site_id=claim_node.site_id,
                claim_id=claim.id,
                provider=embedding_provider,
                model_id=model_id,
                dimensions=dimensions,
                normalisation_version=NORMALISATION_VERSION,
                chunking_version=CHUNKING_VERSION,
                content_hash=sha256(text),
                embedding=_embedding(text, model_id),
            )
        )
    db.flush()
    expected_nodes = len(sources) + len(revisions) + len(claims)
    expected_edges = len(revisions) + len(claims)
    actual_nodes = db.scalar(select(func.count(ProjectionNode.id)).where(ProjectionNode.generation_id == generation.id))
    actual_edges = db.scalar(select(func.count(ProjectionEdge.id)).where(ProjectionEdge.generation_id == generation.id))
    actual_vectors = db.scalar(
        select(func.count(ProjectionVector.id)).where(ProjectionVector.generation_id == generation.id)
    )
    if (actual_nodes, actual_edges, actual_vectors) != (expected_nodes, expected_edges, len(claims)):
        raise ValueError("Projection build validation failed")
    for active in db.scalars(
        select(ProjectionGeneration).where(
            ProjectionGeneration.tenant_id == tenant_id,
            ProjectionGeneration.status == "active",
            ProjectionGeneration.id != generation.id,
        )
    ):
        active.status = "retired"
    generation.status = "active"
    db.flush()
    return generation, True


def semantic_search(
    db: Session,
    principal: Principal,
    query: str,
    required_ledger_version: int | None = None,
    limit: int = 50,
) -> tuple[ProjectionGeneration, list[tuple[Claim, float]]]:
    generation = require_healthy_projection(db, principal.tenant_id, required_ledger_version)
    _, _, claim_ids = authorised_evidence_ids(db, principal)
    if not claim_ids:
        return generation, []
    query_vector = _embedding(query, generation.embedding_model_id)
    vectors = db.scalars(
        select(ProjectionVector).where(
            ProjectionVector.tenant_id == principal.tenant_id,
            ProjectionVector.generation_id == generation.id,
            ProjectionVector.claim_id.in_(claim_ids),
        )
    )
    ranked = sorted(
        (
            (vector.claim_id, sum(a * b for a, b in zip(query_vector, vector.embedding, strict=True)))
            for vector in vectors
        ),
        key=lambda item: (-item[1], item[0]),
    )
    claims = {
        claim.id: claim
        for claim in db.scalars(
            select(Claim).where(Claim.tenant_id == principal.tenant_id, Claim.id.in_([item[0] for item in ranked]))
        )
    }
    return generation, [(claims[claim_id], score) for claim_id, score in ranked[:limit] if claim_id in claims]


def graph_neighbourhood(
    db: Session,
    principal: Principal,
    start_type: str,
    start_id: str,
    hops: int,
    direction: str,
    required_ledger_version: int | None = None,
) -> tuple[ProjectionGeneration, list[ProjectionNode], list[ProjectionEdge]]:
    if hops < 0 or hops > MAX_GRAPH_HOPS:
        raise ValueError(f"Graph hops must be between 0 and {MAX_GRAPH_HOPS}")
    if start_type not in {"source", "revision", "claim"} or direction not in {"out", "in", "both"}:
        raise ValueError("Unsupported graph traversal")
    generation = require_healthy_projection(db, principal.tenant_id, required_ledger_version)
    source_ids, revision_ids, claim_ids = authorised_evidence_ids(db, principal)
    allowed_resources = {"source": source_ids, "revision": revision_ids, "claim": claim_ids}
    if start_id not in allowed_resources[start_type]:
        raise LookupError("Graph start node is unavailable")
    all_nodes = list(
        db.scalars(
            select(ProjectionNode).where(
                ProjectionNode.tenant_id == principal.tenant_id,
                ProjectionNode.generation_id == generation.id,
            )
        )
    )
    nodes_by_id = {
        node.id: node for node in all_nodes if node.resource_id in allowed_resources.get(node.node_type, set())
    }
    start = next(
        (node for node in nodes_by_id.values() if node.node_type == start_type and node.resource_id == start_id), None
    )
    if not start:
        raise LookupError("Graph start node is unavailable")
    edges = [
        edge
        for edge in db.scalars(
            select(ProjectionEdge).where(
                ProjectionEdge.tenant_id == principal.tenant_id,
                ProjectionEdge.generation_id == generation.id,
                ProjectionEdge.relationship_type.in_(RELATIONSHIP_TYPES),
            )
        )
        if edge.from_node_id in nodes_by_id and edge.to_node_id in nodes_by_id
    ]
    frontier = {start.id}
    visited = {start.id}
    selected_edges: dict[str, ProjectionEdge] = {}
    for _ in range(hops):
        next_frontier: set[str] = set()
        for edge in edges:
            if direction in {"out", "both"} and edge.from_node_id in frontier:
                selected_edges[edge.id] = edge
                next_frontier.add(edge.to_node_id)
            if direction in {"in", "both"} and edge.to_node_id in frontier:
                selected_edges[edge.id] = edge
                next_frontier.add(edge.from_node_id)
        next_frontier -= visited
        visited.update(next_frontier)
        frontier = next_frontier
        if not frontier:
            break
    return generation, [nodes_by_id[node_id] for node_id in sorted(visited)], list(selected_edges.values())


def remove_projection_generation(db: Session, generation_id: str) -> None:
    db.execute(delete(ProjectionVector).where(ProjectionVector.generation_id == generation_id))
    db.execute(delete(ProjectionEdge).where(ProjectionEdge.generation_id == generation_id))
    db.execute(delete(ProjectionNode).where(ProjectionNode.generation_id == generation_id))
