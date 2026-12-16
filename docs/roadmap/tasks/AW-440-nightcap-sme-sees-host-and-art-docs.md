---
id: productroadmap.roadmap.tasks.aw-440-nightcap-sme-sees-host-and-art-docs
namespace: product-roadmap
title: "AW-440: Let Nightcap-SME See Vesper's Host And Art Docs, And Build The Index In Fresh Worktrees"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: "D-199, D-207"
tags: [team-ai, knowledge-base, nightcap, d-199]
supersedes: []
---

# AW-440: Let nightcap-sme see Vesper's host and art docs, and build the index in fresh worktrees

**Milestone / Epic:** M7 / M7-A
**Size:** S
**Product:** Shared
**Owner:** A Sonnet session, team-ai work
**GitHub issue:** [#701](https://github.com/nickejanssen/arcwright/issues/701)
**Target date:** Before the L1c art batch of the evening build plan, so builders can ask nightcap-sme about Vesper.

## Plain-English Summary

The Nightcap expert agent can't read the two documents that describe Vesper and the art direction. They are filed under the engineering-practice namespace. In a fresh worktree, the search index is also not built, so every expert agent reports "index not built".

## Why This Matters

D-199: the knowledge base must get better each time it is used. The evening-design session on 16 December 2026 hit both misses and had to work around them.

## Technical Scope

- Move `docs/design/the-host.md` and `docs/design/nightcap-art-direction.md` to the `nightcap` namespace through the remap process (`team-ai/namespace-remap.yaml`), updating their IDs and the freshness baseline.
- Check that `product-roadmap-sme` can read `docs/roadmap/index.json`.
- Make a fresh worktree build or check the index (`python scripts/team_ai_cli.py reindex --root team-ai`) before the SMEs search.

## Human Collaboration Contract

Independent execution.

## Acceptance Criteria

- `nightcap-sme` answers "what does Vesper look like and who designs his art" from `the-host.md`, `nightcap-art-direction.md` and D-207.
- The live probes `art-direction-founder-gemini` and `vesper-design-reachable` pass.
- A fresh worktree's first SME search returns ranked results.

## Tests/Verification

- `python scripts/team_ai_cli.py` validation passes after the remap.
- The two live probes, run in a fresh session.

## Dependencies

None.

## Must Not Do

- Change a namespace by editing front matter alone.
- Edit generated `.claude/agents/team-ai-*.md` files by hand; regenerate them.
