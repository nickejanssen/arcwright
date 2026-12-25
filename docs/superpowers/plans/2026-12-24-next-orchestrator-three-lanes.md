---
id: productroadmap.superpowers.plans.2026-12-24-next-orchestrator-three-lanes
namespace: product-roadmap
title: Next Orchestrator Plan, Three Lanes
owner: Nico Janssen
status: active
review_by: "2027-01-31"
sensitivity: internal
source: authored
tags: [orchestrator, nightcap, mini-games, engine, playtest, case-1a]
supersedes: []
---

# Next orchestrator plan: engine, mini-games and Nightcap

**Status:** Approved by Nico on 24 December 2026: "Approve and merge" (#744). Run on 24 December. What is left is in the [world-class work list](2026-12-25-world-class-work-list.md).
**Checked against:** `main` at `47ec3d6b`.
**Master list:** [#700](https://github.com/nickejanssen/arcwright/issues/700).

## The goal

Prove that everything built since 15 December works together in the real game, and leave tools behind so Nico isn't the only one who can test it. Three lanes run at once, and each one ends in something that improves the game.

Nico, 24 December: "Still test, but I want the next orchestrator to fir off meaningful work in all three categories."

## Why this, now

- **20 pull requests that change the game or its tools have merged since the 15 December rehearsal, with no full evening on real devices since.** The closest were speeded-up browser runs for #740 and #741, and #741's took only the unsolved path. The parts are tested; the whole evening isn't.
- **The master list is out of date.** #700 has one box ticked, though much of that work has merged. Nobody can say what is left until each box is checked.
- **Robots can take over the mechanical checks.** That saves people's time for what only people can judge: whether it is fun, funny and worth another go.

## What the checks changed

These ideas were in the earlier chat plan. Checking them against the source changed them, so don't bring them back.

| Earlier idea | What is true | Now |
|---|---|---|
| Build a robot evening from nothing | `test_1a_plays_the_whole_evening_and_uses_solver_sudden_death` already plays case 1a for 2 and 4 players. It passed on 24 December. | Add the report, player types and the private case (AW-449) |
| #551 covers the robot evening | It covers single mini-games, and #563 delivered Battle of Wits only | AW-450 covers the other three games |
| Run the balance simulation | Done in #707, and Nico approved the numbers (D-212 to D-214) | Dropped |
| Draft three case 2 premises | D-153 records that Nico writes case 2 | Dropped unless he asks |
| Replace Search and Find's emoji | The port in #723 uses a painted scene. The committed practice picture is a labelled stand-in. | Check it live, then settle #691 |

## Before any lane starts (10 minutes)

1. Read `HANDOVER.md`, this plan and #700. Check usage.
2. Confirm `main` is still at or after `47ec3d6b`, and list any open pull requests.
3. Quote Nico's yes to this plan on #700, #742 and #743. His yes covers Lanes A to C, including the local run in Lane C. It doesn't cover the #712 build, player text, spending, merging or inviting friends.
4. Start one builder for Lane A and one for Lane B, each in its own worktree. The orchestrator runs Lane C. **Only Lane C runs the live game**, so the lanes don't fight over the PC, ports or database.

Never link `node_modules` into a worktree. On 24 December, removing such a worktree emptied the main checkout's packages. Run `npm ci` in the worktree instead.

## Lane A: Arcwright engine

| | Work | Finished when |
|---|---|---|
| A1 | **Whole-evening robot report** ([AW-449, #742](https://github.com/nickejanssen/arcwright/issues/742)). Reuse the existing test's drivers. Four player types: shares all, hides all, good at games but a weak detective, does nothing. | One command plays solved and unsolved evenings with 2, 3 and 4 players, and reports waits, whether hoarding paid, who won and why, and any leak |
| A2 | **Plan the save fix** ([AW-443, #712](https://github.com/nickejanssen/arcwright/issues/712)). The game can say "saved" just before it has saved. Plan only; the code needs his separate yes. | One page: the routes affected, one recommended fix, how it fits with #418, the tests |

**If A1 stalls:** ship the report for the invented case first, then add the private case.

## Lane B: mini-games

| | Work | Finished when |
|---|---|---|
| B1 | **Pretend players for all four games** ([AW-450, #743](https://github.com/nickejanssen/arcwright/issues/743)) | `--simulate` works at 2, 3 and 4 players for Search and Find, Alibi Hour, Lock Race and Battle of Wits, including a tie |
| B2 | **Score each game against the bar** (M1 to M11 in `docs/design/fun-redesign/mini-game-bar.md`), on TV and phone screens | A table with a screenshot per game and the weakest point named |
| B3 | **Fix the worst two mechanical problems** | Before and after pictures, and tests |

B3 covers bugs, layout, timing and readability. Changes to rules, prizes, art or words go to Nico first. Sudden death's own game (#729) stays deferred.

## Lane C: Nightcap, and proof that it all works

### C1. Check everything merged since 15 December

Use the real stack, the private case, one TV screen and four phone-sized browsers. Play one solved evening and one unsolved evening with a retry. Speed up waits where the check doesn't depend on timing.

For each row, record **Works**, **Broken** or **Not checked**, with a screenshot or log line. A passing test isn't enough here. Every Broken becomes an issue and a #700 row the same day.

| Merged work | What to see in the real game |
|---|---|
| #709 joining and names | Two players can't share a name; ordinary names are accepted; phones left in an old room get the new code |
| #717, #725 errors and polling | Stop the engine for a few seconds: phones recover alone, and nothing retries every second |
| #726 launcher | Reopening the launcher doesn't strand a live game |
| #708, #715 look and map | One style across every screen; one map; zoom works |
| #711, #722 script | The words on screen match the approved script; none state an old rule |
| #731 tutorial and brief | Time to first tap; every phone has something to do; the brief is one page |
| #734 fair opening | The opening alone doesn't give away an answer |
| #733 round screens | Search, Undo, Share and visits behave, with no stacked pop-ups |
| #728 sleuths | 6 each; a win pays 1; a tie pays nobody; Tip-offs are free |
| #723, #727, #724 the three new games | Each starts, plays, finishes and pays inside the evening, with 4 players |
| #732 question editor | An edited question appears in the game, using a copy so his questions aren't changed |
| #735 mini-game events | Intro, countdown, result and reward appear in order, with no early reward |
| #736 the ending | Last Call locks for real; a solved ending names the winner; an unsolved ending hides scores everywhere, including API replies |
| #728, #736 sudden death | Two solvers play for the win |
| #740 Try again | New code, same seats, empty notebooks; not offered after a solved case |
| #741 music | Each track starts, loops and stops at its moment, and drops under the voice |

Then go down #700 and tick only boxes with evidence. Leave Nico's own boxes for his words.

**This can't prove:** real phones on Wi-Fi, sound on a real TV, reading from the sofa, natural length, or fun.

### C2. Fix what breaks

Fix blockers first, then the worst three of the rest. Small, reviewed pull requests. Retest only what changed.

### C3. The 12 lines that state old rules

Draft replacements for BOW-07, 28, 29, 30, 34, RND-14, LCX-02 and END-18 to 21, plus a check of END-22. Use the comedy rule sheet and `/review-lines`. Then Codex reviews them (D-211), and Nico approves them before anyone records. They belong to [#635](https://github.com/nickejanssen/arcwright/issues/635). Change nothing in the script until he says yes.

## The first hour

| Minutes | Lane A | Lane B | Lane C |
|---|---|---|---|
| 0 to 10 | Set up | Set up | Checks, approvals on the issues, start the game |
| 10 to 40 | A1 | B1 | C1, unsolved evening first |
| 40 to 55 | A2 | B2 | C1, solved evening; list what broke |
| 55 to 60 | Report | Report | One page for Nico |

These times are targets, not promises. B3, C2 and C3 follow in the next hour, ranked by what C1 finds.

**Good first hour:** every C1 row has an answer, and at least one robot tool runs from one command.
**Failed first hour:** time went on tools while the game itself stayed unchecked. If something must give, Lane C comes first.

## What comes next

1. **The rehearsal.** One full evening at natural length, after C2, using the [test plan](../../roadmap/operations/nightcap-test-plan-and-report-card.md). C1 doesn't replace it. It needs his yes.
2. **Nico's screening** on the real TV with one other person. After each act he says what dragged and what he would cut.
3. **Friends** (D-205). New Year's Eve is a suggestion, not a decision. Settle the public spoiler files first ([#602](https://github.com/nickejanssen/arcwright/issues/602)); he said "Not yet" on 3 December and to revisit it before friends play.

The friend test answers five questions. Each has a next step if the answer is no:

| We believe | Robots can check | People must show | If not |
|---|---|---|---|
| Secrets create drama | Whether hiding a clue ever pays | Players press each other for clues | Make hoarding visible to the room |
| The opening hooks | Time to first tap, idle phones | Talking or laughing before round 1 | Shorten the practice case |
| Mini-games are the loud peaks | Close finishes, varied winners | Losers want another go | Cut the weakest game |
| The reveal is the high point | Right winner, no leaks | The room reacts out loud | Design secret bets on rivals |
| They want more | Try again works | They ask to play again | Case 2 becomes the top job |

One group can show problems. It can't prove a hit.

## Trusting the knowledge base

SMEs and search results can be wrong. Treat every answer as a lead, and confirm it in the code, GitHub or the decisions log before using it.

For each SME answer, log the question, the verdict (right, wrong, missed or refused) and the fix. Fix each miss in the same session with a probe that would have caught it. Report the tally at handoff, so we can see whether it is improving. The target is no wrong answers; don't claim 100%.

**24 December, three SMEs asked:**

| SME | Result | Fix in this pull request |
|---|---|---|
| playtest-ops | Couldn't open the playtest plan, which sat in another domain | Plan moved to its domain; search probe added |
| nightcap | Right, and it caught two out-of-date rules in the design ledger and nine old statements in the evening design | Both documents corrected; live probe added |
| product-roadmap | Right on the freeze, D-205 and case 2. It flagged that AW-379's record was stale. | Record corrected |
| None of the three | Could say a whole-evening test exists, because SMEs don't read code | Live probe added; ask the code |

## Limits

- Three working chats at most: the orchestrator and two builders. No other agents, except one independent reviewer per important pull request.
- Stop and report if the batch uses 20% of the weekly limit. That number is a guess; adjust it after the first run.
- No spending on art, voice or sound. No new dependencies, schema changes or prompt changes.
- No case solution, suspect name or clue wording in git, issues or reports (D-153).
- Never merge without Nico's yes. Check that the exact commit is green, reviewed and has no open threads.
- Never change his art, music, recordings or writing without his yes.
- One question at a time, conclusion first, in plain words.

## Lessons to apply, and to keep adding to

Each of these cost time or trust on this project. Put the ones that matter to a builder in that builder's brief.

| Lesson | Do this |
|---|---|
| Plans were written before looking, and proposed work that already existed or was already decided | Search the code, tests, decisions log and merged pull requests before proposing anything |
| SME answers were incomplete, and SMEs don't read code | Confirm at the source; fix the miss and add a probe |
| "Tests pass" was taken as "it works" | Say what was seen in the real game, and list what wasn't checked |
| A closed issue or a report was taken as proof | Check the merged commit, the test and the screen yourself |
| Repeated CI checks and full suites for one-line fixes wasted usage | Run the focused tests, let CI run the full suite, and wait for one notification |
| Several small pushes each restarted every check | Finish the records first, then push once |
| `scope_evidence_check.py` passed locally and failed in CI, because new files weren't in git yet | Run `git add` before the local checks |
| Removing a worktree with linked `node_modules` emptied the main checkout | Never link it; run `npm ci` |
| `scripts/rehearsal.py --help` started the real game stack | Read a script before running it |
| A long simulation was cut off by a time limit | Give long jobs fewer workers and run them in the background |
| The robot can't tell whether the game is fun | Never report fun, humour or sound as tested unless people judged it |

**Keep learning.** After each lane, ask what went wrong, what was slower than it should be, and what the next chat needs to know. Put each answer where it will be used, in the same session: a rule in the owning convention, a missed fact in the knowledge base with a probe, unfinished work in an issue. Add a row here only if it fits nowhere else. Prefer a check that catches the mistake over another written rule, and remove rules that no longer help.

## Prompt for the next orchestrator

```text
You are the Arcwright orchestrator. Your job is to make Nightcap a world-class, beloved party game, and to make the Arcwright engine better as you do it. You own the outcome, not just the tasks.
Work in C:\Users\nicke\OneDrive\Desktop\arcwright.

START
1. Check my usage. Pull main.
2. Read AGENTS.md, HANDOVER.md, then docs/superpowers/plans/2026-12-24-next-orchestrator-three-lanes.md, including "Lessons to apply". I approved that plan on 24 December.
3. Tell me in five lines or fewer: what is true today, whether anything changed since the plan, and what you're starting. Then start. Don't wait for me.

RUN THREE LANES
- Lane A, engine: AW-449 (#742), then a one-page plan for AW-443 (#712). Plan only.
- Lane B, mini-games: AW-450 (#743), then score all four games against the mini-game bar.
- Lane C, Nightcap: check everything merged since 15 December in the real game. You run this one yourself.
Start one builder session each for A and B, in separate worktrees, on a cheaper model that meets the bar. Give each a complete brief: the goal, files, limits, tests, what done looks like, and the lessons that apply. Only Lane C runs the live game.
If time or usage runs short, Lane C comes first.

HOW TO WORK
- Look before you propose. Search the code, tests, decisions log and merged pull requests first. Never rebuild or re-decide something that exists.
- Use the SMEs, skills and connected tools where they help. Treat every SME or knowledge-base answer as a lead and check it at the source. Fix each miss in the same session and add a probe that would have caught it.
- Label what you tell me as verified, inferred or guess. If you don't know, say so.
- "Works" means you saw it in the real game. Passing tests alone don't count. Always list what you didn't check.
- Fix causes, not symptoms. Write tests with the change.
- Judge everything by what a player would notice. "Good" isn't done.
- Capture every finding as an issue and a row on #700 the same day.

DON'T WASTE USAGE
- Run each check once and size it to the risk. Don't poll CI. Finish everything, then push once.
- One job per chat. Hand over from pushed work when a chat gets long.
- Stop and tell me at 20% of the weekly limit for this batch.

ASK ME FIRST
Every merge. Any change to my art, music, recordings or writing. Player-facing words. Rules or prizes. Building #712. Spending, new dependencies, database or AI prompt changes. Inviting friends.
Before you ask me to merge, check the exact commit yourself: all checks green, independently reviewed, no open review threads, up to date with main. Show me screenshots of anything players see.
Never put case solutions, suspect names or clue wording in git, issues or reports.

KEEP LEARNING
After each lane, write down what went wrong, what was slow and what the next chat must know. Put each lesson where it will be used, and prefer an automatic check over another rule. Pass useful lessons to the builders. Report the SME score: right, wrong, missed, fixed.

TALK TO ME
Conclusion first, plain words, one question at a time, always with your recommendation. Don't forward builder reports.
After the first hour, give me one page: what works, what's broken, what you fixed, what you learned, and the one decision you need from me.
```
