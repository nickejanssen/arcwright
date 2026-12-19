---
id: engineeringpractice.superpowers.plans.2026-12-18-issue-721-sleuth-economy
namespace: engineering-practice
title: Issue 721 Approved Sleuth Economy Build Plan
owner: Nico Janssen
status: active
review_by: "2027-01-31"
sensitivity: internal
source: authored
tags: [nightcap, economy, aw-442, sudden-death, tip-offs]
supersedes: []
---

# #721 Sleuth economy build plan

**Gate:** Approved by the founder on 18 December 2026 ("Approved", [#721](https://github.com/nickejanssen/arcwright/issues/721#issuecomment-7842620670)). Independent implementation of D-212 to D-214, with a decision interview for the sudden-death game. Sources: [#721](https://github.com/nickejanssen/arcwright/issues/721), `docs/product/decisions-log.csv`, `docs/design/fun-redesign/sleuth-economy-simulation.md`, `nightcap/economy/case-1a-presets.json` (S-on overrides, not baseline A), architecture 3.10 and specs 0093/0094.

## Decision before build

When multiple players solve, only those players enter sudden death. Example (invented): Ava, Bo and Cy solve; Dee watches. The best score wins, or the tied leaders play one more attempt and share the win if still tied (D-187). **Founder decision (18 December 2026):** "It should be a different game long term so that we dont repeat minigames in the same game. For now it can be pin precision as a placeholder" ([#721](https://github.com/nickejanssen/arcwright/issues/721#issuecomment-7842481138)). Retain the existing pin-precision bindings for this build. The permanent mechanic must be distinct from the evening's regular games under D-167; AW-448 ([#729](https://github.com/nickejanssen/arcwright/issues/729)) tracks that separate design and approval. The simulation models face-off outcomes, not a specific game. The policy and approval are recorded in D-212 and spec 0094. The founder approved this plan after choosing the placeholder.

## Proposed changes and acceptance tests

| Rule | Current code and proposed change | Verification |
|---|---|---|
| 6 starting sleuths, 1 per win, Battle of Wits pays 1 | `nightcap/agency-race-1a.arc.json` already sets `choice_config.budget: 6` and all three current reward bindings to 1. `engine/session/choices.py::budget_allowance` adds saved grants. Assert parity with S-on (four paid games in the planned lineup); confirm the fourth binding with L3b/L4b, including Battle of Wits as finale. No 2-sleuth or face-off reward. | `engine/tests/test_choices.py`, `test_mini_game_reward.py`; new economy integration tests check opening balances, each ordinary win, and no finale premium. |
| A tie for first pays nobody | `engine/session/mini_game_reward.py::grant` currently pays every `run_winners` top-tier member unless everyone ties. Add explicit unique-winner reward policy in `engine/mini_games/models.py` and the authored bindings, with backwards-compatible snapshot default. Preserve standing and the existing grant ledger/private outbox semantics. | `test_mini_game_reward.py`: unique winner +1, partial and full first-place ties zero, persisted balances, repeated tick/reload and prior grants. |
| Sudden death for every multi-solver result | `engine/session/endgame.py::resolve_endgame` calls `winner.py::decide_winners` which currently ranks solvers by earlier mini-games. Add an authored endgame policy (legacy arc default retained) and return pending contenders for every solver when enabled. Reuse `closing.py::tie_break_players`, `_attempt_leaders`, `_enter_winner`, `mini_game_phase.py` and the current conditional contest bindings. Give multi-solver pending results a distinct reason. Existing no-solver/closest rules stay as specified. | `test_theory_check.py`, `test_endgame_resolution.py`, `test_precision_ending.py`: two and three solvers regardless of previous standings, non-solvers excluded, replay only tied leaders, second tie shared, single solver and closest/no-solver unchanged, cancellation/recovery and private result tests. |
| One free random unsearched place for each trailing player before hunts 2, 3 and 4 | No runtime Tip-off found. `choices.py::_ledger`, `offered`, `choose` and `phases.py::_enter` own paid choices and phase entry. Add opt-in authored beat configuration in `engine/arc/models.py`. Under existing session lock, resolve recipients by fewest saved mini-game reward sleuths (all tied eligible); pick uniformly from currently accessible globally unvisited place openers without case-truth or proof weighting. Persist the selection once per recipient/hunt using existing decision and concept-grant infrastructure, deliver privately via the existing outbox, charge zero and record the visit. No eligible places means no award. Use reproducible session-scoped selection so resume/retry cannot reroll or double-grant. | `test_choices.py` and new economy integration tests: tied last including all-level, global searched-place exclusion, no locked/unavailable places or questions, zero spend, no hidden-proof weighting, no candidates, retries and reload, correct private knowledge/event. |

## Integration and handoff

- Extend `engine/tests/test_endgame_headless.py` or add dedicated economy journey tests using synthetic case data: 2 and 4 players join, four paid games, hunts and Tip-offs, final report, three-way solver tie at four seats, second attempt/shared outcome, and recap. Assert ledger amounts against S-on and no solution leakage. Run only focused Python tests locally; hosted CI runs all required checks. Validate docs with `node team-ai/runtime/dist/cli.js validate-kb --instance team-ai`.
- Open mini-game PRs #723, #724 and #727 were inspected. #723 overlaps the arc, `test_agency_race_1a.py` and handover; sequence authored edits after it lands or coordinate with the orchestrator. Do not modify active port files or their tests. The current arc has only three paid games; the fourth slot is owned by L3b/L4b. Keep round-flow screens, copy and new presentation for L4b (including pending solver verdict reason and Tip-off card); record those integration notes in the build PR. The full four-game acceptance test depends on that lineup.
- Update specs 0093/0094 and architecture 3.10 with approved policies; preserve legacy arcs/runs and existing private ledger grants. Cross-module configuration change requires design approval as part of this plan. No DB migration, dependencies, spending, private case content or model calls. Stage only task files. Open build PR for exact-head Codex review, green CI and zero unresolved threads; Claude merges. Live sofa play remains a separate gate.
