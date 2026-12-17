---
id: productroadmap.roadmap.tasks.aw-443-commit-api-writes-before-the-response-is-sent
namespace: product-roadmap
title: "AW-443: Commit API Writes Before The Response Is Sent"
owner: Nico Janssen
status: draft
review_by: "2027-03-16"
sensitivity: internal
source: authored
tags: [api, reliability, m7]
supersedes: []
x-scope-evidence: "none"
---

# AW-443: Commit API Writes Before The Response Is Sent

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Shared
**Owner:** One AI build session, after founder approval of the plan
**GitHub issue:** [#712](https://github.com/nickejanssen/arcwright/issues/712)
**Target date:** 2026-12-31

## Plain-English Summary

Most write routes tell the caller "done" a moment before the change is saved. A caller that reads straight back can get the old answer or "not found", and a save that then fails has already been reported as a success. AW-401 (#617) fixes this for creating a game and joining one. This task fixes the rest.

## Why This Matters

`get_async_session` commits after its `yield` (`engine/db/session.py`). Since FastAPI 0.118, code after a dependency's `yield` runs after the response has been sent. Every route that relies on that teardown commit has the same gap. Found and verified while planning L5 (`docs/superpowers/plans/2026-12-16-aw-422-l5-reliability-and-joining.md`, #617).

## Technical Scope

- List the write routes in `api/routers/` that rely on the teardown commit.
- Choose one fix for all of them: commit in each handler before it returns, or `Depends(..., scope="function")`, which needs a FastAPI version bump (a dependency change, approval-gated).
- Keep the order with event publishing in mind. AW-341 (#418) covers events published before the commit; the two should not be fixed in conflicting ways.
- A test per changed route family that looks for the change from a second database session at the moment the response body is sent, as AW-401's tests do.

## Human Collaboration Contract

**Interaction profile:** Independent execution after plan approval. The change crosses modules and may need a dependency change, so the founder approves the plan first.

## Acceptance Criteria

- [ ] Every write route either commits before its response is sent or is listed with the reason it does not need to.
- [ ] Failing tests written first, then passing.
- [ ] A commit that fails does not return a success status.

## Tests/Verification

- `python -m pytest engine/tests api/tests -q`
- `python -m ruff check engine api`

## Dependencies

- AW-401 (#617), which fixes `POST /v1/sessions` and `POST /v1/lobby-join` and adds the test pattern.
- Coordinate with AW-341 (#418).

## Must Not Do

- No new dependency or version bump without approval.
- No change to what a route returns on success.
