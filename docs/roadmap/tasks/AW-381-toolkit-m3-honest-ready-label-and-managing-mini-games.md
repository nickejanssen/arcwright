---
id: productroadmap.roadmap.tasks.aw-381-toolkit-m3-honest-ready-label-and-managing-mini-games
namespace: product-roadmap
title: "AW-381: Toolkit M3: Honest Ready Label And Managing Mini-Games"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-381: Toolkit M3: Honest Ready Label And Managing Mini-Games

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Shared (toolkit)
**Owner:** Codex build session, milestone M3 of spec 0097
**GitHub issue:** [#553](https://github.com/nickejanssen/arcwright/issues/553)
**Target date:** After AW-380 is merged

## Plain-English Summary

`check`, `record`, `promote`, `demote`, `add`, `remove`, `retire`, `copy`, `rename` and `delete`, so a mini-game's label tells the truth.

## Why This Matters

- Toolkit piece X3 in `docs/design/tooling/game-toolkit-design.md`; the rows it delivers are in `docs/design/tooling/game-toolkit-outline.md`.
- Built in the order set by `docs/specs/0097-toolkit-completion.md`, behind the `arcwright start` front door from AW-378.

## Technical Scope

See milestone M3 in `docs/specs/0097-toolkit-completion.md`, including its decision gates. Starts only after the founder approves spec 0097 and AW-380 is merged.

## Human Collaboration Contract

**Interaction profile:** Decision interview, then independent execution, then facilitated live operation (the founder's try-out).

**Founder input:** approval of spec 0097; answers to this milestone's outline check and decision gates; try-out notes from his PC.

**Current phase and next gate:** Build approved. The founder's real play and try-out notes are the next gate.

**Review instructions:** the pull request description holds the plan; the founder tries it with the steps Codex gives (folder, commands, what he should see).

**Approval evidence:** Spec 0097 approval is on [#523](https://github.com/nickejanssen/arcwright/issues/523#issuecomment-7259280251). The founder's [outline feedback](https://github.com/nickejanssen/arcwright/issues/553#issuecomment-7332929924), [play-record approval](https://github.com/nickejanssen/arcwright/issues/553#issuecomment-7332953763) and [plan approval](https://github.com/nickejanssen/arcwright/issues/553#issuecomment-7333107273) are on #553.

**Outstanding owner actions:** Run the try-out and share friction notes.

## Approved Build Plan

- Add the M3 commands to `scripts/arcwright.py`. Put readiness and play-record
  logic in a toolkit module under `scripts/`. Reuse the existing loader,
  registered rules, authored content and local engine safety checks.
- Report each check with its evidence and next action. Require human evidence
  where the toolkit cannot verify a criterion. Store checks and short play
  records in an ignored local evidence folder. Tie records and sign-off to the
  exact version and a fingerprint of its inputs. The note is optional and
  must be redacted by the person entering it, with no player names or IDs.
- Use the existing preview-and-apply flow for status, placement and package
  changes. Require a passing current check, a real play record and the
  founder's recorded sign-off for promotion. When returning a locked version
  to draft, make a new draft while preserving the locked version.
- Use explicit registered game and arc placement for add and remove. Simulate
  edits on fixture arcs and refuse changes that would break a released game
  or leave a retired version in use. Confirm current dependencies before
  rename or delete. Fail closed for deletion when play history is uncertain.
- Add focused tests beside the toolkit tests and update the guide and handover.
  Cover every verb, stale evidence, blocking safety results, missing rules,
  names-free records, used versions and failed apply. The founder's own
  try-out supplies the real play evidence for the milestone.

The main risks are treating missing evidence as a pass, mutating locked
versions, or overwriting a placement change. Verify all three in temporary
fixtures. This plan uses no paid calls, migrations or external publishing.

## Acceptance Criteria

- [ ] One real mini-game goes from draft to ready with a play record.
- [x] Promotion is refused without real rules and passing checks.
- [x] Content safety is checked before ready.
- [x] Play records have no player name or ID fields and require attestation for optional notes. The founder approved recording before implementation.
- [ ] The design's quality bar is met, `docs/toolkit/` is updated, and the founder has tried it on a real game.

## Tests/Verification

- Python tests for each new verb, in the same pull request.
- The founder's try-out on his PC.
