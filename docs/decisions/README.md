---
id: productroadmap.decisions.readme
namespace: product-roadmap
title: Architecture Decision Records (ADRs)
owner: Nico Janssen
status: active
review_by: "2027-02-02"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

# Architecture Decision Records (ADRs)

This directory contains decisions that shape the technical platform. Each ADR captures a decision, the context that required it, and its consequences.

## Structure

- Use sequential numbering: `0001-use-python-statemachine.md`, `0002-chose-postgresql.md`
- Follow the ADR format (see `0000-template.md`)
- Status: Proposed → Accepted → Superseded (if replaced by a later decision)

## Adding a New ADR

1. Copy `0000-template.md` to the next sequential number: `000N-{decision-slug}.md`
2. Fill in all sections (Status, Context, Decision, Consequences, References)
3. Use present tense in decision statement: "We use X because..."
4. Be concise - aim for a single page or two
5. Link to related decisions and open questions in the header
6. Once approved, update status from "Proposed" to "Accepted"
7. If a decision is replaced, create a new ADR and mark the old one "Superseded"

## How ADRs Relate to Other Documents

- **To specs**: An ADR decides technology/approach; specs detail what to build
- **To architecture**: ADRs accumulate to form the architecture document
- **To PRDs**: ADRs may respond to product requirements or constraints
- **To product logs**: Product decisions and open questions live in `docs/product/`; implementation-shaping technical decisions should also become ADRs here

## Consulting ADRs

When proposing changes:
1. Check existing ADRs to understand past decisions
2. Reference relevant ADRs in your new proposal
3. If overriding a decision, create a superseding ADR explaining why

## Current ADRs

- `0001-scaffolding-audit.md` - repository scaffold audit against the technical architecture
- `0002-harness-scenario-execution-contract.md` - AW-111 scenario execution contract for participants, preflight validation, and payload scope
- `0003-nightcap-web-experience-runtime.md` - AW-202 Nightcap web experience runtime and Arcwright integration contract
- `0004-pacing-telemetry-outcome-events.md` - AW-207 append-only pacing trigger and outcome telemetry contract
- `0005-l1-hard-stop-boundary.md` - AW-208 deterministic L1 safety boundary and blocked-generation return contract
- `0006-nightcap-continuity-v11.md` - approved Nightcap Continuity v1.1 fast-follow scope and v1 MVP boundary
- `0007-m2-exit-harness-and-nightcap-eight-beats.md` - AW-214 bundles the Nightcap eight-beat encoding that AW-205 deferred and lands the M2 headless exit harness
- `0008-content-event-type-layering.md` - AW-215 splits ContentEvent classification into a closed platform `category` enum and an open game-defined `event_type` string
- `0009-mini-game-runtime-boundary.md` - AW-249 separates reusable deterministic mini-game contracts from Nightcap presentation and records the v1 behavioral and clue fallback boundaries
- `0010-nightcap-gameplay-pivots-post-playtest.md` - post-playtest gameplay pivots for Nightcap
- `0011-single-cloudrun-service-at-mvp.md` - AW-269 defers arcwright-worker from initial cloud deploy automation until the inter-service communication mechanism is resolved
- `0012-authorial-intent-obligations-continuity-evals.md` - adopts authorial intent block, narrative obligations model with reveal-readiness signal, and continuity evals from the dissertation-draft comparison; defers post-generation continuity classifier and host rollback to open questions
- `0013-nightcap-couch-race-v1-launch-target.md` - Couch Race (competitive-investigator couch game, AI-suspect killer) becomes the Nightcap v1 launch target; killer-among-players becomes the Imposter Variant; interrogation becomes shared platform capability
- `0014-structured-interaction-resolution.md` - AW-282 authored interaction resolution and public/private event boundary
- `0015-nightcap-leverage-advantages-sabotages.md` - AW-287 generic resource/effect engine capability for Nightcap Leverage advantages and sabotages; Call Their Bluff replaced by Make Them Wait in the v1 launch set
- `0016-aw283-claim-ledger-schema.md` - AW-283 claim ledger gets dedicated claims/contradiction_flags tables instead of the generic events table, since claims are the platform's headline mechanic and a hot-path gameplay query, not incidental telemetry
- `0017-narrator-slot-resolution-and-wrapper-dressing.md` - Vesper refrain slots resolve via two mechanisms: location/time promoted to structured case-truth fields (fairness depends on them), while pure aesthetic dressing (drink, stage_name, tier, weather, etc.) moves to a per-wrapper dressing pack seeded from the moodboards; preserves the case model's arc-agnostic field-name policy and changes zero narrator lines
- `0018-mini-game-orchestration-and-execution-adapters.md` - accepted browser-first mini-game orchestration, non-destructive adaptation, composable placement, and capability-negotiated execution and trust boundary; supersedes ADR 0009
- `0019-minigame-readiness-execution-gated-on-ownership-reconciliation.md` - D-100 holds all mini-game readiness execution at the merged browser golden path until three conflicting records agree on who owns the remaining AW-285 scope and the AW-286 mutual dependency is broken; the owner itself is an open founder call, since resolved by ADR 0020
- `0020-aw-286-owns-remaining-couch-race-integration.md` - D-101 assigns the remaining AW-285 scope (six-beat mini-game integration, privacy and device checks, audiovisual polish) to AW-286 and reclassifies the mini-game readiness program as a supplier rather than a gate; breaks the AW-286 circular dependency and frees Rehearsal 1 from platform work
- `0021-minigame-readiness-program-deferred-until-after-rehearsal-1.md` - D-102 defers the whole mini-game readiness program until after AW-286 Rehearsal 1 has run and been debriefed, keeping scope capped at the merged browser golden path and redirecting capacity to the Couch Race content path (AW-277 to AW-280, AW-290, AW-291)
- `0022-resolved-case-persistence.md` - D-103 persists the resolved case in six normalized tables with real foreign keys, extending ADR-0017 which authorized only the anchor shape; follows the ADR-0016 dedicated-table precedent and makes the alibi contradiction an integrity-enforced join, at the cost of growing AW-290 well past its recorded size
- `0024-kb-front-matter-backfill-via-team-ai-adopt.md` - Proposed: backfills machine-readable front matter (status, namespace, owner, review_by) onto the ~470 docs/ files that had none, via the external team-ai adopt tool under founder interactive review; awaiting founder approval
- `0025-provider-credential-mapping-owned-by-router.md` - `engine/routing/router.py` becomes the single provider-keyed credential map (provider id to env var, plus its deploy slot); `scripts/rehearsal.py` derives nothing and asks the router instead, and the local preflight now accepts either a provider's own env var or its provider-neutral deploy slot, matching what the router already does at runtime
- `0026-build-what-is-unique-adopt-the-rest.md` - D-114: build only what makes Arcwright unique (deterministic story state, the knowledge graph, knowledge-constrained characters, pacing, fairness checks, play records) and adopt existing technology for screens, animation, voices, story-writing tools, graph drawing, hosting and payments; replace an adopted tool only for a missing feature, cost or a strong purpose; free first with a $50 monthly ceiling
- `0027-timed-mini-games-end-by-their-own-rules-and-a-stall-backstop.md` - D-163 and AW-376: a timed mini-game ends by its own rules; a step unchanged for twice its time cancels the run as `stalled`; version 1a's mini-game limit becomes a 600-second last resort with a 10-second result hold; Battle of Wits plays to a winner with lives

- `0028-recover-lobby-joins-and-resume-without-generation.md` - AW-368: durable seat retries and locked lobby capacity, with authored resume text when generation fails
- `0029-mini-game-package-version-history.md` - AW-380: keep each saved mini-game version playable alongside the existing manifest
- `0030-mini-game-bundle-budgets.md` - D-217: 30 KB gzipped for each mini-game, 250 KB for the whole bundle

## Current Decision Categories

- **Technology choices**: Python, PostgreSQL, python-statemachine, LiteLLM
- **Architecture patterns**: Event-driven, knowledge graph, content safety layers
- **Scope decisions**: MVP vs. H2, schema-clean design, build paths
- **Design choices**: Character model, session state, pacing engine

