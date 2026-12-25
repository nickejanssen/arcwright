---
id: productroadmap.roadmap.tasks.aw-457-lock-race-taps-judged-late
namespace: product-roadmap
title: "AW-457: Lock Race Taps Pile Up With Four Phones And Are Judged Late"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [m7]
supersedes: []
---

# AW-457: Lock Race Taps Pile Up With Four Phones And Are Judged Late

**Milestone / Epic:** M7 / M7-B
**Size:** S (inferred)
**Product:** Nightcap
**GitHub issue:** [#754](https://github.com/nickejanssen/arcwright/issues/754)

Copied from the issue on 24 December 2026. The issue owns status; this file owns scope.

## Plain-English Summary
With four phones tapping in the Lock Race, the engine falls behind and judges taps by the wrong needle position. A player who taps on the gold can be told they missed.

Found by the orchestrator on 24 December 2026 in the real game (engine at 4dd4cd62, one TV and phone-sized browsers all on one busy PC, so timings are upper limits). No case content here (D-153).

**Measured** from the stored taps of two races:

| Race | Taps stored | Typical delay from tap to arrival | Worst | Taps later than the 600 ms allowance |
|---|---|---|---|---|
| 4 players, about 1 tap a second each at the start | 60 of 147 (87 refused) | 13.2 s | 31.3 s | 60 of 60 |
| 2 players, a tap every 2 to 4 s | 17 of 20 (3 refused) | 0.23 s | 1.06 s | 4 of 17 |

The delay grows through the race: a tap made at 25.5 s was received at 56.9 s. Past `max_lag_ms` (600) the engine moves the tap time to 600 ms before arrival, which is a different needle position. A replay with the engine's own `is_hit` gives exactly the recorded hits and misses for both races.

**Cause:** not found yet. Inferred: taps queue behind other work. Each stored tap took about 0.3 to 1 s, and each one also sends `mini_game_lock_tap` to every screen, which may make every screen read again. Whether a quiet PC and real phones show it is not checked.

**Where to look:** `engine/mini_games/plugins/_lock_race.py` (`max_lag_ms`, `received_at`), `engine/mini_games/runtime.py` (submit), `dashboard/src/mini-games/client.ts` (reads after each event).

## Acceptance Criteria
- [ ] The cause is measured: where the time goes for one tap with four phones connected.
- [ ] Four phones tapping once a second for a whole race: 95 in 100 taps arrive within 600 ms on a PC running only the game (Guess at the bar; confirm with the first measurement).
- [ ] No tap on the gold is judged a miss because the engine was busy.
- [ ] A test covers a burst of taps from four racers.
- [ ] Seen in the real game with four phones.

## Human Collaboration Contract

**Interaction profile:** Independent execution.
