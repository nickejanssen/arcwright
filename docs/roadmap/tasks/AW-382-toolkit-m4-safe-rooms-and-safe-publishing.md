---
id: productroadmap.roadmap.tasks.aw-382-toolkit-m4-safe-rooms-and-safe-publishing
namespace: product-roadmap
title: "AW-382: Toolkit M4: Safe Rooms And Safe Publishing"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-382: Toolkit M4: Safe Rooms And Safe Publishing

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Shared (toolkit)
**Owner:** Codex build session, milestone M4 of spec 0097
**GitHub issue:** [#554](https://github.com/nickejanssen/arcwright/issues/554)
**Target date:** After AW-381 is merged

## Plain-English Summary

Join code, host-only start, this-PC-only rooms, drafts kept out of the public build, and safe playtest build, publish, cancel, take-down and set-current.

## Why This Matters

- Toolkit piece X4 in `docs/design/tooling/game-toolkit-design.md`; the rows it delivers are in `docs/design/tooling/game-toolkit-outline.md`.
- Built in the order set by `docs/specs/0097-toolkit-completion.md`, behind the `arcwright start` front door from AW-378.

## Technical Scope

See milestone M4 in `docs/specs/0097-toolkit-completion.md`, including its decision gates. Starts only after the founder approves spec 0097 and AW-381 is merged.

## Human Collaboration Contract

**Interaction profile:** Decision interview, then independent execution, then facilitated live operation (the founder's try-out).

**Founder input:** approval of spec 0097; answers to this milestone's outline check and decision gates; try-out notes from his PC.

**Current phase and next gate:** Build approved. Founder try-out follows orchestrator review.

**Review instructions:** the pull request description holds the plan; the founder tries it with the steps Codex gives (folder, commands, what he should see).

**Approval evidence:** Spec 0097 approval is on [#523](https://github.com/nickejanssen/arcwright/issues/523#issuecomment-7259280251). The founder [confirmed the M4 outline](https://github.com/nickejanssen/arcwright/issues/554#issuecomment-7333879889), [approved the plan](https://github.com/nickejanssen/arcwright/issues/554#issuecomment-7345239985), and [requires his own approval of publishing PRs](https://github.com/nickejanssen/arcwright/issues/554#issuecomment-7333480433) under D-166.

**Outstanding owner actions:** Run the try-out from main after merge.

## Approved Build Plan

- Update the standalone room launcher and dashboard. Give the host a separate
  start link and validate it on the server. Require a join code when requested.
  Bind to loopback for local-only rooms.
- Reuse the Playtest Lab catalog and builder. Serve a local preview over HTTP.
  Keep drafts and taken-down entries out of public catalogs, direct routes and
  legacy aliases. Preserve published versions and source files.
- Add build, publish, cancel, take-down and set-current to the toolkit. Show
  the public changes and preview the exact inputs before applying. A changed
  input invalidates approval. Stage publication in a separate branch and
  open a pull request for founder review under D-166. Show the cost before
  any paid action. This flow uses no paid calls.
- Remove automatic triggers from Deploy API, Deploy Web and Nightcap Playtest
  Pages. Require manual dispatch on main by the founder account, including
  on reruns. Leave the workflows disabled until the founder asks to enable them.
- Write focused room, catalog, preview, publishing and workflow tests. Use
  invented fixtures and a stand-in for PR creation. Give the founder local
  preview and two-phone try-out steps for his main checkout after merge.

Test the three main risks: a draft reachable by a direct link, a player able
to start as host, and publication of files that differ from the preview.

## Acceptance Criteria

- [x] A draft cannot become public without being seen. Tested public catalog, direct route, alias, legacy archive and preview checks.
- [x] A publish shows its preview and proposes a pull request without merging, deploying or spending. The PR hand-off was tested with Git and GitHub CLI stand-ins.
- [ ] The join code works on two phones.
- [x] The preview shows the cost before any outward action. The toolkit uses no paid calls.
- [ ] The design's quality bar is met, `docs/toolkit/` is updated, and the founder has tried it on a real game.

## Tests/Verification

- Python tests for each new verb, in the same pull request.
- The founder's try-out on his PC.
