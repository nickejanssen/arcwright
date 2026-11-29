---
id: productroadmap.roadmap.tasks.aw-378-one-start-command-that-asks-game-or-mini-game
namespace: product-roadmap
title: "AW-378: One Start Command That Asks Game Or Mini-Game, Then Which"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: founder-chat-2026-11-29
tags: []
supersedes: []
---

# AW-378: One Start Command That Asks Game Or Mini-Game, Then Which

**Milestone / Epic:** M7 / M7-B
**Size:** S
**Product:** Shared (toolkit)
**Owner:** One build session, after founder approval of its plan
**GitHub issue:** [#549](https://github.com/nickejanssen/arcwright/issues/549)
**Target date:** After the founder's case 1a test

## Plain-English Summary

Today there are two separate ways to start a playtest. `python scripts/host_game.py` starts a full game, and the mini-game tool's `play` command opens a room for one mini-game. The founder wants one start command that asks what to play:

1. **Game or mini-game?**
2. **Game:** which game (Nightcap, or any other Arcwright game), then which case.
3. **Mini-game:** which mini-game.

Then it starts that playtest the way the two existing commands do today.

## Founder's words (29 November 2026)

> "Shouldnt one-command start and the toolkit be related? i.e. wouldnt the toolkit make use of one-command start somehow? Also, I should be able to pick doing a run of a game or a minigame for playtesting. A game is nightcap or any other arcwright game I create. If I pick arcwright, I then pick the case I want to playtest. If i Pick minigame instead of game, then I pick which minigame I want to playtest. This is in addition to all of the other features I havealready approved."

## Why This Matters

- One start point for every playtest is the toolkit's purpose: faster testing, feedback and iteration.
- The two commands share no menu today. `host_game.py` takes only `--arc` (default case 1a) and `--continue` (read on main `8a02a48`).
- The toolkit design already plans one `arcwright` entry point (L1, `docs/design/tooling/game-toolkit-design.md`) and finding games from a list, not from a fixed `nightcap/` folder. This task brings the picker part forward. It does not bring forward the rest of L1.

## Technical Scope

- One command with a picker. Lists come from what is on disk: games and their cases, and mini-game packages. Nothing names Nightcap in shared code; Nightcap is one entry in the list.
- It reuses `scripts/host_game.py` for games and the mini-game `play` command for mini-games. No second copy of their checks or start-up steps.
- Flags let an AI or script skip the questions, for example `--game nightcap --case agency-race-1a` or `--minigame battle-of-wits`.
- Cases that are git-ignored local files (such as `nightcap/cases/local/`) show up in the list. The picker never prints case contents.
- Needs a plan and the founder's approval before building.

## Acceptance Criteria

- [ ] Running the command with no options asks game or mini-game, then which one, then starts it.
- [ ] Picking a game then a case starts the same full game `host_game.py` starts today.
- [ ] Picking a mini-game opens the same phone room the `play` command opens today.
- [ ] A second game folder added to the list shows up in the picker with no code change.
- [ ] Flags skip the questions; a wrong name lists the valid choices.
- [ ] The one-page guide and the host cheat sheet name this command as the way to start.
- [ ] Tests cover the lists, the flags and the hand-off to each existing command.

## Tests/Verification

- Python tests for building the lists and choosing what to start.
- The founder starts one case and one mini-game with it on his PC.
