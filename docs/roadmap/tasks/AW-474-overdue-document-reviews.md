---
id: productroadmap.roadmap.tasks.aw-474-overdue-document-reviews
namespace: product-roadmap
title: "AW-474: Read The 144 Documents Whose Review Date Has Passed"
owner: Nico Janssen
status: active
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [m7, knowledge-base, documentation]
supersedes: []
---

# AW-474: Read The 144 Documents Whose Review Date Has Passed

**Milestone / Epic:** M7 / M7-B
**Size:** M
**Product:** Arcwright
**GitHub issue:** [#809](https://github.com/nickejanssen/arcwright/issues/809)

The issue owns status; this file owns scope.

## Plain-English Summary
Check that the documents our AIs rely on are still true, most-used first.

## Why This Matters
On 29 December 2026 the freshness check listed 144 documents past their review date. A passed date does not mean a document is wrong. It means nobody has confirmed it is still right.

## Technical Scope
- List them with `python scripts/team_ai_cli.py freshness-audit --instance team-ai`.
- Order: `docs/architecture/`, then `docs/conventions/`, then `docs/agents/`, then the rest.
- For each one: compare it with the code, the decisions log and GitHub; fix it, or mark it superseded; only then set a new review date.
- Add a test question to `team-ai/evals/golden/` for every wrong answer found.

## Human Collaboration Contract
**Interaction profile:** Independent. A conflict between two decisions goes to Nico.

## Acceptance Criteria
- [ ] Every architecture and convention document on the list has been read against its source
- [ ] No review date was moved without a read
- [ ] The knowledge-base checks and test questions pass

## Dependencies
- None

## Must Not Do
- Do not move review dates in bulk.
