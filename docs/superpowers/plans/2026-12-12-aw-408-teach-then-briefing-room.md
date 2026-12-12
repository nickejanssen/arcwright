---
id: engineeringpractice.superpowers.plans.2026-12-12-aw-408-teach-then-briefing-room
namespace: engineering-practice
title: AW-408 Teach The Game First, Then The Briefing Room
owner: Nico Janssen
status: active
review_by: "2027-03-06"
sensitivity: internal
source: authored
tags: [aw-408, nightcap, playtest]
supersedes: []
---

# AW-408 Teach The Game First, Then The Briefing Room: Build Plan

**Status:** Approved by the founder on 12 December 2026 ("Approve plan", on #631). Option A (private briefing in the case file, including the cross-module change) was chosen by the founder on 12 December 2026 ("Yes, Option A"); screen 4 was softened on 12 December ("Yes, soften it"); the plan as a whole is still open.

**Goal:** After the lobby, players see an animated "how the game works" tutorial (D-189), then Vesper's briefing room (D-190), then round 1. Nobody taps to continue (D-191, D-194). Every player question in `docs/design/fun-redesign/playtest-2026-12-06.md` is answered by the tutorial.

**Approved inputs (on #631):**
- Tutorial text: 9 December. Rough pass staging and pacing: 12 December ("Approve rough pass").
- Briefing script: 12 December, 8 screens, about 55 seconds. The text stays in `nightcap/cases/local/briefing-room-draft-1.md` (git-ignored, D-153) and is not quoted here.
- Preview: `docs/design/fun-redesign/aw-408-tutorial-preview.html`, its `shots` array, 24 shots. Its practice case is invented ("Who Pooped the Toilet?"), so it is safe to commit.

**Not approved here:** voice performance, timing on a real screen, sofa legibility (checked at the integrated live run, D-194); the AW-409 Last Call explainer; any art or audio generation.

## What exists today (verified on main, 12 Dec)

- `nightcap/agency-race-1a.arc.json` has two intro beats, `opening` and `how_to_play`, one 30-second timed scene each, then `round_1`. Lines are inline in the arc, which is in git and deliberately case-redacted ("The Redacted Group has a case").
- The case file `nightcap/cases/local/agency-race-1a.json` is git-ignored and loaded by `engine/session/case_seating.py` (`cached_arc_case`), snapshotted into the session at start.
- Screens: `dashboard/src/screens/round/StoryTv.tsx`, `EyesUpPhone.tsx`, `PagedLines.tsx`. Timed narration is done (AW-407, `advance: "timed"`).
- Closest tests: `engine/tests/test_agency_race_1a.py` (whole evening; `test_narration_runs_on_time...`, `test_inline_timed_narration_fits_the_reading_budget`, `test_every_written_line_is_the_employer_speaking`), `engine/tests/test_room_pacing.py`, `dashboard/tests/pacing-screens.test.tsx`, `dashboard/tests/phase-table.test.tsx`, `dashboard/tests/case-file-privacy.test.ts`, `engine/tests/test_case_loader.py`.

## The one design choice that needs your decision: where the briefing text lives

The briefing names the victim and the setting. The arc is public and redacted; the case file is private.

- **Option A (recommended): the briefing lives in the private case file.** Add an optional `briefing` block to the authored case schema. The briefing beat's scene takes its lines from the seated case snapshot, with a generic fallback line set in the arc for cases that have none. The text stays out of git. This touches the case schema and `engine/session` (cross-module, a hard rule), so it needs your explicit yes here. It also keeps the engine game-agnostic: it only knows "a case may supply briefing lines".
- **Option B: generic briefing in the arc.** No names, no setting. No cross-module change, but the briefing becomes the weak "a case, four agencies, go" you told us not to ship.

One content flag, whichever option: draft screen 4 mentions the victim's missing shoes and towel, which comes from the case's opening facts and reads as clue wording. I will keep that line private (Option A) and ask you whether to soften it before it is built.

## Work, in order (one PR, one Sonnet builder)

1. **Tutorial content (light proof).** Add the 24 shots as tutorial scene lines in the arc's `how_to_play` beat, each with presentation hints (scene id such as door, map, slots; sleuth counter; phone panel; speaker). Remove the old "The Office" opening beat; the tutorial is first. Lines carry no clue or case text. Shots 1, 14 and 24 are rewritten only as far as needed so they point at "the briefing room next".
2. **Briefing beat.** New beat `briefing_room` between `how_to_play` and `round_1`, `advance: "timed"`, lines from the case (Option A) or the arc fallback. Update the beat graph: `how_to_play` to `briefing_room` to `round_1`.
3. **Timing.** Per-shot time uses the preview's rule, `max(3.4 s, 1.2 s + words / 3.1)`, so text is never cut off (D-194). Estimated tutorial length is 3.5 to 4 minutes before the 8-screen briefing, which is long. I will report the real figure and ask you before trimming; shot 17, the sharing speech, is the biggest candidate. The engine's `seconds` for the beat is set from this rule by a test, not by hand.
4. **Screens (light proof).** `StoryTv` and the phone render the shot hints: the practice map, sleuth counter, finding card, Last Call slots. The phone follows the TV. No "I'm ready" control and no ready list on any tutorial or briefing screen. Presentation hints only; no UI logic in `engine/`.
5. **Answers audit.** A table in the PR maps each player question in the playtest record to the shot that answers it. "Can I get more sleuths?" is answered by shot 22 (a mini-game win earns a bonus sleuth, D-126); "what if I run out" by shot 21. Both come from the GDD and decisions log, so no question to you.

## Proof

**Heavy (costly or invisible if wrong):**
- **Privacy:** a test that the briefing text and any case name appear nowhere in the public arc, the committed fixtures, or an unseated session's API responses; and appear for seated players only as intended. Shown to fail when the briefing is moved into the arc.
- **Pacing and state:** the whole-evening test `test_agency_race_1a.py` updated for the new beat order, with zero ready taps from lobby to round 1; resume mid-tutorial restarts the timed scene with its whole time (D-194).
- Independent review (Opus for the privacy and schema part).

**Light:** one live TV-and-two-phones run is the integrated run after AW-406 to AW-412 (D-194), not a separate run here. Until then, hosted CI only; nothing heavy on your PC.

## Affected consumers

Arc JSON and its schema model; `engine/session` phase and room view code (the new beat's lines); the case loader and `AuthoredCase` (Option A only); `StoryTv`, `EyesUpPhone`, `PagedLines`; the beat-order assertions in `test_agency_race_1a.py`, `test_room_pacing.py` and `phase-table.test.tsx`; the reading-budget test (it caps text by `seconds`, so the new beat sets its own).

## Checks before merge (D-157)

All six checks green; independent review passed; zero open threads; branch current with main; `gh pr merge N --squash --match-head-commit <sha>`; a HANDOVER log line in the same PR. Run `/ship` at the end of the build; the orchestrator does the merge.

## Your steps

1. Say yes or no to Option A (a private briefing in the case file, a cross-module change).
2. Approve this plan, in your own words, on #631.
3. Later, at the integrated live run: watch the tutorial and briefing on the TV, and tell me if anything is cut off, too long, or hard to read from the sofa.
