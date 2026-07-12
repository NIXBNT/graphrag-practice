"""Typed structured-output contracts shared by LLM workflows."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class GroundedClaim(BaseModel):
    """One independently supportable statement and its evidence attribution."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=2000)
    citation_indices: list[int] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_citations(self) -> GroundedClaim:
        if any(index < 1 for index in self.citation_indices):
            raise ValueError("citation indices must be positive")
        if len(set(self.citation_indices)) != len(self.citation_indices):
            raise ValueError("citation indices must be unique within a claim")
        self.text = self.text.strip()
        if not self.text:
            raise ValueError("claim text must not be blank")
        return self


class GroundedAnswer(BaseModel):
    """Claim-level investigation output with explicit abstention semantics."""

    model_config = ConfigDict(extra="forbid")

    claims: list[GroundedClaim]
    unsupported: bool
    # Required even when null so provider strict-schema surfaces see every
    # property in the required set.
    abstention_reason: str | None = Field(max_length=2000)

    @model_validator(mode="after")
    def validate_answer_state(self) -> GroundedAnswer:
        if self.unsupported:
            if self.claims:
                raise ValueError("an abstention cannot contain factual claims")
            if not self.abstention_reason or not self.abstention_reason.strip():
                raise ValueError("an abstention requires a reason")
            self.abstention_reason = self.abstention_reason.strip()
        else:
            if not self.claims:
                raise ValueError("a supported answer requires at least one claim")
            if self.abstention_reason is not None:
                raise ValueError("a supported answer cannot contain an abstention reason")
        return self


GROUNDED_ANSWER_SCHEMA_NAME = "grounded_answer_v2"


def grounded_answer_schema() -> dict[str, Any]:
    """Return the same strict schema used by runtime validation."""

    return GroundedAnswer.model_json_schema()
