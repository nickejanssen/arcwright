---
id: engineeringpractice.conventions.ai-contributions
namespace: engineering-practice
title: AI Agent Contribution Policy
owner: Nico Janssen
status: active
review_by: "2027-01-13"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

# AI Agent Contribution Policy

## Tool Allocation

**Copilot (inline):** Real-time assistance and small edits (single file, under 50 lines) while the human is at the keyboard. Use for: code completion, quick fixes, simple refactors.

**Claude Code:** Synchronous multi-file work requiring context reasoning and complex debugging. Use for: implementing specs, fixing bugs across modules, refactoring, writing tests. Suitable for tasks the human is actively supervising.

**Codex (cloud):** Delegated async work with explicit specs and clear
acceptance criteria. Use for independent execution and reversible research or
preparation. If a task requires a decision interview, creative collaboration,
facilitated live operation, or owner action, Codex must stop at the applicable
phase gate and wait for founder input.

## Requirements

**Spec-first:** Any task larger than a single function requires a spec in `/docs/specs/` before implementation. Specs must define acceptance criteria. Use the template.

**Plan-then-code:** Agent writes a plan (as prose or structured outline), human approves it, then code is written. No implementation without approval.

**Human collaboration classification:** Before planning or implementation,
declare the interaction profile and follow
`docs/conventions/human-collaboration.md`. Approval evidence must identify the
named decision, artifact, version, or phase that was approved.

**Tests with code:** Tests are written in the same commit/PR as the change, not in a follow-up. Tests must validate acceptance criteria from the spec. Focus areas: knowledge graph, arc transitions, safety, routing.

**Human review gate:** No PR merges to main without human review of the full diff. Automated checks (tests, linting, type checking) pass first, then human reviews.

## The decision gate

This applies to every AI, every game and every platform change. It covers advice, guides and requests to the founder as well as code.

**Before you set a number, add scope, or ask the founder to make or redo something:**

1. **Look it up.** Search the knowledge base and the decisions log, and ask the specialist that owns the subject. Say so if you found nothing. Then check how the best in the field solve it ("Look Outside First, Then Decide" in `AGENTS.md`).
2. **Label it.** *Decided* (name the decision), *Measured* (say what you measured) or *Guess* (say what would prove it). Never present a guess as advice.
3. **Name what the player would notice,** and the cost in money, usage, file size, load time and the founder's time. If the player would notice nothing, don't do it.
4. **Choose the smallest version that meets the bar.** Bigger, longer and more are not better by default.

**The founder's own creative work** (art, music, recordings, writing) is used as he delivered it. Do not edit, trim, convert, rewrite or make an altered copy without his yes. His eye and ear decide, not a measurement.

**When he finds a mistake:** fix that mistake, look for the same mistake elsewhere in the same work, and tell him every one you find. Do not start unrequested new work as the fix.

**How it is enforced**

- The pull request template asks for choices and evidence, the quality bar and usage. The "Decision gate" check fails a pull request that leaves them out or gives a *Decided* choice no source. Drafts are skipped.
- The check can only see that an answer is there. The reviewer tests whether it is true, and blocks on any unlabelled or unsupported choice.
- For work that never becomes a pull request, such as a guide or an artifact, put the labels in the work or in the reply.

**Why.** On 20 December 2026 an orchestrator told the founder his 30-second lobby loop should be 90 to 120 seconds. Nobody had looked it up, players would not have noticed, and the files would have been three to four times bigger. It then edited his track without asking. The rules against this already existed, but nothing checked them.

## LLM-Dependent Code

Prompts, model selection, routing decisions, and eval cases are product surface and require scrutiny. Changes to these components require:
- Full traceability (why this model for this task?)
- An ADR in `/docs/decisions/` if behavior shifts meaningfully
- Extra review attention; these changes affect product quality and cost

## Branch Hygiene

- One agent per feature branch at a time
- If two agents must touch overlapping files, serialize them: first agent merges, second agent pulls main and continues
- Avoid merge conflicts on shared files by coordinating with the human


