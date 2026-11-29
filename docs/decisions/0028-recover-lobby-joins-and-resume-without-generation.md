---
id: productroadmap.decisions.0028-recover-lobby-joins-and-resume-without-generation
namespace: product-roadmap
title: "ADR-0028: Recover Lobby Joins And Resume Without Generation"
owner: Nico Janssen
status: active
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# ADR 0028: Recover lobby joins and resume without generation

- **Status:** Accepted
- **Date:** 2026-11-28
- **Deciders:** Founder, approving the AW-368 plan, sign-in replay contract, migration and resume fallback.

## Context

The lobby commits a seat before the phone exchanges its sign-in token. An in-form retry token would be lost on reload or on a dropped join response. Resume commits phase and clock restoration in the same request as narrator generation, so an upstream generation error rolls back play.

## Decision

- Save a random join-attempt key in tab storage per room until the signed-in seat saves. Store its digest on the participant, unique within the session. A matching request can mint another sign-in token for that participant while the room is live. This includes a game that has started, and a replay never allocates a seat.
- For new seats, enforce the registered arc's capacity under the existing session lock. Count non-host seats, including AI seats. A full room returns `409 room_full`.
- Use a savepoint for resume narration. If generation fails, roll back its partial writes and return authored text through the existing narrator event. State and clock restoration continue to use the existing session transaction. Database errors, registry errors and cancellation propagate.

## Consequences

Existing participants keep a null digest, and older lobby clients can continue joining without a key. Recovery requires the original tab's private key. Apply the participant migration before deploying code that reads the new column. A generation outage can reduce the resume line to generic text while timed play resumes.

## References

- [AW-368 approved plan](https://github.com/nickejanssen/arcwright/issues/512#issuecomment-7248793336)
- [Technical Architecture §5.4](../architecture/05-session-persistence.md#54-interruption-and-resume-flow)
- [Spec 0095](../specs/0095-screens-for-the-thin-version.md), decision 4 and Part M
