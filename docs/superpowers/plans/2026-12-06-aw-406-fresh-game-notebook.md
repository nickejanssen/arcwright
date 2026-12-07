---
id: engineeringpractice.superpowers.plans.2026-12-06-aw-406-fresh-game-notebook
namespace: engineering-practice
title: AW-406 Fresh Game Notebook Investigation and Fix Plan
owner: Nico Janssen
status: active
review_by: "2027-03-06"
sensitivity: internal
source: authored
tags: [aw-406, nightcap, playtest]
supersedes: []
---

# AW-406 Fresh Game Notebook Investigation and Fix Plan

**Status:** Founder-approved on 6 December 2026 in the Codex orchestration chat. The founder wrote "Approved" in response to the review request and then authorized implementation by a Codex child agent.

**Goal:** Find why the notebook was already full at the start of round 1 and prove a fresh case 1a notebook starts empty without losing findings on a legitimate rejoin.

**Architecture:** The phone renders the player's holdings. Arcwright owns which findings the player holds in each session. Trace the normal launch, join, and notebook flow to find the first point that carries the wrong state, then fix that point.

**Tech stack:** Existing Python host, FastAPI, Arcwright session engine, and React dashboard tests.

**Spec:** [AW-406 task](https://github.com/nickejanssen/arcwright/blob/047f5008/docs/roadmap/tasks/AW-406-notebook-already-full-at-the-start-of-round-1.md), [#628](https://github.com/nickejanssen/arcwright/issues/628), and the [6 December playtest record](https://github.com/nickejanssen/arcwright/blob/047f5008/docs/design/fun-redesign/playtest-2026-12-06.md).

**Execution:** This is an independent break-fix after plan approval. Use a separate Codex task with `$github-task-implementer` and a separate `$arcwright-reviewer` task for the privacy review. One task and one implementation PR.

## Constraints

- Use invented cases, players, and findings in test fixtures and shareable evidence. Keep case solutions, clue text, real identifiers, tokens, and private case files out of logs and GitHub. Use aliases such as Game A and Game B in the report.
- Preserve [spec 0095](../../specs/0095-screens-for-the-thin-version.md) Screen 9 and the [session resume contract](../../architecture/05-session-persistence.md). Rejoining restores the same player's valid holdings. A case that explicitly gives players starting information keeps that feature. If authorized starting information explains the case 1a report, show the evidence and bring the empty-notebook requirement back to the founder before changing case behavior.
- Keep the API thin and the engine game-agnostic. Pause for separate approval if the evidence calls for a change covered by an `AGENTS.md` hard rule.

## 1. Identify where the entries come from

- [ ] Start Game A in an isolated local test environment through `python scripts/arcwright.py start --game <local-test-game> --case <local-test-case>`, with an invented authored case registered only in that environment. Use a case with a blank opening notebook and two test players. Have the first player earn one distinctive private finding. Before starting Game B, check that the phone's normal rejoin and the host's explicit `python scripts/host_game.py --arc <local-test-arc> --continue` return to Game A and restore that player's finding. A fresh launch replaces the host's last-game record, so check `--continue` while Game A is still the saved game.
- [ ] Start Game B with the same case and follow its new join link in the same phone browser profile. Keep the browser's saved state in place. Open the notebook as soon as it is available in round 1, before taking an investigation action, and check both players' views.
- [ ] Compare the session the host launched, the session and seat the phone actually joined, the game's authorized starting holdings, the holdings returned to that phone, and what the notebook rendered. Use presence or absence of the invented finding as evidence. Record whether the earlier game's finding first appears in the host selection, the phone's room or seat selection, the holdings response for the new game, or only on screen. Use a clean browser as a control if the reused profile behaves differently.
- [ ] Record the first wrong result and its cause with supporting evidence. If the report cannot be reproduced, record the flows checked and the smallest remaining evidence needed. Keep #628 open while the cause is unresolved.

### Code paths to inspect

| Where the first mismatch appears | Start here | Existing test to extend |
| --- | --- | --- |
| Host opened the wrong game | `scripts/arcwright.py` `start`, `scripts/host_game.py` `Game.create` and `Game.reconnect` | `scripts/tests/test_arcwright.py`, `scripts/tests/test_host_game.py` |
| Phone joined the wrong game or seat | `dashboard/src/screens/JoinScreen.tsx`, `dashboard/src/api/seatStore.ts` | `dashboard/tests/join-resume.test.tsx`, `dashboard/tests/seat-store.test.ts` |
| Correct game and seat, wrong holdings in the response | `api/routers/rounds.py` `get_holdings`, `engine/session/choices.py` `read_holdings` and session initialization | `api/tests/test_rounds_api.py`, `api/tests/test_rejoin_api.py`, `engine/tests/test_choices.py` |
| Correct holdings in the response, old findings on screen | `dashboard/src/screens/notebook/Notebook.tsx`, `dashboard/src/api/usePlayerApi.ts`, `dashboard/src/api/player.ts` | `dashboard/tests/notebook.test.tsx` |

## 2. Prove the smallest fix

- [ ] Add a regression test at the first failing boundary above. Pick the test from the evidence. The fresh launch must select a distinct game, the fresh join must select that game's seat, the holdings read must contain only that game's authorized holdings, and the notebook must never render the old finding. If the display is at fault, also assert that a delayed response from Game A cannot show its finding after Game B opens. Run the targeted test on the unmodified code and capture the assertion that fails.
- [ ] Fix the proven cause at that boundary. Run the same regression again and record the pass. Check the applicable existing tests for same-game rejoin, separate players, and deliberately authored opening information. For Python use `python -m pytest <affected test file or node> -q`. For dashboard changes run `npm test`, `npm run typecheck`, and `npm run build` from `dashboard/`.
- [ ] Repeat the two-game journey once through the affected entry points. Verify Game B is empty before the first investigation, the players see only their own findings, and reconnecting to Game A restores Game A's finding. Record the result without case content, then have the independent reviewer check the first failure, the passing test, and the isolation and recovery evidence.

## Acceptance evidence for #628

| Required outcome | Evidence to attach |
| --- | --- |
| The cause is named, with evidence | Where the wrong state first appeared, supported by the two-game check and the relevant code path |
| A fresh game starts with an empty notebook | Before-first-action check for a case with no opening holdings, with the same browser reused after earning a finding in another game |
| A test fails on the old behavior and passes on the fix | Exact test command, failing assertion, passing result, and independent review |

## Place in the playtest queue

AW-405 is the parent. Follow the [updated handoff order](https://github.com/nickejanssen/arcwright/blob/047f5008/docs/roadmap/operations/orchestrator-handoff.md#friend-playtest-held-6-december-2026-read-this-first): AW-406 first, then AW-407, then AW-408 alongside AW-409, then AW-410, AW-411, AW-399 M5, AW-412, and AW-399 M6. AW-410 owns the map's design, art, and look upgrade. It starts with two or three low-cost mock-up directions for founder approval before the map is built. Check the playtest record's feedback-to-task table before closing AW-405.
