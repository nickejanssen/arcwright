---
id: engineeringpractice.specs.0099-alibi-vote
namespace: engineering-practice
title: Simultaneous answers and secret ballots
owner: Nico Janssen
status: active
review_by: "2027-03-17"
sensitivity: internal
source: authored
x-scope-evidence: D-179, D-204, D-213, D-215
tags: [mini-games]
supersedes: []
---

# Alibi vote

Version 0.1.0. In progress. Updated 2026-12-17 by Codex. Canonical path `docs/specs/0099-alibi-vote.md`.

## References

[Approved plan](https://github.com/nickejanssen/arcwright/issues/657#issuecomment-7824577445) and [build brief](https://github.com/nickejanssen/arcwright/issues/657#issuecomment-7826449431). ADR 0018 governs the boundary. See architecture 01, PRD 01, spec 0081 for the earlier social mechanic and D-215 for the approved exceptions.

## Overview

A draft two-to-four-player comparison game under AW-415. The challenge is knowing a friend and writing an answer others believe.

## In Scope

Each person takes one turn as subject. A three-second count-in precedes simultaneous writing. Send a zero-based turn and text. The server checks up to 40 characters and replaces refused or missing entries with scoreless decoys. Keep the truth when answers match. Replace every matching lie with a distinct scoreless decoy after writing closes. Compare without case, punctuation, repeated spaces or a leading a, an or the. Preserve display spelling. Pad to at least three choices per voter using distinct decoys. The package sets min_choices to 3, tunable from 2 to 5. Validate at least eight distinct decoys per question before play. Shuffle using a private saved seed. Each other player sends the turn and a card number from their personal ballot. Close writing at 25 seconds and voting at 10 seconds, or earlier once all eligible players respond. Reveal cards individually, truth last. A missing truth pays no truth points.

Give one point per vote to a lie's author. Each correct voter earns one. Above two seats the subject also earns one per correct voter. Only a sole leader wins. Report character scores and let the runtime map standings to participant IDs.

## Out of Scope

No new word list, content release, production activation, reward wiring or case material.

## Human Collaboration Contract

**Interaction profiles:** Independent execution and decision interview.

**Classification rationale:** The draft fixes the design. Timing and two-seat scoring needed founder judgment.

**Required founder inputs:** Timing and two-seat scoring, answered in D-215.

**Phase gates:** Draft comparison only. Writing review, founder play and promotion are separate gates.

**Review package:** PR with player text, M1 to M11 evidence and local screenshots.

**Approval evidence:** Founder approved the L3a plan on issue #657 on 17 December 2026 and the two exceptions in D-215.

**Owner actions:** Review lines and play before signing off.

## Acceptance Criteria

- Validate the package and trial start with the registered Python mechanic.
- Keep private drafts and votes out of public state. Filter answers before persistence.
- Test scoring, abstentions, two-seat decoys, excluded votes, deadlines, ties and submission order.
- Check both TV sizes and 375-pixel phone screens with bundled assets.

## Test Plan

Run the focused ballot tests and package readiness checks. Exercise synthetic rosters and inspect the views at the start, in play and at the result. Verify the experience with real devices separately.

## Risks and Unknowns

The approved timing can exceed the M8 target. Real play determines how often that happens.
