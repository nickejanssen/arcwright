---
id: productroadmap.roadmap.tasks.aw-375-require-each-pull-request-to-carry-its-own-handover-log-line
namespace: product-roadmap
title: "AW-375: Require Each Pull Request To Carry Its Own HANDOVER Log Line"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-375: Require Each Pull Request To Carry Its Own HANDOVER Log Line

**Milestone / Epic:** M7 / M7-B
**Size:** S (inferred)
**Product:** Shared (repository tooling)
**Owner:** One build session  
**GitHub issue:** [#532](https://github.com/nickejanssen/arcwright/issues/532)  
**Target date:** After the tooling freeze lifts (D-110 as amended by D-111: after the first TV session of the rebuilt game), unless the founder grants an exception in the decisions log.

## Plain-English Summary

AGENTS.md says to add a dated HANDOVER.md log line after every merged pull request. Today that is done by hand, often in a second pull request after the merge. Add a CI check so each pull request carries its own log line, and the line lands with the change.

## Why This Matters

- Founder, 28 November 2026: "I was thinking more that the PR itself contains a new log for as a ci check. Happy to akipp, but this seems like something we should do especially as we.grow.and us AI even more"
- More agents and sessions merge work every week. A rule that lives only in instructions gets skipped; a check does not.
- Log-only follow-up pull requests (#507, #518, #530, #531) double the merges and the CI runs for every change.

## Technical Scope

1. A check that fails a pull request when its diff adds no new dated line to the `## Log` section of `HANDOVER.md` that names the pull request number.
2. The line names the PR number, not the merge commit (the commit is unknown before merge).
3. A documented opt-out for changes that need no log line (for example a label such as `no-handover`, or bot dependency bumps). The opt-out is visible on the pull request.
4. A plain failure message that says exactly what line to add and where.
5. Update AGENTS.md (and its Copilot mirror) to say the line goes in the same pull request.
6. Decide whether the check is required on main, and record it.

## Acceptance Criteria

- [ ] A pull request without a log line fails the check with a plain message.
- [ ] A pull request with a correct line, or with the opt-out, passes.
- [ ] Tests cover both paths and the opt-out.
- [ ] AGENTS.md and `.github/copilot-instructions.md` say the line goes in the same pull request.

## Must Not Do

- Do not push to main from a workflow.
- Do not block on wording or style of the log line, only on its presence.
- Do not start before the freeze lifts without a founder exception recorded in `docs/product/decisions-log.csv`.
