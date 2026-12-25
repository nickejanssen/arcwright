---
id: productroadmap.roadmap.tasks.aw-463-ai-safety-check-failed-on-both-models
namespace: product-roadmap
title: "AW-463: The AI Safety Check Failed On Both Models On The Playtest PC"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [m7]
supersedes: []
---

# AW-463: The AI Safety Check Failed On Both Models On The Playtest PC

**Milestone / Epic:** M7 / M7-C
**Size:** S (inferred)
**Product:** Shared
**GitHub issue:** [#777](https://github.com/nickejanssen/arcwright/issues/777)

Copied from the issue on 25 December 2026. The issue owns status; this file owns scope.

## Plain-English Summary
On Nico's PC, the AI safety check failed on both its first model and its backup the only time the log shows it being called. The game was safe: it showed a written line instead. But any moment that relies on a live AI line would fall back the same way, so nobody would hear it.

Found by the orchestrator on 25 December 2026 while reading `.host-game/engine.log`.

**Measured:** two `model_call` lines, both on 24 December at 12:30, both failures, for task `safety_classification`:
- first model: `BadRequestError`;
- backup: `AuthenticationError`, which usually means a missing, wrong or expired key (inferred).

The eleven session cost lines in the log all show 0 calls, so no logged evening needed a live model (verified in the log). Whether the fault is still there is not checked.

## Technical Scope
- Call the safety check once for each model through the router, with made-up text, and read the full error. Never print a key.
- First model: find out what the request gets wrong, or whether the model has changed. A change to `config/routing_table.json` needs Nico's yes.
- Backup: Nico checks or replaces the key himself; no session handles keys.
- The launcher's preflight says plainly when a model can't be reached, before friends arrive.

## Acceptance Criteria
- [ ] The cause of each failure is recorded here.
- [ ] One made-up safety check succeeds on the first model and one on the backup, on Nico's PC.
- [ ] A launch with a bad key warns the host in plain words and still plays.

## Human Collaboration Contract
**Interaction profile:** Independent execution for the diagnosis. Nico handles keys and approves any change of model.
