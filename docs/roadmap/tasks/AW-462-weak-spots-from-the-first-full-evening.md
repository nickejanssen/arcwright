---
id: productroadmap.roadmap.tasks.aw-462-weak-spots-from-the-first-full-evening
namespace: product-roadmap
title: "AW-462: Weak Spots From The First Full Evening Played Start To Survey"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [m7]
supersedes: []
---

# AW-462: Weak Spots From The First Full Evening Played Start To Survey

**Milestone / Epic:** M7 / M7-B
**Size:** M (inferred)
**Product:** Nightcap
**GitHub issue:** [#772](https://github.com/nickejanssen/arcwright/issues/772)

Copied from the issue on 24 December 2026. The issue owns status; this file owns scope.

## Plain-English Summary
What a whole evening looked and felt like on `main` at d7c41205, played by the orchestrator on 24 December 2026: the real launcher, one 1920x1080 TV and two phone-sized browsers, from the lobby to the survey, solved ending. No case content here (D-153).

**Fixed with this issue (one pull request, with AW-454 and part of AW-461):**
1. The solved ending's explanation started again from page 1 before the verdict.
2. After every mini-game the TV and phones said "No mini-game in progress." for 3 to 5 seconds.
3. A shared interview with many finds was cut off on the TV.
4. On any screen squarer than 16 by 9, words ran off the edge (105 places in the fit check at 1440x1080). Text was sized by the screen's height alone.
5. Last Call, The accused, the Verdict, the shared win and the Postmortem awards used small text in a large empty box.

**Still open:**
6. Evidence at Last Call is one alphabetical list of about 30 long items on a phone.
7. Phone report form starts below a blank band about 50 px high.
8. The TV map is still, beside an empty panel, through each 5 minute investigation.
9. Battle of Wits rule cards count "1/19".
10. "Getting the game ready" is a nearly empty screen, and "Play continues" flashes for about 2 seconds between scenes.
11. In the tutorial, a caption uses the player's name where the recorded voice does not.
12. Some notebook labels open a quotation mark and never close it (private case file).

## Acceptance Criteria
- [ ] No TV words are cut off or overlap at 16 by 9, 4 by 3 and 21 by 9, in the real-browser check.
- [ ] The ending is told once, and no screen says "No mini-game in progress." while a result is on its way.
- [ ] Items 6 to 12 are each fixed, or closed with a reason the founder agrees with.

## Human Collaboration Contract
**Interaction profile:** Independent execution for 1 to 11. Item 12 changes the founder's writing, so it needs a yes first.
