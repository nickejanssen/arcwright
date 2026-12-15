---
id: productroadmap.roadmap.tasks.aw-402-bring-the-host-guide-in-line-with-vespers-current-decisions
namespace: product-roadmap
title: "AW-402: Bring The Host Guide In Line With Vesper's Current Decisions"
owner: Nico Janssen
status: draft
review_by: "2027-03-05"
sensitivity: internal
source: authored
x-scope-evidence: "D-119, AW-399"
tags: []
supersedes: []
---

# AW-402: Bring The Host Guide In Line With Vesper's Current Decisions

**Milestone / Epic:** M7 / M7-B
**Size:** S (inferred)
**Product:** Nightcap
**Owner:** Orchestrator
**GitHub issue:** [#618](https://github.com/nickejanssen/arcwright/issues/618)
**Target date:** Before the founder's AW-399 M4 playtest

## Plain-English Summary

`docs/design/the-host.md` (v1.2) predates D-173, D-177 and D-180: it calls Vesper "she", has him use detective code names, and says he never explains a rule. The founder's later decisions make him a fabulous old butler who is the agency's boss, use players' own names, and make his lines double as instructions.

## Why This Matters

Builders and writers read the host guide; a stale guide pulls new work back toward overturned decisions.

## Technical Scope

Update `docs/design/the-host.md` to match D-171, D-173, D-177, D-181, D-188 and `docs/design/audio/vesper-voice-script.md`. D-173's open point (is butler Vesper the host in every case) stays marked open.

## Human Collaboration Contract

**Interaction profile:** Independent execution for the update; the D-173 open point is the founder's.

**Approval evidence:** Covered by the founder's AW-399 approval on 4 December 2026 ("get M1 - M4 done") as quality follow-ups.

## Acceptance Criteria

- the-host.md matches the listed decisions and the voice script.
- D-173's open point is shown as open, not decided.

## Status audit (15 December 2026)

**Group: Real build work left.** Checked against `origin/main` 4d1e1bfb; criterion-by-criterion evidence is on [#618](https://github.com/nickejanssen/arcwright/issues/618).

`docs/design/the-host.md` still says "she" and "never explains a rule"; only the D-173 banner was added.
