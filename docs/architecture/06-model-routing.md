---
id: modelrouting.architecture.06-model-routing
namespace: model-routing
title: AI Model Routing Layer
owner: Nico Janssen
status: active
review_by: "2026-11-17"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

> Source: Project knowledge artifact 07-Technical-Architecture-v1.3
> Last synced: 2026-05-21
> This file is the canonical source. Edit it here through a pull request; the Notion export it was first synced from is historical.

# AI Model Routing Layer

## 6.1 What the Routing Layer Is

Think of the routing layer as a traffic controller for every AI call the platform makes. Instead of the rest of the engine knowing which AI provider to use and how much it costs, all AI calls pass through one place: `engine/routing/router.py`. That file reads a configuration table, picks the right model for the job, and makes the call. Everything else in the engine only knows the task type and quality level it needs. The routing layer handles the rest.

This matters for three reasons. First, AI pricing and model quality change frequently; a routing table update is a config file change, not a code deployment. Second, if a provider has an outage, the fallback logic is in one place. Third, when Arcwright eventually fine-tunes its own models and wants to route some calls to them, that transition happens entirely inside the routing layer. No other code changes.

## 6.2 The Provider-Agnostic Contract

**Implemented by:** `engine/routing/router.py::route_generation`, `engine/routing/router.py::resolve_model_key`, `engine/routing/logging.py::generate`.

Every component in the engine that needs an AI call follows the same contract:

```python
# What callers do:
response = await router.generate(
    task_type="character_dialogue",
    quality_tier="standard",      # or "premium"
    messages=[...],               # assembled prompt
    temperature=0.7
)

# What they never do:
# import anthropic
# litellm.acompletion(model="claude-haiku-4-5-20251001", ...)
```

No provider name, model name, or API key reference appears outside `router.py` and `routing_table.json`. If this rule is violated anywhere in the codebase, that is a bug.

## 6.3 Task Type Taxonomy

Every AI call belongs to exactly one task type. The taxonomy is fixed at MVP; new task types can be added for new arc types without changing existing routing logic.

| Task type | What it does | Latency priority | Quality need | Cost tier |
| --- | --- | --- | --- | --- |
| `character_dialogue` | Generates in-character speech and action | Medium | High | Medium/High |
| `narrative_generation` | Narrator text, scene descriptions, clue prose | Medium | High | Medium/High |
| `pacing_decision` | Determines whether and how to intervene in session flow | Low | Low | Very low |
| `knowledge_inference` | Reasons about what a character might infer from their knowledge state | Low | Medium | Low/Medium |
| `safety_classification` | Classifies content against arc policy before generation | High (blocks generation) | Specialized | Very low |
| `killer_assignment` | One-shot at session start: assigns killer and calibrates behavior profiles | Low | Medium | Low |
| `narrator_bridge` | Short recap on session resume | Low | Medium | Low |

## 6.4 Quality Tier Selection

Most task types have two quality tiers: `standard` (faster, cheaper) and `premium` (more capable, more expensive). The tier for `character_dialogue` and `narrative_generation` is determined dynamically by the `dramatic_tension_score` from the pacing engine:

```python
def resolve_quality_tier(
    task_type: str,
    session_state: SessionState,
    arc_config: ArcDefinition
) -> str:
    if task_type in ("character_dialogue", "narrative_generation"):
        if session_state.dramatic_tension_score >= arc_config.pacing_config.premium_threshold:
            return "premium"
    return "standard"  # default for all other task types and below-threshold tension
```

The effect: the most capable model is deployed precisely when the session is at its most dramatically charged, and standard-tier models handle the quieter moments. This produces higher quality where it matters and lower cost everywhere else.

## 6.5 Fallback Behavior

**Implemented by:** `engine/routing/router.py::resolve_fallback_model_key`.

LiteLLM handles provider-level fallbacks natively. The routing table supports a `fallback` key per task type and tier:

```json
{
  "character_dialogue": {
    "standard": "anthropic/claude-haiku-4-5-20251001",
    "standard_fallback": "groq/llama-3.3-70b-versatile",
    "premium": "anthropic/claude-sonnet-4-6",
    "premium_fallback": "anthropic/claude-haiku-4-5-20251001"
  }
}
```

If the primary model call fails (provider outage, rate limit, timeout), LiteLLM automatically retries against the fallback. The session continues. Fallback activations are logged to `events` with `event_type = "routing_fallback"` so the founder can see which providers are causing fallback pressure.

## 6.6 Cost Tracking

**Implemented by:** `engine/routing/router.py::compute_cost`.

Every generation call logs to `generation_logs` immediately on completion: model used, input tokens, output tokens, latency, and computed cost in USD. Cost is calculated from a rates table embedded in `router.py` and updated when provider pricing changes.

```python
# After every successful generation call:
await log_generation(
    session_id=session_id,
    task_type=task_type,
    quality_tier=tier,
    model_used=model_key,
    latency_ms=latency,
    input_tokens=usage.prompt_tokens,
    output_tokens=usage.completion_tokens,
    cost_usd=compute_cost(model_key, usage),
    tension_score=session_state.dramatic_tension_score
)
```

The dashboard aggregates this table to show per-session AI cost, per-arc cost average, and the real-time cost consumed by an active session. This is the founder's primary tool for monitoring gross margin per session and identifying which arc elements drive cost spikes.

### How to see why a model call failed during a game

The engine log has one `model_call` line for every attempt at a model call, whether it worked or not. When running a game locally, that is `engine.log`. Search it for `outcome=failure`.

| Field | What it says |
|---|---|
| `session` | The session the call belonged to |
| `task`, `tier` | Task type and quality tier. A `safety_classification` line is the check that runs in front of another task |
| `route`, `model` | `primary` or `fallback`, and the routing-table model that was tried |
| `outcome` | `success` or `failure` |
| `tokens_in`, `tokens_out`, `cached_tokens` | Token counts. Empty on a failure |
| `latency_ms` | How long the attempt took |
| `est_cost_usd` | From `compute_cost`. It does not discount cached tokens, so it is an upper bound |
| `error` | Failures only: the exception class, such as `AuthenticationError` or `Timeout`. The message is never logged, because a provider's message can echo the prompt |
| `shown_instead` | Failures only: what the room got instead, such as the fallback model's reply, the authored resume line, or no reply |

A rescued call is two lines: `route=primary outcome=failure`, then `route=fallback outcome=success`. Ending a session writes one `session_cost` line with the number of successful calls, tokens in and out, and estimated cost.

Neither line carries a prompt, an output or anything a player typed, and neither depends on `CONTENT_LOGGING_ENABLED`.

## 6.7 Prompt Caching

Anthropic supports prompt caching with a 90% discount on cache hits. Two caching opportunities exist in every Nightcap session:

**Arc definition cache:** the arc definition, character schemas, and knowledge rules are identical across all sessions of the same arc. These are passed in the system prompt and eligible for caching once the cache warms on the first call.

**Character profile cache:** within a session, a character's identity, personality, and base goals are stable. Only the knowledge state and social pressure components change between calls. Structure prompts to place stable content first (cache-eligible) and dynamic content last (appended fresh).

Prompt caching is configured through LiteLLM's cache_control headers. Estimated impact on per-session cost at MVP: 20-35% reduction on `character_dialogue` calls where the system prompt is reused within the session.

## 6.8 Horizon 2 Upgrade Path

At MVP: LiteLLM in-process. One Python library, zero additional infrastructure.

At H2 (if warranted): LiteLLM Proxy Server deployed as a separate Cloud Run service. Reasons to trigger this upgrade:

- Multiple Arcwright services (API worker, engine worker, future services) need centralized model routing with shared rate limit management
- Enterprise customers require data residency guarantees that need routing-layer enforcement
- The Tier 2 fine-tuning transition requires routing some calls to Arcwright-hosted models, and centralized routing makes this cleaner to manage

The upgrade is a deployment change, not a code change. The `router.py` abstraction layer is identical in both configurations; only the target URL changes from the in-process LiteLLM SDK to the proxy endpoint.

