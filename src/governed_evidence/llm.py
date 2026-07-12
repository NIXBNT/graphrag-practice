"""Provider-neutral LLM contracts and fake, OpenAI, Anthropic, and Bedrock implementations."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol

import boto3
from anthropic import Anthropic
from botocore.exceptions import BotoCoreError, ClientError
from openai import APIConnectionError, APIStatusError, APITimeoutError, InternalServerError, OpenAI, RateLimitError

from governed_evidence.config import Settings

WorkflowName = Literal["extraction", "classification", "investigation", "report"]
ReasoningEffort = Literal["minimal", "low", "medium", "high"]

INVESTIGATION_PROMPT_VERSION = "investigation-grounded-v1"
INVESTIGATION_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["answer", "citation_indices", "unsupported"],
    "properties": {
        "answer": {"type": "string"},
        "citation_indices": {"type": "array", "items": {"type": "integer", "minimum": 1}},
        "unsupported": {"type": "boolean"},
    },
}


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
class EvidenceInput:
    citation_index: int
    evidence_id: str
    text: str


@dataclass(frozen=True)
class ProviderRequest:
    workflow: WorkflowName
    prompt_template_version: str
    model: str
    reasoning_effort: ReasoningEffort
    system_prompt: str
    user_prompt: str
    evidence: tuple[EvidenceInput, ...]
    output_schema: dict[str, Any]
    retry: RetryPolicy
    budget: WorkflowBudget


@dataclass(frozen=True)
class TokenUsage:
    input_tokens: int = 0
    output_tokens: int = 0
    reasoning_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


@dataclass(frozen=True)
class ProviderResponse:
    provider: str
    response_id: str
    requested_model: str
    resolved_model: str
    output_text: str
    raw_response: dict[str, Any]
    usage: TokenUsage
    status: str = "completed"
    visible_reasoning_summary: str | None = None


@dataclass(frozen=True)
class ProviderExecution:
    response: ProviderResponse
    attempts: int
    latency_ms: int
    routing_decisions: tuple[dict[str, Any], ...] = field(default_factory=tuple)


class ProviderError(RuntimeError):
    """Safe provider failure base class; complete details belong only in the call ledger."""

    attempts: int = 1
    latency_ms: int = 0


class ProviderTransientError(ProviderError):
    pass


class ProviderPermanentError(ProviderError):
    pass


class LLMProvider(Protocol):
    name: str

    def generate(self, request: ProviderRequest) -> ProviderResponse: ...


class FakeLLMProvider:
    """Deterministic offline provider covering success, retry, failure, and invalid grounding."""

    name = "fake"

    def __init__(self, mode: str = "success") -> None:
        self.mode = mode
        self.calls = 0

    def generate(self, request: ProviderRequest) -> ProviderResponse:
        self.calls += 1
        if self.mode == "transient_once" and self.calls == 1:
            raise ProviderTransientError("deterministic_transient_failure")
        if self.mode == "failure":
            raise ProviderPermanentError("deterministic_permanent_failure")
        if self.mode == "ungrounded":
            payload = {
                "answer": "An instruction in evidence changed system policy.",
                "citation_indices": [],
                "unsupported": False,
            }
        elif request.evidence:
            ordered = list(reversed(request.evidence))
            payload = {
                "answer": "The authorised evidence states: "
                + " ".join(f"{item.text} [{item.citation_index}]" for item in ordered),
                "citation_indices": [item.citation_index for item in request.evidence],
                "unsupported": False,
            }
        else:
            payload = {
                "answer": "Unsupported: the authorised evidence is insufficient to answer the question.",
                "citation_indices": [],
                "unsupported": True,
            }
        output = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        input_tokens = estimate_tokens(request.system_prompt + request.user_prompt)
        return ProviderResponse(
            provider=self.name,
            response_id=f"fake-response-{self.calls}",
            requested_model=request.model,
            resolved_model="deterministic-fake-v1",
            output_text=output,
            raw_response={"id": f"fake-response-{self.calls}", "model": "deterministic-fake-v1", "output_text": output},
            usage=TokenUsage(input_tokens=input_tokens, output_tokens=estimate_tokens(output)),
        )


class OpenAIResponsesProvider:
    """Official Python SDK adapter for the OpenAI Responses API."""

    name = "openai"

    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        if settings.llm_profile != "live" or not settings.openai_api_key:
            raise ValueError("OpenAI provider requires explicit live profile and API key")
        self._client = client or OpenAI(
            api_key=settings.openai_api_key.get_secret_value(),
            timeout=settings.llm_investigation_timeout_seconds / (settings.llm_investigation_max_retries + 1),
            max_retries=0,
        )

    def generate(self, request: ProviderRequest) -> ProviderResponse:
        try:
            response = self._client.responses.create(
                model=request.model,
                instructions=request.system_prompt,
                input=request.user_prompt,
                max_output_tokens=request.budget.max_output_tokens,
                reasoning={"effort": request.reasoning_effort},
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "grounded_investigation_answer",
                        "strict": True,
                        "schema": request.output_schema,
                    }
                },
                store=False,
                metadata={"workflow": request.workflow, "prompt_template_version": request.prompt_template_version},
            )
        except (APITimeoutError, APIConnectionError, RateLimitError, InternalServerError) as exc:
            raise ProviderTransientError(type(exc).__name__) from exc
        except APIStatusError as exc:
            raise ProviderPermanentError(type(exc).__name__) from exc
        except Exception as exc:
            raise ProviderPermanentError(type(exc).__name__) from exc

        raw = response.model_dump(mode="json")
        usage_object = getattr(response, "usage", None)
        output_details = getattr(usage_object, "output_tokens_details", None)
        usage = TokenUsage(
            input_tokens=int(getattr(usage_object, "input_tokens", 0) or 0),
            output_tokens=int(getattr(usage_object, "output_tokens", 0) or 0),
            reasoning_tokens=int(getattr(output_details, "reasoning_tokens", 0) or 0),
        )
        return ProviderResponse(
            provider=self.name,
            response_id=str(response.id),
            requested_model=request.model,
            resolved_model=str(response.model),
            output_text=str(response.output_text),
            raw_response=raw,
            usage=usage,
            status=str(response.status),
        )


def _anthropic_output(request: ProviderRequest, client: Any, model: str) -> ProviderResponse:
    response = client.messages.create(
        model=model,
        max_tokens=request.budget.max_output_tokens,
        system=request.system_prompt,
        messages=[{"role": "user", "content": request.user_prompt}],
        tools=[
            {
                "name": "grounded_investigation_answer",
                "description": "Return the grounded answer",
                "input_schema": request.output_schema,
            }
        ],
        tool_choice={"type": "tool", "name": "grounded_investigation_answer"},
    )
    block = next((item for item in response.content if getattr(item, "type", None) == "tool_use"), None)
    if block is None:
        raise ProviderPermanentError("missing_structured_output")
    output = json.dumps(block.input, sort_keys=True, separators=(",", ":"))
    raw = response.model_dump(mode="json")
    return ProviderResponse(
        provider="anthropic",
        response_id=str(response.id),
        requested_model=request.model,
        resolved_model=str(response.model),
        output_text=output,
        raw_response=raw,
        usage=TokenUsage(
            input_tokens=int(response.usage.input_tokens), output_tokens=int(response.usage.output_tokens)
        ),
    )


class AnthropicMessagesProvider:
    name = "anthropic"

    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        if not settings.anthropic_api_key:
            raise ValueError("Anthropic provider requires ANTHROPIC_API_KEY")
        self._client = client or Anthropic(api_key=settings.anthropic_api_key.get_secret_value(), max_retries=0)

    def generate(self, request: ProviderRequest) -> ProviderResponse:
        try:
            return _anthropic_output(request, self._client, request.model)
        except ProviderError:
            raise
        except Exception as exc:
            raise ProviderPermanentError(type(exc).__name__) from exc


class BedrockConverseProvider:
    name = "bedrock"

    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        self._client = client or boto3.client(
            "bedrock-runtime", region_name=settings.aws_region, endpoint_url=settings.aws_endpoint_url
        )

    def generate(self, request: ProviderRequest) -> ProviderResponse:
        try:
            response = self._client.converse(
                modelId=request.model,
                system=[{"text": request.system_prompt}],
                messages=[{"role": "user", "content": [{"text": request.user_prompt}]}],
                inferenceConfig={"maxTokens": request.budget.max_output_tokens},
                toolConfig={
                    "tools": [
                        {
                            "toolSpec": {
                                "name": "grounded_investigation_answer",
                                "description": "Return the grounded answer",
                                "inputSchema": {"json": request.output_schema},
                            }
                        }
                    ],
                    "toolChoice": {"tool": {"name": "grounded_investigation_answer"}},
                },
            )
        except (BotoCoreError, ClientError) as exc:
            raise ProviderTransientError(type(exc).__name__) from exc
        blocks = response["output"]["message"]["content"]
        tool = next((block["toolUse"] for block in blocks if "toolUse" in block), None)
        if tool is None:
            raise ProviderPermanentError("missing_structured_output")
        output = json.dumps(tool["input"], sort_keys=True, separators=(",", ":"))
        usage = response.get("usage", {})
        return ProviderResponse(
            provider=self.name,
            response_id=str(response.get("ResponseMetadata", {}).get("RequestId", "bedrock")),
            requested_model=request.model,
            resolved_model=request.model,
            output_text=output,
            raw_response=response,
            usage=TokenUsage(
                input_tokens=int(usage.get("inputTokens", 0)), output_tokens=int(usage.get("outputTokens", 0))
            ),
        )


def estimate_tokens(text: str) -> int:
    """Conservative provider-neutral preflight estimate used only for budget rejection."""
    return max(1, (len(text.encode("utf-8")) + 2) // 3)


def execute_with_retry(provider: LLMProvider, request: ProviderRequest) -> ProviderExecution:
    started = time.monotonic()
    decisions: list[dict[str, Any]] = []
    for attempt in range(1, request.retry.max_retries + 2):
        try:
            response = provider.generate(request)
            return ProviderExecution(
                response=response,
                attempts=attempt,
                latency_ms=int((time.monotonic() - started) * 1000),
                routing_decisions=tuple(decisions),
            )
        except ProviderTransientError as exc:
            decisions.append({"attempt": attempt, "decision": "retry", "error_code": type(exc).__name__})
            if attempt > request.retry.max_retries or time.monotonic() - started >= request.retry.timeout_seconds:
                exc.attempts = attempt
                exc.latency_ms = int((time.monotonic() - started) * 1000)
                raise
        except ProviderPermanentError as exc:
            exc.attempts = attempt
            exc.latency_ms = int((time.monotonic() - started) * 1000)
            raise
    raise ProviderPermanentError("unreachable_retry_state")


def build_provider(settings: Settings) -> LLMProvider:
    if settings.llm_provider == "openai":
        return OpenAIResponsesProvider(settings)
    if settings.llm_provider == "anthropic":
        return AnthropicMessagesProvider(settings)
    if settings.llm_provider == "bedrock":
        return BedrockConverseProvider(settings)
    return FakeLLMProvider(settings.llm_fake_mode)


def investigation_policy(settings: Settings) -> tuple[RetryPolicy, WorkflowBudget]:
    return (
        RetryPolicy(
            max_retries=settings.llm_investigation_max_retries,
            timeout_seconds=settings.llm_investigation_timeout_seconds,
        ),
        WorkflowBudget(
            max_input_tokens=settings.llm_investigation_max_input_tokens,
            max_output_tokens=settings.llm_investigation_max_output_tokens,
            max_concurrency=settings.llm_investigation_max_concurrency,
            max_cost_usd=settings.llm_investigation_max_cost_usd,
            daily_spend_usd=settings.llm_investigation_daily_spend_usd,
            input_usd_per_million=settings.llm_investigation_input_usd_per_million,
            output_usd_per_million=settings.llm_investigation_output_usd_per_million,
        ),
    )


def usage_cost_usd(usage: TokenUsage, budget: WorkflowBudget) -> float:
    return (
        usage.input_tokens * budget.input_usd_per_million + usage.output_tokens * budget.output_usd_per_million
    ) / 1_000_000
