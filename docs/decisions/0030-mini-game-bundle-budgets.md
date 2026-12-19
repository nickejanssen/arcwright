---
id: productroadmap.decisions.0030-mini-game-bundle-budgets
namespace: product-roadmap
title: "ADR-0030: Mini-Game Bundle Budgets"
owner: Nico Janssen
status: active
review_by: "2027-03-18"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: []
supersedes: []
---

# ADR 0030: Mini-game bundle budgets

- **Status:** Accepted
- **Date:** 2026-12-18
- **Deciders:** Founder, in the orchestrator session (D-217).

## Context

Spec 0050 limits each mini-game package to 30 KB gzipped and the whole bundle
to 100 KB uncompressed, and says a bypass requires an ADR. The check in
`nightcap-web/scripts/discover-mini-games.mjs` applied the 30 KB limit to every
package added together, because all of them ship in one file. With ten packages
the bundle reached 31.69 KB gzipped and the check failed, although the largest
package measured alone is 11.3 KB. The total also passed 100 KB when Search and
Find was combined with Lock Race.

## Decision

- Measure the 30 KB gzip limit for each package on its own, bundled with the kit
  code it uses. The number does not change.
- Raise the total limit from 100 KB to 250 KB uncompressed.

## Consequences

Adding a game no longer fails because of the games already there. The total
limit still stops the bundle growing unnoticed. The file loads once for each
phone or TV. If the total nears 250 KB, ship each game as its own file instead
of raising the limit again.

## References

- `docs/specs/0050-aw-253-nightcap-web-mini-game-rendering.md`
- `docs/conventions/mini-game-authoring.md`
- D-217 in `docs/product/decisions-log.csv`; pull request #727
