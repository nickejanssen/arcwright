---
id: engineeringpractice.superpowers.plans.2026-12-16-l2a-line-review-and-one-script
namespace: engineering-practice
title: "L2a Line-Review Skill And Vesper's One Script: Plan"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
tags: [nightcap, case-1a, writing, vesper, line-review, "695"]
supersedes: []
---

# L2a: the line-review skill and Vesper's one script

> Status: **waiting for the founder's yes on this plan.** Nothing below is built yet.
> Issues: [#695](https://github.com/nickejanssen/arcwright/issues/695), [#635](https://github.com/nickejanssen/arcwright/issues/635), [#697](https://github.com/nickejanssen/arcwright/issues/697). Slice L2a in the [build plan](../../design/fun-redesign/evening-design-build-plan.md).

## In short

You get three things:

1. **A checker for jokes and lines.** A second AI session, which didn't write the lines, reads them against your comedy rule sheet and fails the bad ones before you ever see them.
2. **One script for the whole evening.** About 150 lines for Vesper, from the lobby to Play again, in the order players hear them, ready for you to read at the mic. Your 24 tutorial lines sit beside them, unchanged.
3. **A 10-line sample**, so you can say "yes, that's him" or "no" before anything is recorded.

It is all writing and documents. No game code changes, nothing is recorded and no ElevenLabs credits are spent. Recording and putting the voice in the game is the next slice, L2b.

## I recommend one change to the order

**Show you the 10 lines before writing the other 140.**

As briefed, the full script is written and checked first and the sample comes last. But if the sample misses, all 150 lines are wrong in the same way and get rewritten. #635 already says you approve a sample "then the full pass". So the order would be: build the checker, write 10 lines, get your yes, then write the rest. It costs you nothing extra and risks about a tenth of the writing.

I would also put your three Voice Changer test lines (#698: one dry, one big, one serious) among the 10. Then the lines you approve on the page are the ones you read into your phone first.

## Done when

- [ ] The checker fails all 9 problem lines in the rule sheet's table and passes its 3 good ones, in a session that couldn't see the answers.
- [ ] Every moment in the evening where Vesper speaks has its lines in the script, each with an ID, the moment it plays, its caption, and whether it is voiced.
- [ ] Every reaction (a line picked because of what players did) has at least 3 versions.
- [ ] Your tutorial lines are word for word as they are in the game today. The line waiting on your yes (#680) is marked pending and left alone.
- [ ] The checker's table on the finished script shows zero fails on the lines we wrote, and it is in the PR.
- [ ] You have the 10-line sample on #695 and your answer is recorded there.
- [ ] Nothing that hints at case 1a's solution is in git or on GitHub (D-153).

## The steps

| # | Step | You do anything? |
|---|---|---|
| 1 | Write the checker: `docs/skills/line-reviewer.md`, plus the command `/review-lines` | No |
| 2 | Run the blind test (below). Fix the checker until it gets all 12 right | No |
| 3 | Write the 10-line sample, run the checker on it, post it on #695 | **Yes: say yes or give changes** |
| 4 | Write the rest of the script, including drafts of the Last Call explainer (#632) and the van and mini-game lines (#634, #665) | No |
| 5 | Write the case 1a lines in a private file that never goes to GitHub | No |
| 6 | A separate session runs the checker on everything. Rewrite fails until there are none. Run the humanizer and plain-English passes on all prose | No |
| 7 | Update the sound and music checklist for the new evening (AW-412 owes this) | No |
| 8 | Fix the knowledge-base miss listed below and add a test question for it in `team-ai/evals/` | No |
| 9 | Codex review, fix every finding, hand to the orchestrator to merge | No |

## The script, moment by moment

"Lines" are what we write. Counts are approximate and follow the table in the [evening design](../../design/fun-redesign/evening-design.md) ("His job at every moment").

| In order | ID prefix | What Vesper does | Lines |
|---|---|---|---|
| Lobby | `LOB` | Greets arrivals, hurries the host, fills a wait | 8 |
| Cold open | `OPEN` | The phone rings; "Coats on" | 2 |
| Practice case | `TUT` | Your script (24, unchanged, not counted). New: the skip card, and 3 reactions each for a room that got it right or wrong | 7 |
| Briefing room | `BRF` | Opens the file, presents tonight's four games. The case's own page is private | 6 |
| Round cards and teases | `RND` | One line per round, one before each mini-game | 10 |
| Hunts | `HUNT` | First find, a share, a hoard, someone gone quiet, a Tip-off for whoever is behind | 22 |
| Search and Find | `SNF` | Rule, reactions, result | 10 |
| Alibi Hour | `ALI` | Rule, reactions, result | 10 |
| The lock race | `LCK` | Rule, reactions, result. Written to fit either version until your comparison play | 10 |
| Battle of Wits | `BOW` | Rules and prize, right, wrong, everybody, nobody, last heart, the lifeline, the van, result, sudden death | 26 |
| Final sweep | `SWP` | "Last look. Spend everything." and the countdown | 4 |
| Last Call | `LCX` | Your explainer wording (5 drafts exist) and the one-minute nudge | 9 |
| The ending | `END`, `GOT` | The accusations flip, Truth or Got away, the verdict, awards, Play again | 26 |
| **Total** | | | **about 150** |

**How IDs work.** A prefix and a number, such as `HUNT-07`, which you say aloud before the take (as today). An ID is never reused: a cut line leaves a gap. Each row reads:

| ID | Plays when | Caption on screen | Voiced | You say | Say it like |
|---|---|---|---|---|---|
| `HUNT-07` (invented example) | A player shows the table a find | Ada has shared. | yes | Somebody's shared. I feel unwell. | Faint |

"You say" is separate from the caption because a caption can show a player's name and a recording can't.

## How the checker works

You, or a builder, give it a file of lines. It returns one row per line: the line, pass or fail on each of C1 to C12, and a rewrite for each fail, then a count. Anything that matches the never-list is blocked. It reads the rules from your sheet each time, so when you change the sheet the checker changes with it. It never edits the sheet; a rule it thinks should change goes on #695 for you.

**How we test it without it cheating.** The answers are printed in the rule sheet, so a naive test proves nothing. Instead:

1. Make a copy of the sheet with the answer table cut out.
2. Put the 12 lines, in full and shuffled, into a plain file with no verdicts. The "same line every question" fail is given as a short stretch of a quiz, because one copy of it can't show a repeat.
3. Start a fresh session in an empty folder with only the checker, the cut-down sheet and that file.
4. Compare its answers to the table. All 12 must match. If it misses, fix the checker and rerun in a new session.

One of the 9 is marked "Weak" in the sheet. The checker only says pass or fail, so Weak counts as fail (on C1).

## What stays private

- **In git:** lines that would work for any case.
- **Not in git:** the briefing page, The Truth, and any line that names a suspect, a case place or a clue. They go in `nightcap/cases/local/vesper-case-1a-script.md`, which is git-ignored.
- That folder exists only in your main arcwright folder on your PC, not in a builder's worktree (its temporary copy of the repo). Step 5 writes the file there directly, so it isn't deleted when the worktree is cleaned up. It is checked with the same checker, and the result on GitHub is a count only ("12 lines, 0 fails").

## How this task runs

Profile (from the [collaboration contract](../../conventions/human-collaboration.md)): **creative collaboration** for the lines, because whether they are funny is your taste, and **independent execution** for the checker and the documents. The tone, the rules and the evening's order are already decided (D-171, D-188, D-208, D-210), so there is no new interview. Your review points are this plan, the 10-line sample, and later the mic (D-203).

## Your steps

**Now (about 3 minutes):**

1. Open the pull request linked from [#695](https://github.com/nickejanssen/arcwright/issues/695) and click **Files changed**, then the file ending `l2a-line-review-and-one-script.md`. Read "In short" and "I recommend one change to the order".
2. Go back to #695, scroll to the comment box and type one of these, then click **Comment**:
   - `Yes` (plan approved, sample first), or
   - `Yes, full script first` (plan approved, the original order), or
   - your changes, in any words.

**Later, when the sample is posted (about 5 minutes):**

3. Open #695. The newest comment has 10 numbered lines.
4. Read each one out loud. You are checking two things: does it sound like Vesper, and can you say it without stumbling?
5. Comment `Yes`, or the numbers you don't like and a few words why ("3 is trying too hard"). A line you reject goes on the never-list in your words.

**Optional, any time:** if a joke in the game has already annoyed you, paste it on #695. The never-list is empty today and your examples are worth more than ours.

## Where the sources disagree

| Conflict | Where | What I'll do |
|---|---|---|
| You approved the rule sheet (D-210), but main still says "Draft, not approved. Until then nothing is rewritten against it" | `docs/design/fun-redesign/comedy-rule-sheet.md` on main; PR #710 makes it v1.0 and is still open | Work from #710. Its only changes to the sheet are the title, status and version; the rules are identical. Merge #710 before this PR |
| The voice script says your voice is never changed without your yes; #698 is you asking for Voice Changer | `docs/design/audio/vesper-voice-script.md`, "What we do to your recordings" | Rewrite that section for the #698 route, and keep your yes on the 3 samples as the gate |
| The evening design asks for 2 practice reactions, one right and one wrong; rule C10 needs at least 3 per reaction | `evening-design.md` "His job at every moment"; rule sheet C10 | Follow the rule sheet: 3 and 3 |
| "Zero fails on the whole script" and "keep the founder's tutorial lines" can't both hold if one of your lines fails a rule (one already does, #680) | Slice brief; D-200 | Zero fails applies to lines we write. The checker reports on yours and never rewrites them |
| Private case files are said to live in `local-case/` in one place and `nightcap/cases/local/` in another | `evening-design.md` (lines 240, 268, 403); `evening-design-build-plan.md` (line 67) | Both are git-ignored. `local-case/` is where the game loads case art and audio. The script is a writer's file, so it goes in `nightcap/cases/local/`, as the build plan says |
| Vesper is "she" in the GDD and host guide | GDD section 12; `docs/design/the-host.md` | Write him as "he" (D-173, D-209). Fixing those files is AW-402, not this slice |

## Risks

- **A long quiz can use up a pool.** Battle of Wits has 14 questions, and Play again keeps the same room. The script will say that when a pool is empty, Vesper says nothing. Silence beats a repeat. L2b has to build it that way.
- **Lines are matched to audio by position today.** The game finds a recording by beat and number (`how_to_play-07.mp3`, in `dashboard/src/tv/slots.ts`), and most new moments have no slot yet. No code or test reads the voice script file, so rewriting it breaks nothing. L2b maps each ID to a slot. This slice doesn't touch the arc file or existing recordings.
- **Numbers may move.** Sleuth counts and the finale prize are being tuned (AW-442). Lines avoid saying a number where the caption can show it, so a tuning change doesn't cost a re-record.
- **The mini-game versions aren't picked yet.** Lines react to things both versions share (a lead change, a near miss, a win).

## Knowledge-base check (D-199)

- Asked `python scripts/team_ai_cli.py search --root team-ai` two questions: "Vesper voice script lines caption line IDs comedy rule sheet recording" and "where are Vesper voice lines consumed by code, line IDs, audio manifest". Both returned "index not built" in this fresh worktree.
- Asked `nightcap-sme` the same things. It found the right documents and decisions by grep, but could not say how a voice line reaches the game.
- **The miss:** "How does a Vesper voice line get from the voice script to audio in the game?" It should find `dashboard/src/tv/slots.ts` (files named `<beat_id>-NN.mp3`), `scripts/voice_durations.py` and the voice script.
- **Fix in step 8:** route that answer from the voice script and add the question as a probe in `team-ai/evals/`.
