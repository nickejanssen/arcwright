---
id: productroadmap.roadmap.tasks.aw-454-story-and-ending-screens-bare-text
namespace: product-roadmap
title: "AW-454: Story And Ending Screens On The TV Are Bare Text"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [m7]
supersedes: []
---

# AW-454: Story And Ending Screens On The TV Are Bare Text

**Milestone / Epic:** M7 / M7-B
**Size:** S (inferred)
**Product:** Nightcap
**GitHub issue:** [#748](https://github.com/nickejanssen/arcwright/issues/748)

Copied from the issue on 24 December 2026. The issue owns status; this file owns scope.

## Plain-English Summary
The biggest story moments on the TV are plain text in a mostly empty box: no Vesper portrait or box, no pictures.

Found by the orchestrator playing two whole evenings (one unsolved, one solved) on `main` at 4dd4cd62 on 24 December 2026: the real launcher, one 1920x1080 TV and four phone-sized browsers. The PC was busy, so timings are upper limits. No case content here (D-153).
- Briefing and the scenes between rounds: "Vesper: ..." printed in the middle of an empty stage. Cause (read in code): `StoryTv.tsx` gives Vesper's bar the line only in the tutorial, and briefing pictures only show when the case has exactly 8 lines (it has 12).
- The accused, the escape, the truth and the postmortem: text only.
- The truth (solved ending) shows sentences that read like stage directions to the crew, not lines for players.
- Tutorial line 18 overflows Vesper's box. The practice case heading names one person while the phone asks about another.

Related: #689, #609, #647, #696.

## Needs the founder
- Which briefing picture goes with which of the 12 lines.
- What replaces the stage-direction sentences.

## Acceptance Criteria
- [ ] Vesper's lines use Vesper's box and portrait on every story screen.
- [ ] No text overflows at 1920x1080.
- [ ] No stage direction reaches players.

## Human Collaboration Contract

**Interaction profile:** Decision interview: the founder answers the questions above, one at a time.
