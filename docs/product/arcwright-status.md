---
id: productroadmap.product.arcwright-status
namespace: product-roadmap
title: "Arcwright: Where Things Stand"
owner: Nico Janssen
status: active
review_by: "2027-01-24"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [status, roadmap, horizon, proof-signals]
supersedes: []
---

> Current version: v1.3
> Last updated: 2026-12-29
> Status: Current
> Canonical path: docs/product/arcwright-status.md

# Arcwright: Where Things Stand

Start here for "where are we on the Arcwright roadmap?". For the game, read [Nightcap: Where Things Stand](nightcap-status.md). This page summarises and links; it decides nothing. If it disagrees with a source in the last section, the source wins and this page needs fixing.

## In one paragraph

Arcwright is in Horizon 1 of 3: prove the engine by shipping Nightcap. The core engine is built and most of the toolkit is built. What is missing is proof: real groups finishing a game and wanting more, a known profit per session, an adversarial safety test and a second game.

## What Arcwright is and where it fits

- **What it is:** the dungeon master for any game built on it. People write the story; Arcwright runs it for the players in the room (`docs/prd/01-overview.md`; `docs/architecture/01-overview.md`, section 1.6).
- **Where it sits:** narrative runtime middleware, between the game engine (Unity, Unreal, Godot or the web) and the AI models. The game engine draws, plays sound and takes input. Arcwright runs the story, the characters and who knows what (decision of 7 May 2026, "Stack positioning").
- **What makes it valuable, its wedge:** it remembers the story state from one session to the next, built on the knowledge graph (D-034).
- **Its moat, or lasting advantage:** how well it knows the group: their history, preferences and relationships. Writing tools are not the moat (decision of 4 May 2026).
- **Who it is for, in order:** its own games prove it first. The first outside creator is a writer who cannot code (D-129). Company team events are a draft idea for later (D-047).
- **What it is not:** an AI author, or a tool for building one talking character. AI never writes the story or decides what happened.

The fuller argument is in [the vision narrative](vision-narrative.md) and [the frontier vision](frontier-vision.md). Both are drafts.

## How Horizon 1 ends

The gate is two of the three product signals and two of the three business signals (`docs/prd/03-scope.md`, H1 gate). They come from section 7 of the archived Strategy Document, restated here because archived files are outside the knowledge base.

| Kind | Signal | Met when | Evidence on 24 December 2026 |
| --- | --- | --- | --- |
| Product | Build proof | The game is stable and real groups can play it start to finish | None recorded |
| Product | Use proof | Five or more finished sessions with real groups, not friends and family, who want more without being asked | None recorded |
| Product | Pull proof | Someone outside the immediate circle asks to play, partner or buy | None recorded |
| Business | Willingness to pay | Real money paid, or offered with concrete intent. Free trials and pre-orders without commitment do not count | None recorded |
| Business | Enterprise conversation | Three or more discovery calls and one explicit offer to pilot | None recorded |
| Business | Inbound | Something organic arrives that we did not cause | None recorded |

"None recorded" means no record was found in this repository. It does not mean it never happened. `docs/architecture/12-build-plan.md` section 12.5 adds technical requirements for moving to Horizon 2.

## What is built and what is not

| Area | State | Owning record |
| --- | --- | --- |
| Core engine: arcs, knowledge, routing, safety layers, saved sessions, telemetry | Built. Milestones M1 to M4 are closed | GitHub milestones; scope in `docs/roadmap/00-overview.md` |
| Toolkit for making and testing games, eight stages | M0 to M5 merged. M6 (standing board) and M7 (new games) not started | `docs/specs/0097-toolkit-completion.md` |
| Cost per session | Costs are tracked. Profit per session is not worked out | AW-234 |
| Adversarial safety playtest | Not started | AW-232 |
| Second game | Early design documents only. Which game is an open choice | AW-235; `docs/product/open-questions-log.csv` |
| Story-writing tool for a creator who cannot code | First version works on the founder's PC: make a Nightcap case, change it, and play it from any round on the real TV and phone screens, with robots in the other seats ([guide](../toolkit/story-creator.md), [playing a case](../toolkit/story-play.md)). Not yet used by anyone outside the project, or on a real phone. A new case still borrows some of case 1a's look (AW-469). Nico wants drag and drop (D-233), but the first plan and mock-up were rejected, so AW-469 to AW-473 wait. Trying articy:draft X on a private copy of a case is on hold; it is not adopted or installed. Background: [research, with a correction](../design/authoring/story-creator-research.md), [build plan](../superpowers/plans/2026-12-26-story-creator-build-plan.md) | AW-466, AW-467, AW-468, AW-470 to AW-473, D-122, D-129, D-232, D-233, AW-306 |
| Viewer of the story and the live session | Not started | AW-317 |
| Online hosting | Not done. Needed before friends play without the founder | AW-269 |

## What decides the order of work

- **On 28 December Nico asked for an independent review of the whole plan before more story-tool work.** No change of direction is decided. Until one is recorded in the decisions log, the decisions below stand.
- D-231: the engine's next focus is a no-code story creator, first used for new Nightcap cases. Plan and prompt: `docs/superpowers/plans/2026-12-26-story-creator-orchestrator.md`.
- D-112: a thin Nightcap comes first, played with friends.
- D-156: get to playtesting, then improve the story technologies, then polish story.
- D-129: the first outside creator is a writer who cannot code, so authoring comes before a public API.
- The current plan has three lanes, with Nightcap first if time is short: `docs/superpowers/plans/2026-12-24-next-orchestrator-three-lanes.md`. Parts are done: the whole-evening report (#742), pretend players for the mini-games (#743) and the AW-443 plan (#752).

## Who owns each kind of answer

| Question | Source |
| --- | --- |
| What is in scope, and what each phase needs | `docs/prd/` |
| What was decided, and what replaced it | `docs/product/decisions-log.csv` |
| What each task covers | `docs/roadmap/` |
| Whether a task is open or closed | GitHub: `python scripts/roadmap_status.py` (D-109) |
| Whether something exists | The code and tests |

A closed task is not proof that it works, and an open task may already be merged and waiting for a live check.
