---
id: productroadmap.roadmap.tasks.aw-387-triage-web-lockfile-audit-findings
namespace: product-roadmap
title: "AW-387: Triage web lockfile audit findings"
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# AW-387: Triage web lockfile audit findings

**Milestone / Epic:** M7 / M7-A
**Size:** S
**Product:** Shared
**Owner:** One build session after founder approval
**GitHub issue:** [#560](https://github.com/nickejanssen/arcwright/issues/560)
**Target date:** Schedule with the founder around December playtests

## Plain-English Summary

While checking AW-378, `npm ci` reported high-severity findings in the existing root, SDK, and dashboard lockfiles. The root report also included a critical severity finding. AW-378 does not change package versions.

## Why This Matters

The audit counts alone do not identify which findings affect shipped code or which upgrades are safe. Assignment and scope need that distinction.

## Technical Scope

Review the root, SDK, and dashboard audit reports. Identify affected packages, whether they ship, and mitigations or upgrades for founder approval.

## Human Collaboration Contract

**Interaction profile:** Independent triage, then a decision interview if dependency changes are proposed.

## Acceptance Criteria

- [ ] Confirm audit findings against the committed lockfiles and record which affect shipped software.
- [ ] Record a patch or mitigation proposal for each applicable high or critical finding.

## Tests/Verification

Run `npm audit --json` for the root, SDK, and dashboard and compare the findings with the shipped dependency graph.
