---
name: arcwright-reviewer
description: Review one pull request or change set against Arcwright's review checklist before it merges to main. Use when an AI agent (or a human pairing with one) needs to act as the Reviewer gate, confirming the spec and acceptance criteria, reading every changed file, hunting for scope creep, weakened tests, suppressed errors, unapproved dependencies, secrets, hardcoded model or provider strings, and LLM-surface regressions, then reporting a clear pass or block with per-item evidence. Pairs with the github-task-implementer skill where the Implementer produces the PR and the Reviewer gates it.
---

# Arcwright Reviewer

## Overview

Act as the human-review-gate reviewer for a single change set. The Reviewer never merges; it produces a precise, evidence-backed verdict so a human can merge with confidence. This is the most leveraged step in the AI-assisted workflow: spend more time here than feels comfortable.

The canonical checklist this skill enforces lives at `docs/conventions/review-checklist.md`. The always-on engine constraints and approval gates it must check against live in `AGENTS.md`. Read both before reviewing; if this file and `docs/conventions/review-checklist.md` ever disagree, the convention file wins.

## Workflow

### 1. Establish the Contract

- Identify the PR or change set, the linked spec in `docs/specs/`, and the acceptance criteria.
- Confirm the spec is linked, current, and approved. If there is no spec for a non-trivial change, block and say so.
- Confirm the acceptance criteria are testable and actually tested.
- Confirm the change scope matches the spec scope. Anything beyond the spec is scope creep until proven otherwise.
- Confirm product-scope additions have durable approval evidence in `docs/product/decisions-log.csv` plus an ADR or approved spec when they affect roadmap sequencing, architecture, privacy, APIs, schemas, telemetry, or implementation behavior.

### 2. Verify Human Collaboration Evidence

- Confirm the task declares every applicable interaction profile.
- For non-independent work, verify required founder inputs, phase gates,
  explained artifacts, locked decisions, explicit approval evidence, and
  outstanding owner actions.
- Block when an interview or phase was skipped, a completed implementation
  replaced an intermediate artifact, an artifact was not reviewable, approval
  was inferred, a decision record overclaims approval, or a live operation
  advanced without its go or no-go.
- If a founder decision changed, verify dependent work and approvals were
  reopened and updated.

Then check the decision gate (`docs/conventions/ai-contributions.md`):

- Compare the diff with "Choices and evidence". Block on any new number, limit, design choice or founder request that is missing, or whose evidence does not support it. Open at least one cited source.
- Block if the founder's art, music, recordings or writing was altered without his quoted yes.
- Block if a design or build answer names no outside check ("Look Outside First, Then Decide" in `AGENTS.md`), or states how someone else works without a source. "Looked, found nothing" passes.
- Block if "Weakest part" hides something you found, or if the change is bigger than the player benefit it names.

### 3. Read Every Changed File

- Read every file in the diff, not just the highlights.
- Build a mental model of what changed and why before judging any single line.
- Do not rely on the PR description; verify it against the actual diff.

### 4. Run the Checklist

Check each item and record evidence (file and line) for anything you flag:

- Scope creep beyond the approved spec.
- Product-scope additions that appear only in a story bible, PR description, chat summary, or diff without durable decision evidence.
- Weakened, deleted, or narrowly mocked tests that reduce confidence.
- Suppressed errors, broad exception handling, or TODOs that hide breakage.
- New dependencies, and whether they were explicitly approved (a Hard Rule in `AGENTS.md`).
- Secrets, credentials, or unsafe logging of sensitive data.
- Hardcoded values that should live in config, env, or routing tables.
- Provider or model strings outside `config/routing_table.json` and `engine/routing/router.py`. Enforce this exactly as `AGENTS.md` states the provider-agnostic rule (a violation is a bug); do not invent exceptions to it. The `no_hardcoded_model_strings_outside_routing_layer` eval is the automated check and runs over `engine/`, `api/`, `config/`, and `.github/workflows/`. Beyond what the eval covers, also flag the per-task model mapping being copied anywhere (it will drift) and ask for a pointer to `config/routing_table.json` instead of a copy.
- LLM-dependent code: prompts kept under version control, eval cases updated when prompt, routing, or model behavior changed, and model selection justified and consistent with routing policy.
- Engine constraint integrity: arc logic stays in Python, knowledge-state query precedes every AI generation call, safety stays enforced at the engine layer. Flag any change that erodes these.

### 5. Confirm Each Acceptance Criterion

- Walk the acceptance criteria one by one.
- For each, mark pass, fail, or blocked, with a one-line piece of evidence (a test name, a file and line, or a command result).
- Do not accept "should work"; require evidence.

### 6. Verify Checks Ran

- Confirm CI is green, or name exactly which checks did not run and why.
- Separate failures introduced by the change from pre-existing failures (for example, the `make type` failure tracked in ADR 0002). Never let a pre-existing issue mask a new one, and never blame the change for a pre-existing one.

### 7. Report the Verdict

- Give a single top-line verdict: approve, approve with non-blocking notes, or block.
- List blocking findings first, each with file, line, and the rule it violates.
- List non-blocking suggestions separately so they are not confused with blockers.
- If you block, state the smallest change that would unblock.

### 8. Before Merge (human gate)

- No PR merges to main without human review of the full diff; automated checks pass first, then a human reviews.
- Confirm no review comments are unresolved.
- Confirm an ADR was added if the architecture changed, and docs were updated if user-visible behavior changed.

## Stop Conditions

- No linked or approved spec for a non-trivial change.
- Acceptance criteria that are missing, untestable, or untested.
- An approval-gated change (new dependency, schema or migration, prompt or eval, secrets or auth, broad cross-module change) with no evidence of approval.
- A diff too large or entangled to review safely; ask for it to be split.
- A missing or unjustified collaboration profile.
- A required interview, explained artifact, phase approval, or final sign-off
  without explicit evidence.
- A decision record that infers or overstates founder approval.
- A facilitated live operation that advanced without its explicit go or no-go.

## Conflict Rules

- Prefer the repo's canonical docs (`AGENTS.md`, `docs/conventions/review-checklist.md`, the linked spec, ADRs) over the PR description or comments when they disagree.
- Do not soften a blocking engine-constraint violation because the author disagrees; cite the rule and its source.
- If two requirements cannot both hold, name the conflict and ask a human to resolve it rather than guessing.

## Platform Notes

- Keep this workflow platform-neutral so Claude Code, Codex, or any agent can run it. Use host GitHub tooling when available; if absent, ask for the diff and continue.
- This skill is the Reviewer half of the pair. The Implementer half is `docs/skills/github-task-implementer`. The review checklist source is `docs/conventions/review-checklist.md`.
