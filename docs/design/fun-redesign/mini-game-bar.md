---
id: nightcap.design.fun-redesign.mini-game-bar
namespace: nightcap
title: The Mini-Game Bar
owner: Nico Janssen
status: draft
review_by: "2027-03-01"
sensitivity: internal
source: authored
tags: [nightcap, mini-games, quality-bar, review]
supersedes: []
---

# The Mini-Game Bar

> Current version: v0.1
> Last updated: 2026-12-14
> Status: Draft wording, applied as the orchestrator's review standard under the founder's direction of 14 December 2026. He asked for mini-games that are great, playable and world class entertainment, told the orchestrator to "go off and make sure we are meeting the bar", and added "We need exccelence". The wording of each check is not yet founder-approved. He can reword, cut or approve any line, and approving it is a separate step.
> Canonical path: docs/design/fun-redesign/mini-game-bar.md
> Tasks: #658 (rehearsal findings), #657 (Gemini drafts), AW-399

## Why this exists

This is what a Nightcap mini-game must pass before it ships: every check, M1 to M11, scored pass or fail.

The founder's bar for Nightcap is "a billion dollar game value and a world class best selling game" (HANDOVER.md). After the 14 December rehearsal he said the mini-games "need to play better and look better". This file turns that into eleven checks a person can answer after one play.

It builds on the candidate fun bar F1 to F14 in `party-game-benchmarks.md` and the findings in `gamegene-research.md`, narrowed to mini-games, with new GameGene records added on 14 December. Each check names its evidence.

## How to use it

- Builders: read this before you start, and say in the PR which checks you meet and how.
- Reviewers and the orchestrator: score each mini-game pass or fail on every check, from a real run on the TV and two phones, not from code. A fail goes back to the builder as review feedback, like any other review finding. This is a review standard, not a CI check or a branch rule.
- Founder override: if the founder accepts a gap in writing, or rewords or cuts a check, his words win over this file. Record the change here.
- "Inferred" marks our reading of a source, not something the makers said.

## The checks

| # | Check | Pass means | Evidence |
|---|---|---|---|
| M1 | **Read at a glance** | A first-timer knows what to do within 10 seconds. The TV and the phone each give the one verb in 8 words or fewer. (Search and Find's phone line is the founder's own, at 10: 25 December 2026.) A 3-2-1 runs before any scored timer. | WarioWare: each game lasts about 5 s, so anyone must see what to do in an instant ([claim](https://gamegene.app/en/library/records/claims/3e9d1ac7-90b3-4a4f-a22c-d727f6ffccc3)). Overcooked skipped tutorials by using actions everyone already knows ([claim](https://gamegene.app/en/library/records/claims/88d20acf-f7fc-479a-b05a-613c3b237471)). HANDOVER expectation 2: taught before its timer. |
| M2 | **Input you can trust** | A tap shows on the phone at once, with a click and a buzz where the phone allows. Targets are big. A tap is never lost, and the server judges by the phone's own time. | Fall Guys: "jump always jumps", with the chaos put in the landing ([claim](https://gamegene.app/en/library/records/claims/c5e01fa0-17a8-452a-9356-61fbf90e0a81)). Keep Talking: hard decisions, simple inputs, so nobody loses for being bad at controls ([claim](https://gamegene.app/en/library/records/claims/a1fd9f3d-4ff6-45f9-8968-75fadcabf6c0)). |
| M3 | **Every action answers back** | Every tap, find, miss and lock-in gets sound plus motion, a little exaggerated. Motion is cut when the player asks for less. | Joseki "respond at once, forgive a little, exaggerate a little" ([joseki](https://gamegene.app/en/joseki/build-in-game-feel)). |
| M4 | **Fun to watch from the sofa** | Someone not playing enjoys the TV. Every player's progress shows live. Words read from 3 m. It fits 1920x1080 and 1280x720 with nothing clipped. | Fall Guys required each course to be fun to watch, not only to play ([claim](https://gamegene.app/en/library/records/claims/e8d643c2-ee0d-43df-963d-31ef70e3b72c)). |
| M5 | **A staged finish** | The result has a build-up, a beat, the result and a reaction from Vesper. It takes longer than the input did. The winner gets a big moment. A tie says plainly that nobody wins. | Fun bar F6 (`party-game-benchmarks.md`). |
| M6 | **Nobody idle, nobody out** | A player who is out, finished or frozen still has something to do or watch for. Nobody waits more than about 15 s with nothing to do. | Trivia Murder Party: the dead keep answering as ghosts ([claim](https://gamegene.app/en/library/records/claims/3a2a8882-8e43-4e7f-bcc7-a21ad818338a)). Fun bar F10. |
| M7 | **Fair, with different winners** | Skill decides most of it, with a little chaos. Each mini-game tests a different skill, so a different person can win each one. No loss feels unfair. | Trivia Murder Party pairs quiz and mini-games so weak quiz players can win ([claim](https://gamegene.app/en/library/records/claims/feb41281-caa3-49ba-8c8a-1baecc1aed02)). Fall Guys aims at about 80% skill and 20% chaos. Joseki "do not make a loss feel unfair" ([joseki](https://gamegene.app/en/joseki/no-unfair-loss)). |
| M8 | **Short and tight** | Play lasts 25 to 90 s. Intro to result takes under 2.5 minutes. No silence over 3 s. A quiz never drags once only one player is answering. | Mario Party's board was called slow next to its mini-games ([claim](https://gamegene.app/en/library/records/claims/f4297d43-05f3-4e7b-857d-9a366fef4944)). Joseki "value the player's time" ([joseki](https://gamegene.app/en/joseki/value-the-players-time)). |
| M9 | **One world** | It uses the Nightcap palette (plum, teal, amber, bone, oxblood), Vesper's approved face and voice, and the Lido look. Nothing looks like a generic template. Colour is never the only signal. | Fun bar F12. The founder's "AI slop" check. |
| M10 | **Vesper is in it** | Vesper reacts to specific events (who found it, who missed, who leads), not only to the start and the end. No line repeats within a session. Teasing is affectionate and aimed at the agent, never the person. | Fun bar F3. Trivia Murder Party's host was called repetitive within three games (`gamegene-research.md` 2.1). D-081 roast rule. |
| M11 | **The rules stay in the engine** | Python decides scoring, timers and the winner. The screen only draws. Every rule has a test. Nothing is decided by when a message arrives. | AGENTS.md principle 2. ADR 0018. |

## Score at 14 December 2026 (from PR descriptions, before a live run)

| Mini-game | PR | Likely gaps |
|---|---|---|
| Battle of Wits | #662 | M1 (no 3-2-1 yet), M3 (no sound yet), M6 (players out of lives sit idle until the end; now: "the van", see Founder decisions), M8 (up to 14 questions; founder kept 14, see Founder decisions), M10 (Vesper reacts only at the start and the end). |
| Search and Find | #663 | M1 (one-line "what to do" and a 3-2-1 not confirmed), M3 (sound to be added), M9 (no Lido painting, because the art is not committed). |
| Steady Hands | #664 | M3 (sound partly done), M10 (Vesper lines are drafts awaiting the founder). |

A live run on the TV and two phones replaces this table once the three PRs land.

## Founder decisions

1. **M6 for Battle of Wits (founder, 14 December 2026): yes, out players keep answering, but not as ghosts.** In his words: "be more creative with the representation since theyre not dead". Out of lives means pulled off the floor, not killed. The working version is "the van". The agent is sent to the surveillance van with headphones on, and keeps answering for a van score shown on the TV and phone. It wins no prize and changes no ranking among the agents still in. Vesper sends each agent there with a line. The name and look go to the founder as drafts.
2. **M8 for Battle of Wits (founder, 14 December 2026): keep 14 questions.** In his words: "Keep 14 questions.  It's supposed to be a race like in murder mystery trivia. It doesn't have to be strictly 90 seconds". D-163 stands: the quiz plays until there is a winner, with its stall backstop. So M8's 90-second limit is a guide, not a rule, for a race-style quiz. Its pace comes from feel: a live leader, pressure in the last seconds and no silence over 3 seconds.
