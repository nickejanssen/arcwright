---
id: productroadmap.roadmap.tasks.aw-400-record-vespers-voice-and-choose-music-and-sound
namespace: product-roadmap
title: "AW-400: Record Vesper's Voice And Choose Music And Sound"
owner: Nico Janssen
status: draft
review_by: "2027-03-04"
sensitivity: internal
source: authored
x-scope-evidence: "D-174, D-188"
tags: []
supersedes: []
---

# AW-400: Record Vesper's Voice And Choose Music And Sound

**Milestone / Epic:** M7 / M7-B
**Size:** S (inferred)
**Product:** Nightcap
**Owner:** The founder records and sends examples; the orchestrator turns them into game audio
**GitHub issue:** [#613](https://github.com/nickejanssen/arcwright/issues/613)
**Target date:** When the founder has recorded

## Plain-English Summary

At the 4 December 2026 playtest the founder said: "Some speaking and voice could be nice. If we come up with scripts, I can record the speaking." and offered examples of music and sound effects he likes. On 4 December he asked for "instructions and a script" and "a checklist and a description". This task provides them and then puts his recordings and choices into the game.

## Why This Matters

A voice turns Vesper from a caption into a host, and real music and sound replace browser-generated stand-ins. Both were well received in stand-in form ("The music and sound effects isn't bad").

## Technical Scope

Founder-facing: `docs/design/audio/vesper-voice-script.md` and `docs/design/audio/sound-and-music-checklist.md`. Then: cut and name his takes (kept outside git until storage is decided), wire them into the AW-399 screens with captions kept on, and shortlist licensed music and effects matching his examples. No purchase without his yes.

## Human Collaboration Contract

**Interaction profile:** Creative collaboration.

**Founder input:** His recordings, his examples, his yes on any purchase.

**Current phase and next gate:** Script and checklist written; waiting for his recordings and examples.

**Review instructions:** Read the script's "Who Vesper is" and "How to record", then tick the checklist as examples go in.

**Approval evidence:** His offer and request on 4 December 2026 (quoted above). No purchase is approved.

**Outstanding owner actions:** Record the script; send examples.

## Acceptance Criteria

- His recordings play in the game with captions.
- Every music cue and effect has his reference or an agreed stand-in.

## Status audit (15 December 2026)

**Group: Waiting on the founder.** Checked against `origin/main` 4d1e1bfb; criterion-by-criterion evidence is on [#613](https://github.com/nickejanssen/arcwright/issues/613).

Vesper's tutorial voice is a designed voice (#654); his own recordings, his sound picks and the briefing-line voices are open.
