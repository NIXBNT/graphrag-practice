"""Deterministic, source-grounded rules for the generated POC corpus."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from governed_evidence.models import Claim

_INSTRUMENT = re.compile(r"instrument_id=([^ |]+)", re.IGNORECASE)
_MATERIAL_LOT = re.compile(r"LOT-POLY-[0-9]+[A-Z]?", re.IGNORECASE)
_ASSAY = re.compile(r"ASSAY-[0-9]+", re.IGNORECASE)


@dataclass(frozen=True)
class RuleEvaluation:
    status: str
    evidence_claim_ids: list[str]
    details: dict[str, Any]
    trace: dict[str, Any]


def _text(claim: Claim) -> str:
    return str(claim.value.get("text", ""))


def _result(rule_id: str, status: str, claims: list[Claim], **details: Any) -> RuleEvaluation:
    claim_ids = [claim.id for claim in claims]
    return RuleEvaluation(
        status=status,
        evidence_claim_ids=claim_ids,
        details={"rule": rule_id, "evidence_count": len(claim_ids), **details},
        trace={"algorithm": f"{rule_id}-v1", "inputs": claim_ids},
    )


def evaluate_rule(rule_id: str, claims: list[Claim]) -> RuleEvaluation | None:
    if rule_id == "equipment-calibration":
        rows = [claim for claim in claims if claim.claim_type == "instrument_calibration"]
        gaps = [claim for claim in rows if "status=gap" in _text(claim).lower()]
        instruments = sorted(
            {match.group(1) for claim in gaps if (match := _INSTRUMENT.search(_text(claim)))}
        )
        return _result(
            rule_id,
            "not_satisfied" if gaps else "satisfied" if rows else "indeterminate",
            gaps or rows,
            gap_instruments=instruments,
            conclusion=(
                f"Calibration gap found for {', '.join(instruments)}."
                if instruments
                else "No calibration gap was found in the pinned register."
            ),
        )

    if rule_id == "material-lot-consistency":
        candidates = [claim for claim in claims if _MATERIAL_LOT.search(_text(claim))]
        lots = sorted(
            {match.group(0).upper() for claim in candidates for match in _MATERIAL_LOT.finditer(_text(claim))}
        )
        families: dict[str, set[str]] = {}
        for lot in lots:
            families.setdefault(lot.rstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ"), set()).add(lot)
        mismatches = sorted({lot for family in families.values() if len(family) > 1 for lot in family})
        evidence = [claim for claim in candidates if any(lot in _text(claim).upper() for lot in mismatches)]
        return _result(
            rule_id,
            "not_satisfied" if mismatches else "satisfied" if candidates else "indeterminate",
            evidence or candidates,
            observed_lots=lots,
            conflicting_lots=mismatches,
            conclusion=(
                f"Conflicting material lots were recorded: {', '.join(mismatches)}."
                if mismatches
                else "The pinned evidence uses a consistent material lot."
            ),
        )

    if rule_id == "oos-deviation":
        oos = [
            claim
            for claim in claims
            if claim.claim_type == "assay_result"
            and ('status="oos"' in _text(claim).lower() or "status=oos" in _text(claim).lower())
        ]
        assay_ids = {match.group(0).upper() for claim in oos for match in _ASSAY.finditer(_text(claim))}
        linked = [
            claim
            for claim in claims
            if claim.claim_type == "deviation_disposition" and any(assay in _text(claim).upper() for assay in assay_ids)
        ]
        linked_revision_ids = {claim.revision_id for claim in linked}
        deviation_context = [
            claim
            for claim in claims
            if claim.claim_type == "deviation_disposition" and claim.revision_id in linked_revision_ids
        ]
        return _result(
            rule_id,
            (
                "not_satisfied"
                if oos
                else "satisfied"
                if any(claim.claim_type == "assay_result" for claim in claims)
                else "indeterminate"
            ),
            [*oos, *deviation_context],
            oos_assays=sorted(assay_ids),
            linked_deviation=bool(linked),
            conclusion=(
                f"Out-of-specification assay {', '.join(sorted(assay_ids))} is linked to a deviation."
                if linked
                else "No out-of-specification assay was found."
            ),
        )

    if rule_id == "approval-timeliness":
        approval = [claim for claim in claims if claim.claim_type == "approval"]
        late = [claim for claim in approval if any(term in _text(claim).lower() for term in ("late", "pending"))]
        return _result(
            rule_id,
            "not_satisfied" if late else "satisfied" if approval else "indeterminate",
            late or approval,
            conclusion=(
                "Approval was late or remained pending in the pinned evidence."
                if late
                else "The pinned evidence does not record a late approval."
            ),
        )

    if rule_id == "sop-version":
        version_states = [
            claim
            for claim in claims
            if _text(claim).lower().startswith("status:")
            and any(state in _text(claim).lower() for state in ("active", "superseded"))
        ]
        superseded = [claim for claim in version_states if "superseded" in _text(claim).lower()]
        active = [claim for claim in version_states if "active" in _text(claim).lower()]
        return _result(
            rule_id,
            "not_satisfied" if superseded else "satisfied" if active else "indeterminate",
            version_states,
            active_version_present=bool(active),
            superseded_version_present=bool(superseded),
            conclusion=(
                "The baseline contains both active and superseded SOP evidence."
                if superseded
                else "Only active SOP evidence is pinned."
            ),
        )

    return None
