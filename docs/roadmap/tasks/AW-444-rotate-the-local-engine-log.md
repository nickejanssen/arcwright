---
id: productroadmap.roadmap.tasks.aw-444-rotate-the-local-engine-log
namespace: product-roadmap
title: "AW-444: Rotate The Local Engine Log So Old Failures Do Not Look Current"
owner: Nico Janssen
status: draft
review_by: "2027-03-16"
sensitivity: internal
source: authored
tags: [nightcap, playtest, reliability, m7]
supersedes: []
x-scope-evidence: "none"
---

# AW-444: Rotate The Local Engine Log So Old Failures Do Not Look Current

**Milestone / Epic:** M7 / M7-C
**Size:** S
**Product:** Shared
**Owner:** One AI build session
**GitHub issue:** [#713](https://github.com/nickejanssen/arcwright/issues/713)
**Target date:** 2026-12-31

## Plain-English Summary

The launcher writes the engine's output to `.host-game/engine.log` and never starts a new file. The log had grown to 35 MB by 15 December, so a session reading it after an evening sees errors from weeks ago next to tonight's. Start a fresh log for each launch and keep a small number of old ones.

## Why This Matters

Noted on #658 on 15 December while reading the rehearsal log, and again in the L5 plan (`docs/superpowers/plans/2026-12-16-aw-422-l5-reliability-and-joining.md`). An earlier rehearsal saw the same file reach 29 MB from a crash that had already been fixed.

## Technical Scope

- `scripts/host_game.py` (and `scripts/host_supervisor.py` if it opens the file): when the engine is started, move the existing `engine.log` aside and keep a bounded number of previous files.
- A restart of the engine inside one evening must not throw away that evening's earlier lines.
- Check anything that reads `engine.log` (guides, the playtest runbook, scripts) still finds the current file under the same name.

## Human Collaboration Contract

**Interaction profile:** Independent execution after plan approval.

## Acceptance Criteria

- [ ] A new launch writes to an `engine.log` that holds only that launch's lines.
- [ ] A bounded number of previous logs is kept; older ones are removed.
- [ ] An engine restart within the same launch keeps the earlier lines.

## Tests/Verification

- A failing test first in `scripts/tests/`, then passing. `python -m pytest scripts/tests -q`.

## Dependencies

- None. L5b (#690) adds lines to the same log and can land in either order.

## Must Not Do

- Do not put log contents in git, issues or pull requests (D-153).
- No new dependency.
