---
id: arcexecution.architecture.03-arc-execution
namespace: arc-execution
title: Arc Execution Engine
owner: Nico Janssen
status: active
review_by: "2027-02-01"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

> Source: Project knowledge artifact 07-Technical-Architecture-v1.3
> Last synced: 2026-05-21
> This file is the canonical source. Edit it here through a pull request; the Notion export it was first synced from is historical.

# Arc Execution Engine

The arc execution engine is the core of the platform. It takes an arc definition and a live session, advances the session through designed beats, enforces authored constraints, triggers AI generation at configured points, and emits content events. It does not render anything. It does not know what a TV or phone is. It produces a stream of `ContentEvent` objects and session state updates.

## 3.1 StateChart Architecture

**Implemented by:** `engine/arc/arc_state.py::build_arc_state_chart_class`, `engine/arc/arc_state.py::ArcStateChart`.

Each session instantiates one `ArcStateChart`, a subclass of `python-statemachine`'s `StateChart`. The chart represents the arc's beat graph: states are beats, transitions are arc progressions, guards are authored entry and exit conditions.

```python
from statemachine import StateChart, State

class NightcapArcChart(StateChart):
    # Nightcap's eight authored Story Circle beats.
    arrival = State(initial=True)
    body = State()
    opening_move = State()
    dig = State()
    thread = State()
    reckoning = State()
    close = State()
    truth = State(final=True)

    body_revealed = arrival.to(body)
    investigation_opens = body.to(opening_move)
    deeper_investigation = opening_move.to(dig)
    thread_found = dig.to(thread)
    accusation_pressure = thread.to(reckoning)
    final_convergence = reckoning.to(close)
    truth_revealed = close.to(truth)
```

The example above is Nightcap-specific. It is not a platform beat-count rule. Nightcap uses the eight Story Circle beats defined in `docs/story-bibles/nightcap-murder-mystery.md` Section 4. Other arcs define their own beat graphs; Monster RPG uses `arc_structure: emergent` with no fixed beat count.

Runtime conditional transitions use `cond=` guards. Example: the engine does not advance to Nightcap's `truth` beat until the accusation meets the minimum evidence threshold defined in the arc definition. If a host forces early reveal, the guard is bypassed via a host-privileged event, logged as a pacing intervention.

## 3.2 Beat Graph Model

Beat graphs support four structural patterns:

| Pattern | Implementation | Example use |
| --- | --- | --- |
| Linear sequence | `state_a.to(state_b)` | Introduction to investigation |
| Branching | Multiple transitions from one state with `cond=` guards | Investigation extends vs. early reveal |
| Convergence | Multiple sources to one target | Different investigation paths all reach reveal |
| Loop | Transition back to earlier state | Re-investigation if accusation fails |

All four patterns are native to python-statemachine v3.0. No custom graph traversal code is required.

Arc definitions specify the beat graph as `beat_graph: dict[str, list[str]]` (beat_id to valid next beat_ids) plus `entry_conditions` and `exit_conditions` per beat. The StateChart class is generated at session start from the arc definition, not written statically per arc. This means new arcs require only a new arc definition JSON file, not a new StateChart subclass.

### Generic exit-condition evaluation contract

The engine derives the initial beat and evaluates all exit/entry conditions generically from the arc definition — it never hardcodes beat IDs or condition names:

- **Initial beat**: `arc_definition.beats[0].beat_id` is the initial state for every arc. The session service and harness runner both read this value from the arc definition at runtime; no fallback constant exists.
- **Transition guards**: the guard for each transition evaluates `source_beat.exit_conditions` and `target_beat.entry_conditions` as string keys in the session context. A condition is satisfied when its key maps to `True` in the context. The engine never interprets condition names — it only checks their boolean state.
- **Beat-level gates**: optional per-beat constraints (e.g., minimum player count) are encoded as fields on `BeatDefinition` and evaluated generically by the guard logic. No beat ID string may appear in guard or transition code.

Any engine code that references a beat ID by name (such as `"arrival"` or any other arc-specific beat name) is an architecture violation.

## 3.3 Pacing Engine

**Implemented by:** `engine/arc/pacing.py::compute_dramatic_tension_score`, `engine/arc/pacing.py::evaluate_pacing_interventions`.

The pacing engine runs as a single asyncio background task per session. It computes a `dramatic_tension_score` (0.0 to 1.0) on a configurable interval (default: 30 seconds) and drives all pacing decisions from that one score.

**dramatic_tension_score computation:**

```python
class DramaticTensionScore:
    """Weighted composite of four session signals. Weights are arc-configurable."""
    def compute(self, session: SessionState, config: PacingConfig) -> float:
        time_pressure = self._time_in_beat_score(session, config)     # rises as beat ages
        action_rate   = self._player_action_rate(session)              # falls when players stall
        suspicion     = self._correct_suspicion_confidence(session)    # rises as killer identified
        clue_coverage = self._clue_distribution_completeness(session)  # rises as clues dealt

        return (
            config.w_time     * time_pressure  +
            config.w_action   * action_rate    +
            config.w_suspicion * suspicion     +
            config.w_coverage * clue_coverage
        )
```

Weights (`w_time`, `w_action`, `w_suspicion`, `w_coverage`) are stored in `pacing_config` inside the arc definition. Nightcap's default weights are a design choice that will require iteration during playtesting; the architecture supports weight adjustment without code changes.

**Intervention thresholds (all read from the single score):**

| Condition | Threshold | Action | Model route |
| --- | --- | --- | --- |
| Score falls below `stall_threshold` (default 0.25) | Players have stalled | Inject clue or narrator prompt | `pacing_decision` resolved by routing table |
| Score rises above `misdirection_threshold` (default 0.80) and remains below `premium_threshold` | Players solving too quickly | Inject red herring via a character whose behavior has been too transparent | `narrative_generation` resolved by routing table |
| Score reaches or exceeds `premium_threshold` (default 0.85) | Peak dramatic moment | Upgrade character dialogue to `premium` quality tier for this beat | `character_dialogue / premium` resolved by routing table |

Threshold evaluation is mutually exclusive. Premium quality upgrade takes precedence over misdirection so a peak dramatic moment is not undercut by injecting a red herring. The third row is the architectural benefit of unification: when tension is highest, the routing table automatically serves premium-tier character dialogue without any explicit provider-specific call-site code. The score is the quality tier signal.

`dramatic_tension_score` is logged to the `events` table on every pacing poll as `event_type = "tension_update"` with `payload.score` and `payload.beat_id`. Player-facing stall and misdirection interventions log `event_type = "pacing_intervention"` with `trigger_type`, `tension_score_at_trigger`, and `beat_id`. Their 60-second follow-up result is logged as a separate append-only `event_type = "pacing_intervention_outcome"` with `outcome_resumed_within_60s`. Premium quality upgrades do not emit pacing intervention events because there is no resumed-activity outcome for a quality-tier change. These events are Telemetry signal 2 (pacing intervention triggers/outcomes) from the PRD minimum set. The continuous score log is also a Tier 2 training signal: it captures the shape of tension across a session's arc.

## 3.4 Generative vs Authored Execution

Each element in an arc definition is flagged as `authored` (fixed) or `generative` (AI-driven at runtime). The engine treats these differently:

| Element type | Authored execution | Generative execution |
| --- | --- | --- |
| Beat structure | Executed as defined; cannot be overridden by AI output | N/A (beats are always authored) |
| Character identity | Served from arc definition | N/A |
| Killer assignment | N/A | Resolved through the assignment interface; v1 uses constrained-random assignment with the session player list and character profiles |
| Character personality | Served from arc definition (base profile) | Behavior_profile augmented at session start with group-specific calibration |
| Clue content | Optional authored clue text | AI-generates clue text calibrated to assigned character |
| Plot twist | N/A | Injected by pacing engine when misdirection threshold crossed |
| Narrator dialogue | Optional authored beats | AI-generates narrator dialogue for all generative beats |

The engine enforces authored constraints regardless of generative output. If the arc defines that `reveal` cannot be entered before beat three, the transition guard blocks it regardless of what the AI generates or what players do. Authored constraints are not suggestions.

## 3.5 Character Behavior Commitments

Six commitments from Decision 13, with implementation approach:

| Commitment | Implementation |
| --- | --- |
| Stochastic generation | Each AI character response call uses `temperature=0.7` (configurable per arc); deterministic output is explicitly rejected. Two calls to the same prompt produce different responses. |
| Initiative scheduler | Background asyncio task per AI character. Each character has a configurable `initiative_interval` in their `behavior_profile`. When the interval fires without player input to that character, the character acts unprompted (speaks, moves, reacts). |
| NPC-NPC interaction first-class | AI characters can be targeted at each other, not only at players. The behavior engine accepts `target_character_id` on generation calls; NPC-NPC exchanges are generated with both characters' knowledge states and relationship graphs in the prompt. |
| Goal pursuit drives behavior | Each character's `behavior_profile.goals` list is injected into every generation prompt as a constraint block. Character responses are generated to advance or conceal their goals, not to be generically helpful. |
| Per-character behavior_profile | `behavior_profile JSONB` column on `characters` table. Stores: personality traits, communication style, goals, secrets, tells (behavioral signals of guilt or nervousness), and relationship dispositions toward each other character. |
| Arc-level non-determinism | The arc's `generative_elements.killer_assignment` is resolved through the assignment interface. Nightcap v1 uses constrained-random assignment. The seed is stored in session state for replay and persistence. Two identical player groups can produce different killers across sessions. |

## 3.6 Session Coordinator Loop

**Implemented by:** `engine/session/service.py::SessionService.advance_live_session_on_input`, called from `engine/characters/service.py::CharacterService.submit_input`; pause and resume in `engine/session/service.py::SessionService.pause_session` and `engine/session/service.py::SessionService.resume_session`. Realised as an input-driven service method rather than a long-running coroutine with its own event queue: the beat advances when validated player input arrives.

The session coordinator is an asyncio coroutine that runs for the lifetime of each session. It:

1. Instantiates the `ArcStateChart` from the arc definition.
2. Starts the pacing engine background task.
3. Starts per-AI-character initiative scheduler tasks.
4. Listens on a session event queue for: player input events, host commands, pacing triggers, character initiative triggers, and arc beat transition signals.
5. For each event: evaluates guards, executes transition if valid, triggers generative elements configured for the new beat, emits resulting `ContentEvent` objects to the session event bus.
6. Handles session interruption: on disconnect or host pause, snapshots full session state to `arc_beat_states` and `knowledge_states` tables. On resume, restores state and resumes the coordinator from the saved beat.

The coordinator never blocks. All AI generation calls are `await`-ed as asyncio tasks. Long-running generation does not stall the event queue.

## 3.7 Nightcap Arc: Execution Flow Summary

| Phase | Beat | Key generative triggers | Content events emitted |
| --- | --- | --- | --- |
| Arrival | `arrival` | Character personality augmentation, opening narrator dialogue, optional mini-game setup | Shared display: setting; phones: character cards with private background |
| Body | `body` | Murder discovery or reveal, initial clue surfacing | Shared display: disruption; phones: private character reactions |
| Opening Move | `opening_move` | Investigation starts, early clue generation | Phones: private clues; shared display: group events |
| Dig | `dig` | Puzzle-gated clue access, narrator prompts, pacing interventions | Phones: puzzle and clue events; shared display: group acknowledgments |
| Thread | `thread` | Evidential clue synthesis, misdirection or bridge generation | Phones: targeted clues; shared display: synthesis cues |
| Reckoning | `reckoning` | Accusation pressure, standing shifts, balance checks | Shared display: accusation mechanics; phones: private prompts |
| Close | `close` | Final convergence and reveal readiness checks | Shared display: closing tension; phones: final private context |
| Truth | `truth` | Killer confession narrative and full evidence accounting | Shared display: reveal scene; phones: outcome summary |

## 3.8 Authorial Intent and Narrative Obligations (ADR-0012, post-M6)

Adopted in `docs/decisions/0012-authorial-intent-obligations-continuity-evals.md`.
Implementation is sequenced post-M6 under epic M5-H; this section records the
architectural contract so schema and engine work land against a stable design.

**Authorial intent block.** Arc definitions may declare an optional
`authorial_intent` block: `theme`, `tone`, and `emotional_targets` (a list of
`{beat_id, target_tension, note}` entries validated against the arc's beat
graph). When present, the block is injected into generation context assembly
as a static, cacheable context layer, and the pacing engine compares the live
`dramatic_tension_score` against the declared per-beat target. Intent is
generation context and telemetry comparison only: it never overrides
deterministic state transitions and it is never interpreted by the engine
beyond validation. Contract details: `docs/specs/0064-aw-270-authorial-intent-block.md`.

**Narrative obligations.** The engine tracks narrative obligations (authored
setups registered from the arc definition at session start, and any
pacing-engine misdirection injection, which auto-creates a record) as durable
rows in the `obligations` table (see `docs/architecture/supplemental-schemas.md`).
Only deterministic engine paths mutate obligation state; AI output never
creates or resolves an obligation directly. The session context exposes
`all_mandatory_obligations_resolved`, which arcs may reference in
`exit_conditions` exactly like any other condition key under the generic
evaluation contract in Section 3.2. The engine never interprets the key name.
Contract details: `docs/specs/0065-aw-271-narrative-obligations-model.md`.

## 3.9 Reusable Mini-games and Placement Policies

Arcwright stores destination-neutral reusable mini-game packages and
non-destructive destination adaptations. A human-authored arc declares
composable placement policies. A policy may require an exact authored moment,
constrain eligibility to a beat or story window, delegate bounded selection to
Arcwright, allow an authenticated host or future player request, or combine
those grants. The package never decides where it runs, and Arcwright never
receives more placement authority than the designer grants.

The coordinator evaluates only allowlisted public canonical facts. It
intersects active anchors, authority grants, eligibility expressions,
recurrence, exact adaptation and package versions, negotiated capabilities,
content readiness, and fallback availability. Selection uses a registered
deterministic strategy such as authored order or session-seeded rotation.
Selection, reason, versions, profiles, and resolved snapshot are persisted
before execution. Re-evaluation of the same state returns the original
invocation.

Hosting, execution, result authority, presentation, and distribution negotiate
independently. Initial profiles support local browser preview, managed browser
transcript validation, authenticated external browser authority, and legacy
closed Python mechanics. Profile negotiation cannot load arbitrary code or
silently downgrade result authority. Arcwright owns invocation lifecycle,
replay, result validation, and bounded consequence dispatch across profiles.

Static `MiniGameBinding` remains a read-only compatibility path while arcs
migrate. A beat cannot use both legacy bindings and placement policies. New
authoring writes placement policies only.

A future player-requested grant requires a separately approved authenticated,
session-bound, idempotent game-owned policy. Currency names, prices,
deductions, refunds, and UI are never inferred by this engine contract.

Contracts: `docs/specs/0077-mini-game-registration-and-story-opportunities.md`
through `docs/specs/0079-mini-game-results-consequences-theme-and-telemetry.md`.

## 3.10 Per-player Choice Budget and Mini-game Reward

**Implemented by:** `engine/session/choices.py::budget_allowance`, `engine/session/choices.py::remaining_budget`, `engine/session/mini_game_reward.py::grant`, `engine/session/winner.py::decide_winners`.

The arc file sets one budget per participant for the whole session
(`choice_config.budget`), and unspent budget carries to later beats. A mini-game
binding's `reward.to` selects the recipients. `top_ranked` pays the top tier
when it distinguishes players; `sole_winner` pays only a unique first place.
Remaining budget is the base allowance plus saved grants minus saved costs.
`choice_config.free_look_beats` opts specific choices phases into a catch-up
look: each player tied for fewest prize investigations receives an accessible,
random, globally unvisited place choice at zero cost if one exists. The server
persists the ordinary choice and batch under the session lock, using a
session-scoped seed and no case-truth weighting.
`solver_tie_break` selects the legacy mini-game standing rule or the authored
conditional two-attempt contest for multiple solvers. Games choose their own
player-facing terminology.

The contract is owned by `docs/specs/0093-engine-spine-for-the-thin-version.md`,
Part D. Economy values for a particular game are tuned outside the engine, with
`scripts/economy_simulation.py`.
