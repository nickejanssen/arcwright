---
id: productroadmap.decisions.0029-mini-game-package-version-history
namespace: product-roadmap
title: "ADR-0029: Mini-Game Package Version History"
owner: Nico Janssen
status: active
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# ADR 0029: Mini-game package version history

- **Status:** Accepted
- **Date:** 2026-12-01
- **Deciders:** Founder, in the AW-380 version and package-format approvals.

## Context

The original manifest points to one current definition and holds one lifecycle
label. A definition by itself cannot restore a version's screens, authored
content or assets for a later playtest.

## Decision

Keep the current manifest where existing callers expect it. When creating a
new draft version, copy the previous package into `versions/<version>/`.
The copy has its own manifest, definition, server content, screens, assets and
asset provenance. This preserves both the rule settings and the binding to
the existing Python mechanic. Changes to a mechanic implementation still go
through engine review.

The toolkit only modifies the current draft. Playtest, active, retired and
archived versions can be selected explicitly for offline play or preview when
their mechanic supports it. The previous version's label stays with the snapshot.

## Consequences

Existing packages work without conversion or database changes. Snapshots take
disk space in proportion to the content and assets they retain. The authoring
commands enforce the lock. Changes made directly to tracked files are subject
to pull request review.

## References

- [Spec 0097, M2](../specs/0097-toolkit-completion.md#m2-change-content-and-timing-variants-assets-previews-x2-aw-380)
- [Version decision](https://github.com/nickejanssen/arcwright/issues/552#issuecomment-7264783582)
- [Package-format approval](https://github.com/nickejanssen/arcwright/issues/552#issuecomment-7331831142)
