"""Provider-neutral workflow preflight, concurrency, and execution."""

from __future__ import annotations

import threading
from dataclasses import dataclass

from governed_evidence.llm import (
    LLMProvider,
    ProviderError,
    ProviderExecution,
    ProviderRequest,
    estimate_tokens,
    execute_with_retry,
)
from governed_evidence.llm_workflows import WorkflowPolicy

_SEMAPHORE_LOCK = threading.Lock()
_SEMAPHORES: dict[tuple[str, int], threading.BoundedSemaphore] = {}


@dataclass(frozen=True)
class WorkflowPreflight:
    input_tokens_estimate: int
    worst_case_cost_usd: float
    error_code: str | None = None


def workflow_preflight(request: ProviderRequest, prior_daily_spend: float, *, billable: bool) -> WorkflowPreflight:
    estimate = estimate_tokens(request.system_prompt + request.user_prompt)
    worst_cost = (
        (
            estimate * request.budget.input_usd_per_million
            + request.budget.max_output_tokens * request.budget.output_usd_per_million
        )
        / 1_000_000
        if billable
        else 0.0
    )
    error = None
    if estimate > request.budget.max_input_tokens:
        error = "input_token_budget_exceeded"
    elif worst_cost > request.budget.max_cost_usd or prior_daily_spend + worst_cost > request.budget.daily_spend_usd:
        error = "spend_budget_exceeded"
    return WorkflowPreflight(estimate, worst_cost, error)


def execute_workflow(provider: LLMProvider, request: ProviderRequest, policy: WorkflowPolicy) -> ProviderExecution:
    """Execute an enabled workflow within its process-local concurrency ceiling."""

    if not policy.enabled or request.workflow != policy.name:
        raise ValueError(f"workflow policy does not permit {request.workflow}")
    key = (policy.name, policy.budget.max_concurrency)
    with _SEMAPHORE_LOCK:
        semaphore = _SEMAPHORES.setdefault(key, threading.BoundedSemaphore(policy.budget.max_concurrency))
    if not semaphore.acquire(timeout=policy.retry.timeout_seconds):
        error = ProviderError("concurrency_budget_exceeded")
        error.attempts = 0
        error.latency_ms = 0
        raise error
    try:
        return execute_with_retry(provider, request)
    finally:
        semaphore.release()
