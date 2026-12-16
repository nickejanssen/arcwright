---
id: playtestops.design.report-card-2026-12-15
namespace: playtest-ops
title: Nightcap Case 1a Rehearsal Report Card, 15 December 2026
owner: Nico Janssen
status: draft
review_by: "2027-01-15"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [nightcap, case-1a, playtest, rehearsal, report-card]
supersedes: []
---

# Nightcap case 1a rehearsal report card, 15 December 2026

> Status: In progress. Filled in as the run goes.
> Plan: [test plan and report card](../../roadmap/operations/nightcap-test-plan-and-report-card.md). Task: #673.
> No case answers, suspect names, clue wording or private phone text (D-153).

Run: 15 December 2026 | main `8384341c` | AI rehearsal (blind) | Sonnet 5.5 in Claude Code, built-in browser | 2 players, one TV tab and two phone tabs

## Run log (raw, replaced by the report card at the end)

| Time | What happened |
|---|---|
| 21:41:37 | Start command run. TV page and room code ready by 21:43:22 (under 2 min). |
| 21:44 | A blocked-name test with an innocent English place name was refused. Two players could join with the same name. |
| 21:45:23 | Typed `new` twice: fresh room in under 20 s. Phones from the old room kept showing the old lobby with no message. |
| 21:46:17 | Host tapped Menu > Start game. "Starting..." for 18 s, tutorial on screen 21:46:35. |
| 21:46:36 to 21:48:52 | Tutorial story on the TV. Both phones showed only "Eyes on the TV." for 2 min 16 s. |
| 21:48:52 to 21:50:13 | Tutorial teaches map, sleuths, Notebook, sharing, mini-game bonus, Last Call. It plays by itself on the phones; the player taps nothing. |
| 21:50:19 | Briefing room starts. Phones back to "Eyes on the TV.". |
| 21:50:30 | Late join attempt refused: "This game has started. Use the phone you joined with." |
| 21:51:29 to 21:54:13 | Round 1 search. Two help pop-ups stack before a first-timer can tap the map. Finding, sharing to the TV, questioning a person, Pause (host) and Resume (second phone) all worked. TV checked at 1280x720, one phone at 320 px: nothing clipped. |
| 21:54:22 | Mini-game 1: Battle of Wits. Card, then rules with a demo, 3-2-1 before each question. "Could not reach the mini-game." flashed on the TV at 21:54:42. |
| 21:55:06 | One phone reloaded mid-quiz: back in its seat within 4 s. |
| 21:55:59 | When both players missed, nobody lost a heart ("All wrong at once. Nobody pays."), which the rules card does not say. The trailing player had two wrong answers ruled out with no explanation. |
| 21:56:57 | A player went to the van; winner screen at 21:57:05. |
| 21:58:06 | Round 2. A phone navigated away for 30 s and came back into the right screen. The round 1 prize (+1 sleuth) was applied. |
| About 21:59:45 | Mini-game 2: Search and Find. Race, steal stamps, junk freeze and Vesper reacting by name all worked. Host's Menu > Finish mini-game now worked and showed the winner and prize. |
| 22:00:57 to 22:02:38 | Round 3. Host phone closed: typed `pause`, `resume` and `move-on` ran the game, and the host got their seat back through `/join`. Mini-game 3: Steady Hands, start to result in under a minute. |
