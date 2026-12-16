---
id: productroadmap.roadmap.tasks.aw-416-double-click-launcher-to-start-a-game
namespace: product-roadmap
title: "AW-416: Double-Click Launcher To Start A Game"
owner: Nico Janssen
status: draft
review_by: "2027-03-15"
sensitivity: internal
source: authored
x-scope-evidence: "Founder, 15 December 2026"
tags: [playtest, host, toolkit, deferred]
supersedes: []
---

# AW-416: Double-Click Launcher To Start A Game

**Milestone / Epic:** M6 / M6-A
**Size:** S
**Product:** Shared
**Owner:** A build session, once the founder schedules it
**GitHub issue:** [#675](https://github.com/nickejanssen/arcwright/issues/675)
**Target date:** Not scheduled. The founder deferred it on 15 December 2026: "Not now, but we will think of that later in the roadmap so lets not forget the idea".

## Plain-English Summary

Add a file to the project folder that a host double-clicks to start a game, so nobody has to open PowerShell, find the folder or type a command. With it, the playtest guide's quick start becomes "open Docker, double-click Start Nightcap".

## Why This Matters

On 15 December 2026 the founder tested the playtest guide on his own PC as a regular team member. It failed twice before the game started:
- he typed an example prompt from the guide as a command;
- the `arcwright` command wasn't installed, and plain `python` opened Anaconda's Python, which has none of the game's packages.

Guide v3.2 works around both with `py scripts/arcwright.py ...` and a copyable `cd` line. Opening a terminal, finding the folder and typing a command are still the steps where a beginner gets stuck.

## Technical Scope

- One launcher per entry point, for example `Start Nightcap.cmd` at the repository root. It runs from its own folder, so it works wherever the project is cloned. It calls the same command as the guide: `py scripts/arcwright.py start --game nightcap --case agency-race-1a`.
- The launcher calls the existing toolkit command and holds no logic of its own. Game names stay in config or arguments, never in engine code. Consider a generic `Start Arcwright.cmd` that opens the `start` menu, alongside the game shortcut.
- If the command fails, the window stays open so the host can read the fix that preflight printed.
- Update `docs/roadmap/operations/nightcap-playtest-guide.md` (Quick start and 3.2) and `docs/toolkit/arcwright-command.md`.

## Human Collaboration Contract

**Interaction profile:** Independent execution, after the founder schedules it.

**Approval evidence:** None yet. The founder deferred it on 15 December 2026, so don't start it until he schedules it.

## Acceptance Criteria

- [ ] On a PC with the project set up, double-clicking the launcher reaches the TV page with no typing.
- [ ] It works when the project folder is anywhere, including under OneDrive, and on a PC with Anaconda installed.
- [ ] If preflight fails, the window stays open and shows the fixes.
- [ ] The playtest guide's quick start uses the launcher.

## Tests/Verification

A founder run on his PC: double-click the launcher and reach the TV page. A test checks the launcher's command line is the same as the guide's.

## Dependencies

- None. The toolkit `start` command already exists.

## Must Not Do

- Don't duplicate preflight or startup logic in the launcher.
- Don't hardcode the founder's folder path.
