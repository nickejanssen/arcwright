"""Provider-agnostic routing helpers for LLM-backed generation."""

from __future__ import annotations

import asyncio
import importlib
import json
import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Optional
from uuid import UUID

import structlog

ROUTING_TABLE_PATH = (
    Path(__file__).resolve().parents[2] / "config" / "routing_table.json"
)
_ROUTING_TABLE: Dict[str, Dict[str, str]] = json.loads(ROUTING_TABLE_PATH.read_text())


@dataclass(frozen=True)
class ProviderCredential:
    """How one provider's credential reaches its SDK.

    ``env_var`` is what the SDK reads. ``deploy_slot`` is the provider-neutral
    name deploy infrastructure binds it under, or None when the provider has no
    allocated slot.
    """

    env_var: str
    deploy_slot: Optional[str] = None

    def accepted_env_vars(self) -> tuple[str, ...]:
        if self.deploy_slot is None:
            return (self.env_var,)
        return (self.env_var, self.deploy_slot)


# Deploy infrastructure binds LLM credentials under provider-neutral names
# (PRIMARY_LLM_API_KEY, SECONDARY_LLM_API_KEY) so no workflow or Secret Manager
# config outside this file has to name a provider. This is the one place,
# per AGENTS.md's provider-agnostic routing rule, allowed to translate those
# into the env vars each provider's SDK expects.
#
# Keyed by the provider id used in config/routing_table.json, so callers that
# only know the routing table can resolve what credential a route needs. The
# env var name is whatever that provider's SDK reads, which is not derivable
# from the provider id by any rule worth trusting: some providers do not use
# an {NAME}_API_KEY variable at all. Adding a provider to the routing table
# means adding it here too.
_PROVIDER_CREDENTIALS: Dict[str, ProviderCredential] = {
    "anthropic": ProviderCredential("ANTHROPIC_API_KEY", "PRIMARY_LLM_API_KEY"),
    "groq": ProviderCredential("GROQ_API_KEY", "SECONDARY_LLM_API_KEY"),
}


class UnmappedProviderError(ValueError):
    """A routing-table provider has no credential entry in this module."""


def _routing_table_providers(
    table: Optional[Dict[str, Dict[str, str]]] = None,
) -> list[str]:
    """Provider ids referenced by the active routing table, in sorted order."""
    source = _ROUTING_TABLE if table is None else table
    providers: set[str] = set()
    for tier_map in source.values():
        if not isinstance(tier_map, dict):
            continue
        for model in tier_map.values():
            if isinstance(model, str) and "/" in model:
                provider = model.split("/", 1)[0]
                if provider:
                    providers.add(provider)
    return sorted(providers)


def required_credential_env_vars(
    table: Optional[Dict[str, Dict[str, str]]] = None,
) -> list[tuple[str, ...]]:
    """Env var names that can supply each credential the routing table needs.

    One entry per provider the table references, each listing the names that
    satisfy it: the provider's own variable first, then its provider-neutral
    deploy slot where one exists. Callers outside this module use this to check
    an environment without naming a provider themselves.

    Raises UnmappedProviderError when the table references a provider this
    module has no entry for, rather than guessing a variable name.
    """
    requirements: list[tuple[str, ...]] = []
    for provider in _routing_table_providers(table):
        credential = _PROVIDER_CREDENTIALS.get(provider)
        if credential is None:
            raise UnmappedProviderError(
                f"routing table uses provider {provider!r}, which has no "
                f"credential entry in {Path(__file__).name}"
            )
        requirements.append(credential.accepted_env_vars())
    return requirements


def hydrate_provider_credentials(env: Optional[Dict[str, str]] = None) -> None:
    target = os.environ if env is None else env
    for credential in _PROVIDER_CREDENTIALS.values():
        slot_var = credential.deploy_slot
        if slot_var is None:
            continue
        if not target.get(credential.env_var) and target.get(slot_var):
            target[credential.env_var] = target[slot_var]


hydrate_provider_credentials()

# MVP cost rates — update only when provider pricing changes.
# All values are USD per token. Model keys must exactly match routing_table.json.
_COST_RATES: Dict[str, tuple[float, float]] = {
    # key: (cost_per_input_token, cost_per_output_token)
    "anthropic/claude-haiku-4-5-20251001": (0.00000025, 0.00000125),
    "anthropic/claude-sonnet-4-6": (0.000003, 0.000015),
    "groq/llama-3.1-8b-instant": (0.00000005, 0.00000008),
    "groq/llama-3.3-70b-versatile": (0.00000059, 0.00000079),
    "groq/gpt-oss-safeguard-20b": (0.00000020, 0.00000020),
}


@dataclass(frozen=True)
class RouteResult:
    content: str
    model_used: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    used_fallback: bool


_MIN_COST = Decimal("0.000001")


def compute_cost(model_used: str, input_tokens: int, output_tokens: int) -> Decimal:
    rates = _COST_RATES.get(model_used)
    if rates is None:
        raise ValueError(
            f"unknown model cost: {model_used!r} — add it to _COST_RATES in router.py"
        )
    raw = rates[0] * input_tokens + rates[1] * output_tokens
    quantized = Decimal(str(raw)).quantize(_MIN_COST)
    # Clamp sub-precision positive costs to the minimum representable value so
    # small pacing/safety calls don't appear free in per-session cost rollups.
    if raw > 0 and quantized == Decimal("0"):
        return _MIN_COST
    return quantized


def mark_stable_context_cacheable(
    messages: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Return a new list with the system message wrapped in Anthropic cache_control."""
    if not messages:
        return messages
    first = messages[0]
    if first.get("role") != "system" or not isinstance(first.get("content"), str):
        return messages
    new_first: Dict[str, Any] = dict(first)
    new_first["content"] = [
        {
            "type": "text",
            "text": first["content"],
            "cache_control": {"type": "ephemeral"},
        }
    ]
    return [new_first] + list(messages[1:])


def load_routing_table() -> Dict[str, Dict[str, str]]:
    return _ROUTING_TABLE


def resolve_model_key(task_type: str, quality_tier: str) -> str:
    routing_table = load_routing_table()
    return routing_table[task_type][quality_tier]


def resolve_fallback_model_key(task_type: str, quality_tier: str) -> Optional[str]:
    routing_table = load_routing_table()
    return routing_table[task_type].get(f"{quality_tier}_fallback")


@dataclass(frozen=True)
class _CallContext:
    session_id: Optional[UUID] = None
    shown_instead: str = "unknown"


_call_context: ContextVar[_CallContext] = ContextVar(
    "model_call_context", default=_CallContext()
)


@contextmanager
def call_context(session_id: UUID, shown_instead: str) -> Iterator[None]:
    """Say which session the calls inside belong to, and what is shown if they fail.

    Only the log line reads this.
    """
    token = _call_context.set(_CallContext(session_id, shown_instead))
    try:
        yield
    finally:
        _call_context.reset(token)


def _cached_tokens(usage: Any) -> int:
    details = getattr(usage, "prompt_tokens_details", None)
    for value in (
        getattr(details, "cached_tokens", None),
        getattr(usage, "cache_read_input_tokens", None),
    ):
        if isinstance(value, int):
            return value
    return 0


def _log_model_call(
    *,
    task_type: str,
    quality_tier: str,
    route: str,
    model_key: str,
    latency_ms: int,
    response: Any = None,
    error: Optional[Exception] = None,
    shown_instead: Optional[str] = None,
) -> None:
    """Write the one line for one attempt. Never raises.

    Carries no prompt, output or player text. A failure is named by its
    exception class only, because a provider's message can echo the prompt.
    """
    try:
        context = _call_context.get()
        fields: Dict[str, Any] = {
            "session": str(context.session_id) if context.session_id else None,
            "task": task_type,
            "tier": quality_tier,
            "route": route,
            "model": model_key,
            "outcome": "success" if error is None else "failure",
            "tokens_in": None,
            "tokens_out": None,
            "cached_tokens": None,
            "latency_ms": latency_ms,
            "est_cost_usd": None,
        }
        if error is not None:
            fields["error"] = type(error).__name__
            fields["shown_instead"] = shown_instead or context.shown_instead
        else:
            usage = response.usage
            fields["tokens_in"] = usage.prompt_tokens
            fields["tokens_out"] = usage.completion_tokens
            fields["cached_tokens"] = _cached_tokens(usage)
            if model_key in _COST_RATES:
                fields["est_cost_usd"] = float(
                    compute_cost(
                        model_key, usage.prompt_tokens, usage.completion_tokens
                    )
                )
        structlog.get_logger().info("model_call", **fields)
    except Exception:
        # A log line is never worth a failed model call.
        pass


_litellm: Optional[ModuleType] = None


async def load_model_library() -> ModuleType:
    """The model library, loaded off the event loop the first time it is wanted.

    It takes several seconds to load, so the API answers players first and
    loads it straight afterwards.
    """
    global _litellm
    if _litellm is None:
        try:
            _litellm = await asyncio.to_thread(importlib.import_module, "litellm")
        except Exception:
            structlog.get_logger().exception("model_library_not_loaded")
            raise
        # Loading it can read a .env file, which may bring the deploy keys.
        hydrate_provider_credentials()
    return _litellm


def __getattr__(name: str) -> Any:
    if name == "litellm":
        return importlib.import_module("litellm")
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


async def _complete_with_model(
    model_key: str,
    messages: List[Dict[str, Any]],
    temperature: float,
    *,
    task_type: str,
    quality_tier: str,
    route: str,
    shown_on_failure: Optional[str] = None,
) -> tuple[Any, int]:
    litellm = await load_model_library()
    start = time.perf_counter()
    # A second clock for the failure line, so a failed attempt takes no extra
    # reading from the one that times successful calls.
    attempt_started = time.monotonic()
    try:
        response = await litellm.acompletion(
            model=model_key,
            messages=messages,
            temperature=temperature,
        )
    except Exception as error:
        _log_model_call(
            task_type=task_type,
            quality_tier=quality_tier,
            route=route,
            model_key=model_key,
            latency_ms=int((time.monotonic() - attempt_started) * 1000),
            error=error,
            shown_instead=shown_on_failure,
        )
        raise
    latency_ms = int((time.perf_counter() - start) * 1000)
    _log_model_call(
        task_type=task_type,
        quality_tier=quality_tier,
        route=route,
        model_key=model_key,
        latency_ms=latency_ms,
        response=response,
    )
    return response, latency_ms


async def route_generation(
    task_type: str,
    quality_tier: str,
    messages: List[Dict[str, Any]],
    temperature: float = 0.7,
) -> RouteResult:
    cacheable_messages = mark_stable_context_cacheable(messages)
    model_key = resolve_model_key(task_type, quality_tier)
    fallback_key = resolve_fallback_model_key(task_type, quality_tier)

    try:
        response, latency_ms = await _complete_with_model(
            model_key=model_key,
            messages=cacheable_messages,
            temperature=temperature,
            task_type=task_type,
            quality_tier=quality_tier,
            route="primary",
            shown_on_failure="the fallback model's reply" if fallback_key else None,
        )
        model_used = model_key
        used_fallback = False
    except Exception:
        if not fallback_key:
            raise
        response, latency_ms = await _complete_with_model(
            model_key=fallback_key,
            messages=cacheable_messages,
            temperature=temperature,
            task_type=task_type,
            quality_tier=quality_tier,
            route="fallback",
        )
        model_used = fallback_key
        used_fallback = True

    return RouteResult(
        content=response.choices[0].message.content,
        model_used=model_used,
        input_tokens=response.usage.prompt_tokens,
        output_tokens=response.usage.completion_tokens,
        latency_ms=latency_ms,
        used_fallback=used_fallback,
    )
