---
id: engineeringpractice.superpowers.plans.2026-12-06-aw-407-narration-without-ready
namespace: engineering-practice
title: AW-407 Narration Without Ready Taps
owner: Nico Janssen
status: active
review_by: "2027-03-06"
sensitivity: internal
source: authored
tags: [aw-407, nightcap, playtest]
supersedes: []
---

# AW-407 Narration Without Ready Taps Implementation Plan

**Status:** Founder-approved on 6 December 2026. The founder wrote "Approved" in this Codex chat in response to the request to approve the plan, including the timed narration change across `engine/arc` and `engine/session`.

**Goal:** Play Vesper’s narration and story scenes through without asking anyone to tap. Preserve the waits where players make choices, get ready for mini-games, and file reports.

**Spec:** [AW-407 task](../../roadmap/tasks/AW-407-vesper-narration-plays-on-without-i-m-ready-taps.md), [#630](https://github.com/nickejanssen/arcwright/issues/630), D-191 in the [decision log](../../product/decisions-log.csv), and [spec 0093, Part C](../../specs/0093-engine-spine-for-the-thin-version.md#part-c-rounds-that-move-by-rule).

**Architecture:** Add an opt-in `advance: "timed"` mode for authored scenes, bridges, and recaps. Use the phase’s existing saved deadline to advance. Keep current defaults and host-paced modes available to other arcs. The engine reports who is waiting and when the deadline is due. The dashboard stages the text and renders the controls that apply.

**Approval needed:** The proposed implementation touches `engine/arc` and `engine/session`, so this plan needs explicit cross-module approval before code. This design extends an authored arc option. It uses the existing database schema, API response fields, and pause/resume mechanism.

## Scope checked on main

- The Case 1a opening, how-to-play scene, round scenes, and bridges have 180-second backstops. The rules in `engine/session/phases.py` let everyone tapping Ready end these phases sooner. The phone offers that tap in `EyesUpPhone`, and `StoryTv` draws the ready list.
- The closing scene and postmortem recap are explicitly host-paced. Include their narration in the timer change. Keep the engine's current order and the conditions for reaching each closing step. AW-409 owns the Last Call explainer, winner messaging, and whether an unsolved case reveals the solution.
- Keep the existing choice readiness and mini-game and Last Call rules-card gates, the mechanics' own turn and completion rules, and the report's lock-in. Keep host pause, resume, and deliberate skip controls. Keep the existing host controls on accusation and result screens that are outside narration.

## 1. Make timed narration advance in the engine

- [ ] Add fail-first tests in `engine/tests/test_room_pacing.py` and use the existing phase fixtures. Parameterize `scene`, `bridge`, and `recap`. Assert the engine lets each finish at its stored deadline with zero ready taps, reports an empty waiting list before then, and never advances early on a current ready request. Test pause and resume with the same remaining time. Keep the tests for legacy default and host-paced arcs.
- [ ] Extend `PhaseDefinition.advance` in `engine/arc/models.py` with `"timed"`, allowed on those three phase kinds only. In `engine/session/phases.py`, update `_host_paced`, `_due_reason`, `mark_ready`, and `round_view` to agree on timed narration. Reuse the existing persisted deadline and stale-request guard. Confirm `choices`, mini-game and report briefings still wait for eligible players or their existing backstop, and that report filing still uses its existing locks.
- [ ] Opt the Case 1a narration into the mode in `nightcap/agency-race-1a.arc.json`. Use the pre-M1 pacing as a starting point for the rehearsal: 30 seconds for round scenes, 10 for bridges, 60 for the closing scene, and 20 for recap. Trial the new opening and how-to-play scenes at 30 seconds. These are starting settings to check for legibility, including time to read the final page. Retain authored text and use invented narrative in test fixtures. Document the new mode in spec 0093 Part C.

## 2. Keep the screens in step with the engine

- [ ] Add dashboard tests using `dashboard/tests/pacing-screens.test.tsx`. Check that a timed story shows its lines on the TV without displaying a ready list or offering an “I’m ready” control on the phone. Assert the existing choice and rules-card controls still appear where the engine is waiting, with the existing ready confirmation.
- [ ] Update `dashboard/src/screens/round/StoryTv.tsx` and `dashboard/src/screens/round/EyesUpPhone.tsx` to use the engine’s existing waiting and host-paced data. Keep the existing text staging and layout for automatic playback. Verify that the closing scene and recap take their automatic renderer paths. Keep selection and transition rules in Python.
- [ ] Run the focused engine pacing and dashboard tests first, followed by required checks. Run one live local rehearsal with a TV view and two phone views using invented or locally permitted content. Confirm both players can watch the story without touching their phones, that the choices and rules-card waits still work, and that a closing narration completes without host paging. Keep screenshots and private case wording local. Record the actual coverage if the environment blocks a live run.

## Acceptance and handoff

| Acceptance criterion | Evidence required |
| --- | --- |
| No narration or scene needs a tap | Fail-first engine tests, dashboard control checks, and the live no-input start and closing passage |
| Player actions still wait as before | Focused tests for choices, the mini-game and Last Call briefings, and report lock-in |
| One live run confirms both | Record the surfaces used and which story and action transitions were observed |

One implementation PR for #630. Use one Codex Sol child with a narrow brief. Start at Low for inspection and favor Medium for the phase-transition change or any ambiguous regression. Use a separate reviewer for the transition tests. Leave AW-408 and AW-409 for their own plans. AW-406 remains open for the original playtest evidence, with the two reproduced wrong-room paths already fixed on main.

## Founder changes, 7 December 2026 (D-194)

These replace the values above: recap is 30 seconds, resuming restarts timed narration with its whole time, and the live run waits until AW-406 to AW-412 are all done.
