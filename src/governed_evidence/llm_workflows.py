"""Typed workflow policy registry for model routing and execution limits."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel

from governed_evidence.config import Settings
from governed_evidence.llm_contracts import GROUNDED_ANSWER_SCHEMA_NAME, GroundedAnswer, grounded_answer_schema

WorkflowName = Literal["extraction", "classification", "investigation", "report"]
ReasoningEffort = Literal["minimal", "low", "medium", "high"]


@dataclass(frozen=True)
class RetryPolicy:
    max_retries: int
    timeout_seconds: float


@dataclass(frozen=True)
class WorkflowBudget:
    max_input_tokens: int
    max_output_tokens: int
    max_concurrency: int
    max_cost_usd: float
    daily_spend_usd: float
    input_usd_per_million: float
    output_usd_per_million: float


@dataclass(frozen=True)
class WorkflowPolicy:
    name: WorkflowName
    enabled: bool
    prompt_template_version: str
    output_schema_name: str
    output_contract: type[BaseModel]
    output_schema: dict[str, Any]
    model: str
    reasoning_effort: ReasoningEffort
    retry: RetryPolicy
    budget: WorkflowBudget


def workflow_policy(settings: Settings, workflow: WorkflowName) -> WorkflowPolicy:
    """Resolve one enabled workflow; unimplemented workflows fail explicitly."""

    if workflow != "investigation":
        raise ValueError(f"LLM workflow is not enabled: {workflow}")
    model = {
        "openai": settings.llm_investigation_model,
        "anthropic": settings.anthropic_model,
        "bedrock": settings.bedrock_text_model_id,
    }.get(settings.llm_provider, "deterministic-fake-v1")
    return WorkflowPolicy(
        name="investigation",
        enabled=True,
        prompt_template_version="investigation-claim-grounded-v2",
        output_schema_name=GROUNDED_ANSWER_SCHEMA_NAME,
        output_contract=GroundedAnswer,
        output_schema=grounded_answer_schema(),
        model=model,
        reasoning_effort=settings.llm_investigation_reasoning_effort,
        retry=RetryPolicy(
            max_retries=settings.llm_investigation_max_retries,
            timeout_seconds=settings.llm_investigation_timeout_seconds,
        ),
        budget=WorkflowBudget(
            max_input_tokens=settings.llm_investigation_max_input_tokens,
            max_output_tokens=settings.llm_investigation_max_output_tokens,
            max_concurrency=settings.llm_investigation_max_concurrency,
            max_cost_usd=settings.llm_investigation_max_cost_usd,
            daily_spend_usd=settings.llm_investigation_daily_spend_usd,
            input_usd_per_million=settings.llm_investigation_input_usd_per_million,
            output_usd_per_million=settings.llm_investigation_output_usd_per_million,
        ),
    )
