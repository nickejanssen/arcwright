---
id: productroadmap.roadmap.tasks.aw-414-play-the-chosen-sound-music-and-art-on-the-tutorial-and-briefing
namespace: product-roadmap
title: "AW-414: Play The Chosen Sound, Music And Art On The Tutorial And Briefing"
owner: Nico Janssen
status: draft
review_by: "2027-03-06"
sensitivity: internal
source: authored
x-scope-evidence: "D-195, D-196, AW-405"
tags: []
supersedes: []
---

# AW-414: Play The Chosen Sound, Music And Art On The Tutorial And Briefing

**Milestone / Epic:** M7 / M7-B
**Size:** M (inferred)
**Product:** Nightcap
**Owner:** Orchestrator; one Sonnet builder
**Parent:** AW-405 ([#627](https://github.com/nickejanssen/arcwright/issues/627))
**GitHub issue:** [#647](https://github.com/nickejanssen/arcwright/issues/647)
**Depends on:** AW-408 (#631, merged in #646)
**Decisions:** D-195, D-196 (assets made ahead of play, samples first, no live provider calls), D-176 (trial art direction), D-153 (no case content in git)

## Plain-English Summary

The founder, 12 December 2026: "I want the new tutorial and some improved sounds, audio, effects, and art. Then I will playtest." and "When im done with the images ill provide them as the last update." This task makes the TV play real sound and music files and show his pictures on the tutorial shots and the briefing screens, so his images drop in by file name at the end with no code change. Where a file is missing, today's synthesised sound and drawn shot stay, so nothing breaks.

## Plan (approved by the founder on 12 December 2026, on #647; step 4 approved on 13 December 2026)

1. **Asset slots, keyed by name.** A small manifest in `dashboard/` maps each tutorial shot's `scene_id` and each briefing screen to an image file name (the card IDs from the Gemini prompt sheet: C-, T-, B- numbers), and each sound cue to an audio file. Missing file: fall back silently to the current look and synth sound.
2. **Where files live.** Tutorial (invented practice case) images and all sound files are committed under the dashboard's public assets. Case 1a images (B-02 to B-05) stay in a git-ignored local folder, like the case file (D-153). The builder confirms how `python scripts/arcwright.py start` serves the dashboard, so local files reach the TV without a rebuild.
3. **Sound.** Extend `dashboard/src/tv/sfx.ts`: file-backed cues for the toilet flush (tutorial shot 2, each of the five flushes), Vesper's "boss is talking" sting (once at the start of the tutorial and of the briefing, not every line), and the discovery sting (when a finding is shown to everyone on the TV); a tutorial music bed under the tutorial and briefing, quiet under narration. The TV's existing "Sound on" button and the browser's autoplay rule still apply.
4. **Vesper's placeholder voice.** Approved by the founder on 13 December 2026 ("Lets go ahead and voice him", [recorded on #647](https://github.com/nickejanssen/arcwright/issues/647#issuecomment-7666639462)); he picked voice O as the [starting point](https://github.com/nickejanssen/arcwright/issues/647#issuecomment-7666865951). One AI voice line per tutorial shot and briefing screen, rendered once ahead of play, captions unchanged. Each line holds the screen for at least its recording, and a test fails if a committed recording is longer than its measured time, so nothing is cut off (D-194). His own recording replaces the files later.
5. **Credits.** The full sound set is made in one batch after the founder picks from the samples; credits are logged here.

## Proof

- **Light (screens and sound):** one live run, which is the founder's refreshed playtest.
- **Focused tests:** missing files fall back with no error; the manifest names only files that exist or are allowed to be missing; no file in the local case-asset folder is tracked by git.
- Independent review before merge (D-157).

## Acceptance

- With the files in place, the tutorial and briefing show the chosen pictures and play the chosen sounds; without them, the current version runs unchanged.
- Dropping the founder's images into the slots needs no code change.
- No case 1a picture, name or text is committed.

## Status audit (15 December 2026)

**Group: Small build work left, plus founder checks.** Checked against `origin/main` 4d1e1bfb; criterion-by-criterion evidence is on [#647](https://github.com/nickejanssen/arcwright/issues/647).

Acceptance is met in code (#648, #649, #654, #656, #661). The 8 briefing voice lines are not rendered, his sound picks are open, and the B-05 pool picture needs his judgement.
