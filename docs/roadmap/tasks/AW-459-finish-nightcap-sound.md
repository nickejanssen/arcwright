---
id: productroadmap.roadmap.tasks.aw-459-finish-nightcap-sound
namespace: product-roadmap
title: "AW-459: Finish Nightcap's Sound After The Effects Are Wired"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: "D-174, D-188"
tags: [m7]
supersedes: []
---

# AW-459: Finish Nightcap's Sound After The Effects Are Wired

**Milestone / Epic:** M7 / M7-B
**Size:** S (inferred)
**Product:** Nightcap
**Owner:** Nico listens and chooses; one AI build session wires
**GitHub issue:** [#758](https://github.com/nickejanssen/arcwright/issues/758)

## Plain-English Summary
What is left on Nightcap's sound after the effects were wired (AW-400). Each line needs a file, a choice or a small change that the wiring pull request could not make. The full detail is in `docs/design/audio/sound-map.md`.

Found on 24 December 2026 by measuring every file and playing pretend evenings on the real API.

## Why This Matters
The TV still plays a few old computer-made sounds between Nico's finished ones, and a few recordings start late enough to feel slow.

## Work
- [ ] **Still an old stand-in:** the music under each round's opening, the sting as the reports open, and the title card of each ordinary mini-game. None has a finished sound chosen for it.
- [ ] **Missing recordings:** S-03 (Vesper's signature), S-08 (a finding shared) and S-19 (the broom).
- [ ] **Recordings that need a look:** late starts (S-23, S-24, S-25, S-42), a second sound (S-12), very quiet with hiss (S-14), quiet (S-15), too long (S-17), sags (S-46), 9.4 s long (S-31), ends abruptly (S-34).
- [ ] **No moment the TV can see:** S-07, S-10, S-28, S-34, S-35. S-31 plays as The Truth opens, because the TV is not told which line names the culprit.
- [ ] **Alibi Hour's prize** lands about 15 s after its fanfare, because the engine holds its own result screen first.
- [ ] **The four extras** (the coin pair, the glass break and the drama hit) wait for a yes or no.

## Acceptance Criteria
- [ ] Every line above is done, or Nico has said to leave it.
- [ ] Nico has listened to a whole evening on a TV and agreed the levels, which are a Guess today.

## Founder steps
1. Listen on the TV, using the list in the wiring pull request.
2. Say which extras to use, and which recordings to redo or trim. No file is changed without your yes.

## Human Collaboration Contract

**Interaction profile:** Creative collaboration: Nico judges by ear and chooses.
