> GENERATED MIRROR, DO NOT EDIT BY HAND. The canonical source is `AGENTS.md` at the repository root. This file exists because GitHub Copilot code review reads `.github/copilot-instructions.md` but does not read `AGENTS.md` (per GitHub's custom-instructions support matrix). Everything below is a synchronized copy of `AGENTS.md`; when `AGENTS.md` changes, update this file to match. Role-specific contracts live in `docs/agents/` and `docs/skills/`. Path-scoped Copilot instructions live in `.github/instructions/`.

# Agent Operating Guide

## Project Overview

Arcwright is Layer 2 narrative runtime middleware that automates session facilitation without removing human authorship. It takes a human-authored arc definition and a group of real players, and produces a coherent, unrepeatable session experience at runtime. The platform powers Nightcap (murder mystery party game) at MVP and will support Monster RPG, enterprise team-building, and third-party developer experiences. Python engine, TypeScript SDK, GCP infrastructure, LiteLLM routing to Anthropic/Groq models.

## Architecture Principles (Non-Negotiable)

All work in this repository must comply with the Arcwright PRD and technical architecture. If a proposed implementation conflicts with one of the platform architecture principles below, the principle wins unless the founder explicitly overrides it with documented rationale.

1. Surface agnosticism
- The engine has no opinion about what displays its output.
- Never write rendering logic, UI assumptions, or surface-specific presentation code in `engine/`.
- The platform emits structured content events with context; surfaces decide whether to render them on phones, shared displays, browsers, voice, or future interfaces.

2. Human arc primacy
- AI is the runtime personalization layer, not the creative author.
- Every experience must have a human-designed arc that defines the structure, constraints, required moments, and allowed variation.
- AI generation is called only after the arc execution layer has resolved the current session state deterministically.
- LLMs compose narrative from resolved, structured state data; they do not manage, infer, or update canonical session state.
- State transitions must always be deterministic. Any feature that asks the AI to decide what happened in the session is an architecture violation and must be redesigned.

3. Configurable composition
- Arc elements may be either authored or generative, per element.
- Preserve the authored-versus-generative dial in schemas and implementation choices.
- Do not collapse an arc into all-authored or all-generative assumptions unless the spec for that arc explicitly says so.

4. Unified character model
- Human-controlled and AI-driven characters are the same platform object type.
- Character identity, personality profile, goals, knowledge state, and relationship graph belong in one shared model.
- Behavior source may differ, but the data model must stay unified.

5. Knowledge graph as first-class infrastructure
- Every session maintains a structured knowledge graph recording who knows what, when they learned it, and from whom.
- AI character responses must be constrained by character knowledge state.
- Knowledge state is mandatory platform infrastructure, not an optional add-on.

6. Cost-aware architecture from day one
- Model routing is task-type plus quality-tier based.
- Classification and safety tasks route to small, fast, low-cost models; generation tasks route to models appropriate for the required quality tier.
- Routing is budget-first by default. Do not default to the best available frontier model when a cheaper model meets the quality bar.
- Prompt caching is a named architectural requirement. Reused session context layers must be cached wherever the provider supports it.

7. Progressive proprietary infrastructure
- Launch on managed third-party AI services first.
- Replace components with proprietary or self-hosted infrastructure only when session volume, data quality, and economics justify the transition.
- Do not introduce foundation-model training or owned compute infrastructure into MVP scope.

8. Provider-agnostic model routing
- No platform operation may hardcode a dependency on any specific AI provider, model name, or model version.
- Every model call must route through the internal abstraction layer that maps task type and quality tier to the active model.
- No provider name or model string may appear anywhere outside `config/routing_table.json` and `engine/routing/router.py`. Treat any violation as a bug.
- **Scope of the two rules above:** they govern product code — `engine/`, `api/`, `sdk/`, `dashboard/`, `config/` — which is what `scripts/checks/provider_leak_check.py` scans. Development tooling that makes no platform model call is outside them: Claude Code agent definitions under `.claude/`, and the documentation-index configuration in `team-ai/`. A hardcoded model in shipped code costs commercial flexibility; one in a development tool costs a line to change. Recorded as D-B13; see `docs/specs/0089-team-ai-agent-architecture.md`.

## Implementation Guardrails

- Python owns arc execution, knowledge graph, character behavior, model routing, content safety, session state, migrations, and API logic.
- TypeScript owns the web SDK, dashboard rendering, event subscription, and player input submission logic.
- No arc execution logic crosses into TypeScript.
- FastAPI route handlers must stay thin: validate input, call engine functions, return responses. No arc logic in route handlers.
- Prefer scaffolding, interfaces, and configuration over speculative business logic unless the current task explicitly requires implementation.

## Key Engine Constraints

These five constraints are non-negotiable and may not be bypassed by arc configuration or by any client-specific instruction.

- Python 3.11+, no earlier.
- Arc execution logic stays in the Python engine; no arc logic in TypeScript.
- Knowledge state queries are mandatory before every AI character generation (non-negotiable).
- All provider and model names stay in `config/routing_table.json` and `engine/routing/router.py` only.
- Safety constraints are enforced at the engine layer; they cannot be bypassed by arc configuration.

## Documentation Structure

- `/docs/README.md`: documentation access rules, source-of-truth hierarchy, versioning policy, and AI-cost guidance
- `/docs/prd/`: product requirements (01-overview, 02-requirements, 03-scope, 04-non-goals)
- `/docs/architecture/`: technical architecture sections (01-overview through 15-development-guide)
- `/docs/story-bibles/`: canonical current story bibles with stable filenames and in-file version metadata
- `/docs/product/`: canonical product decision and open-question logs
- `/docs/decisions/`: Architecture Decision Records (ADR template, locked decisions from Chat 6a)
- `/docs/specs/`: implementation specifications (template provided; specs created per feature)
- `/docs/roadmap/`: milestone, epic, task, and manifest source of truth
- `/docs/conventions/`: coding standards, testing, AI contribution, cost policy
- `/docs/agents/`: development-role contracts (Product Steward, Planner, Spec Author, Scribe, and the operating-model README)
- `/docs/skills/`: reusable, platform-neutral role skills (Implementer, Reviewer, Architecture SME)
- `/docs/archive/notion-export/`: raw historical exports only; not canonical unless active docs are silent

## Before Starting Any Task

0. Read `/HANDOVER.md`: the short start-of-session brief on where things stand, where work lives, known issues, and choices that must not be "fixed". Add a dated log entry there after every merged pull request.
1. Read `/docs/README.md` for documentation routing, versioning, and AI-cost rules.
2. Read the relevant **PRD section** from `/docs/prd/` for product context.
3. Read the relevant **architecture section** from `/docs/architecture/` for design details.
4. Read the relevant **story bible** from `/docs/story-bibles/` for experience-specific product context.
5. Read or create a **spec file** in `/docs/specs/` using the template; the spec must define acceptance criteria.

## Documentation Versioning and AI-Cost Rules

- Active canonical docs use stable filenames. Do not create a new active file per version.
- Put version, status, last-updated date, and canonical path inside the file header.
- Use git history for previous versions. Use `/docs/archive/notion-export/` only for source recovery, conflict resolution, or when canonical docs are silent.
- Do not read or compare archived exports by default. That wastes AI credits and increases stale-context risk.
- Do not manually maintain duplicate `_all.csv` mirrors unless the task is explicitly about import reconciliation.
- For roadmap work, use `/docs/roadmap/index.json` to locate the relevant milestone, epic, or task before opening broader roadmap files.
- For product, roadmap, business, or story questions, answer from canonical current docs first: `/docs/prd/`, `/docs/architecture/`, `/docs/story-bibles/`, `/docs/product/`, `/docs/roadmap/`, `/docs/decisions/`, and `/docs/specs/`.
- Treat an answer from a knowledge-base subagent as a lead, not a finding. Before acting on one, check it against the source that owns the claim: task status on GitHub (`python scripts/roadmap_status.py`), whether code exists in the code, what merged or when in git. When looking for the code behind an architecture component, follow its `**Implemented by:**` line or search for the state it changes, not only the architecture's name for it.
- If canonical docs conflict, state the conflict with file paths and ask for direction before implementing.

## Use the Knowledge Base First, and Improve It Every Time

The founder, 15 December 2026 (D-199): "there should be an arcwright sme and overall AI harness and knowledge base we spent a lot of time and effort building up that you should be using. All of that should be getting better each time we use it." These rules apply to every session and every AI: Claude Code, Codex, Copilot and any other.

1. **Ask the harness before you write.** Before you answer a question, write a guide, brief a builder or plan work, ask the harness and check what it says:
   - **The knowledge base.**
     - In Claude Code, dispatch the owning domain SME. The SessionStart hook lists them, for example `playtest-ops-sme` and `product-roadmap-sme`.
     - Anywhere else, Codex included, run `python scripts/team_ai_cli.py search --root team-ai "<question>"`, and use the `arcwright-sme` skill in `.agents/skills/`.
   - **What the tooling actually does:** `python scripts/arcwright.py help`, `docs/toolkit/`, and the scripts themselves.
   - **The owning source.** Treat the harness's answer as a lead, and confirm it in the code, the tests, GitHub or the decisions log before you rely on it.
2. **Fix every miss.** When an SME or the search can't answer, answers wrongly, or misses a document that exists, fix the knowledge base in the same session:
   - the namespace routing, front matter or index in `team-ai/`;
   - plus an eval probe in `team-ai/evals/` that would have caught the miss.

   If it can't be fixed in that session, open a task record and an issue in the same turn (D-119). Never just work around a gap in silence.
3. **Write to the reader's goal, not the literal ask.** Every guide or instruction a person will follow needs:
   - a "start here" that routes each kind of reader, including people who already have things set up;
   - what you need before you start, and where to get it;
   - which folder and which window each command runs in;
   - what "it worked" looks like after each step;
   - the common failures, with their fixes.

   Check it against the code, have an independent reviewer read it as a beginner, and follow it once yourself before you call it done.
4. **Don't waste usage (D-196).** The cheapest route is to look first and get it right the first time. Rework after the founder catches a gap is the expensive path.
5. **Keep every AI chat small.** An AI rereads its whole chat at every step, so a long chat makes every later step cost more. One job per chat, one building chat at a time on each plan, and a fresh chat from pushed work when the chat gets long. The limits and the handoff steps are in `docs/conventions/ai-cost-policy.md`, "Keep AI chats small". Follow them in every tool.
6. **Pass the decision gate.** Before you set a number, add scope, or ask the founder to make or redo something: look it up, label it *Decided*, *Measured* or *Guess*, and name what the player would notice and what it costs. Choose the smallest version that meets the bar. Never alter the founder's own art, music, recordings or writing without his yes. A pull request check and the reviewer enforce this; see "The decision gate" in `docs/conventions/ai-contributions.md`.

## Look Outside First, Then Decide

The founder, 25 December 2026 (D-227, D-228). These rules apply to every session, every AI, and everyone working on Arcwright or any game built on it.

1. **Ask who has already solved it.** Before you design or build an answer to a problem, and again when a first fix fails, check how the best in the field solve it: shipped games, engines, platforms, published experts, and our named influences. Do it after the knowledge base and before you write code. A second failed fix on the same problem means stop and look outside.
2. **Adopt what works.** Use the proven pattern unless you can name why it does not fit here. Invent only when no pattern exists or the existing ones are flawed, and say which.
3. **Size the search to the problem.** A few minutes for a small fix; a proper comparison for anything many screens or systems will depend on.
4. **Show it.** In the spec, issue or pull request, say who you looked at, with links, what you adopted, and what you rejected and why. "Looked, found nothing" is a valid answer. Never present a guess about how someone else works as a fact.
5. **Let the panel settle your questions.** Before you take a question to the founder, ask what the experts, influences and personas whose field it touches would choose (`docs/roadmap/operations/nightcap-test-plan-and-report-card.md`, section 2, for Nightcap). Name them before you judge. If at least two thirds agree, go with their choice, and record who agreed, who did not, and why. If they do not agree, ask the founder and show him the split.
6. **What the panel is not.** It is the AI's own reading of those people, so label it *Inferred*. It is never the founder's approval. These still go to him: spending, his art, music, recordings and writing, player-facing words, rules and prizes, new dependencies, database, auth or AI prompt changes, inviting people, deleting work, and anything under Hard Rules. The architecture principles are not open to a vote.

## Who Does the Work: the Capability Ladder

The founder, 16 December 2026 (D-207): "Check if you can do it at our above our quality bar. If not, check if a connected service can do it at or above our quality bar. If not, check if a service exists that can meet our exceed our quality bar and ask me if i would be interested in checking it out. If not ask me if I can do it, but include context, specifics, instructions, and a clear ask." This applies to every session and every AI.

For any piece of work, go down this ladder and stop at the first step that meets the bar:

1. **Can you do it yourself, at or above the quality bar?** Then do it. The bar is in `HANDOVER.md` (north star and bar).
2. **Can a connected service do it at or above the bar?** Check `docs/conventions/approved-tools.md` and the tools in your session. Then use it, inside its spending rules: samples first, then one batch (D-196).
3. **Does a service exist that can?** Ask the founder whether he wants to look at it. Name it, say what it would do here, and give its cost and licence terms.
4. **Only then ask him to do it himself.** Give him the context, the specifics, step-by-step instructions, and one clear ask.

When you can't do something, say so plainly. He can connect other services. Never hand him a list of requests with no context behind them.

**Art and other assets follow the same ladder.** His Gemini drafts in the art inbox are the art direction, and they are good. Learn their style from them: palette, typefaces, panel style, the painted look and Vesper's appearance. Use a draft in the game only where it meets the bar and fits a real need on that screen. A character sheet, a concept map or a mood picture is reference material, never a game screen. Otherwise make, or request, new art in that style that does meet the need. Never draw a replacement from scratch, and never paste an image in as if it fixed the problem. Label any stand-in image in a mock-up as a stand-in.

## Product Scope Approval Rules

- Product-scope additions are not approved just because they appear in a story bible, PR description, chat summary, or branch diff.
- Durable approval evidence must live in canonical repo docs before an agent treats new product scope as build scope.
- Use `docs/product/decisions-log.csv` for product approval records.
- Add an ADR in `docs/decisions/` or an approved spec in `docs/specs/` when the decision affects roadmap sequencing, architecture, privacy, APIs, schemas, telemetry, or implementation behavior.
- Nightcap Continuity is approved v1.1 fast-follow scope only. It is recorded in D-051 and ADR `docs/decisions/0006-nightcap-continuity-v11.md`. Do not implement it as v1 MVP work unless a later approved spec explicitly changes that boundary.

## Coding Conventions

See `/docs/conventions/` for:
- `coding-style.md`: Python/TypeScript style, no fluff comments
- `testing.md`: unit tests written with changes, focused on knowledge graph, arc transitions, safety, routing
- `ai-contributions.md`: guidelines for agent work
- `ai-cost-policy.md`: cost awareness principles
- `approved-tools.md`: every approved tool and platform (Claude Code, Codex, GitHub, ElevenLabs, Gemini and others): status, when to use it, how to reach or install it, best and worst uses. Read it before choosing a tool or briefing a builder. Never waste usage on any platform (D-196).

## Commands

**Python (engine + API):**
```bash
pip install -r requirements.txt
pytest engine/tests/                    # Run unit tests
pytest evals/runners/test_routing_evals.py -q
python -m ruff check engine api
python -m ruff format --check engine api
```

**TypeScript (SDK + Dashboard):**
```bash
cd sdk && npm install && npm run typecheck && npm run build
cd dashboard && npm install && npm run typecheck && npm run build
```

**Database:**
```bash
alembic upgrade head                    # Apply migrations
alembic revision --autogenerate -m "description"  # Create migration
```

## Workflow Expectations

1. **Write a plan** before implementing. Use planning tools or create a plan file in your workspace.
2. **Get plan approved** before implementation. Do not implement without approval.
3. **Write tests as part of changes**, not after. Tests must validate acceptance criteria from the spec.
4. **Run all checks locally** before claiming done: tests pass, types check, linting passes.

## Human Collaboration Contract

Before planning or implementation, classify the task using
`docs/conventions/human-collaboration.md`: independent execution, decision
interview, creative collaboration, facilitated live operation, or a
combination.

- A task is not independent when completion depends on founder taste, intent,
  private knowledge, risk tolerance, external action, or observed feedback.
- For non-independent work, ask one focused question at a time. Prefer
  interactive multiple-choice controls with a recommendation and free-form
  input. Use a clearly explained numbered-choice fallback only when the client
  cannot render controls.
- Explain every artifact, why it matters, what is fixed or open, how to review
  it, what needs attention, and what follows approval.
- Use low-cost intermediate artifacts before full UI, art, narrative,
  gameplay, or tuning implementation.
- Rehearsals and playtests pause at preparation, preflight, walkthrough,
  live-session, debrief, and remediation gates.
- Plan approval, direction approval, artifact approval, phase go-ahead, final
  sign-off, and durable decision recording are separate approvals.
- Never infer founder approval from silence, PR creation, review activity, or
  prior general approval.
- Work is never left only in chat. Anything found that needs doing becomes a roadmap task record and a GitHub issue in the same session, in the standard format in `docs/roadmap/operations/working-model.md` (D-119).
- If founder input is unavailable, continue reversible research only, then
  stop before making a choice or starting dependent implementation.
- In every reply to the founder, follow the Founder Communication Style
  section of `docs/conventions/human-collaboration.md`: conclusion first, plain
  words, evidence labelled, candid recommendations, next steps tracked.

## Hard Rules (Requires Explicit Approval)

- **Cross-module changes**: changes affecting multiple engine/ submodules need design review.
- **New dependencies**: any package.json or requirements.txt changes.
- **Schema or migration changes**: database changes require migration and review.
- **Prompt or eval suite changes**: safety, routing, or telemetry signal changes.
- **Secrets or auth**: anything touching Firebase, API keys, or credential handling.

## Logging Architecture Decisions

When a decision affects multiple components or represents a significant trade-off:

1. Create `/docs/decisions/NNNN-decision-name.md` using the template (Status, Context, Decision, Consequences, References).
2. Surface the decision to the human with a short summary and link to the decision file.
3. Reference the ADR in relevant spec or architecture files.
4. Update `/docs/decisions/README.md` index if adding a new numbered decision.

## Agent-Local Files: Do Not Commit

Directories like `.claude/`, `.codex/`, `.cursor/`, and similar tool metadata dirs contain a mix of:
- **Project-level config** (for example, `.codex/environments/`): may be intentionally tracked.
- **Local-only state** (session files, per-user settings, generated indexes): must never be committed.

Rules for every agent working in this repo:
- Do not create, modify, stage, commit, or delete files inside `.claude/`, `.codex/`, `.cursor/`, or any similar tool-local directory unless explicitly asked.
- Exception: these `.claude/` paths are intentionally tracked and may be changed
  when a task calls for it:
  - `.claude/agents/team-ai-*.md` — generated by `team-ai emit`; never edit by
    hand, always regenerate
  - `.claude/agents/implementer.md`, `.claude/agents/reviewer.md` — hand-authored
  - `.claude/commands/*.md` — hand-authored slash commands
  - `.claude/settings.json` — permissions and hook registration
  No other path under `.claude/` may be created, modified or committed.
- Treat those directories as local workspace state, not product code.
- Before every commit, run `git status` and verify that no agent-local files appear in the staged list.
- If `git status` shows untracked or modified files in these directories, leave them untracked and call them out to the human; do not clean them up automatically.
- Do not include agent-local files in commits or PRs.
- Leave pre-existing local files that are unrelated to the current task alone; call them out rather than cleaning them up.
