---
id: productroadmap.decisions.0027-timed-mini-games-end-by-their-own-rules-and-a-stall-backstop
namespace: product-roadmap
title: "ADR-0027: Timed Mini-Games End By Their Own Rules, With A Stall Backstop"
owner: Nico Janssen
status: active
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: D-163
tags: []
supersedes: []
---

# ADR 0027: Timed mini-games end by their own rules, with a stall backstop

- **Status:** Accepted
- **Date:** 2026-11-28
- **Deciders:** Founder (approved the plan on issue #536, 2026-11-28), recorded by Claude Code
- **Related:** D-163 in `docs/product/decisions-log.csv` (supersedes D-162); AW-376; [issue #536](https://github.com/nickejanssen/arcwright/issues/536); ADR 0018 (mini-game orchestration)

## Context

A mini-game phase in a story has a time limit. In version 1a that limit was 75 seconds, so a quiz close to it could be cut off before it ended, and a longer quiz could not play to a winner. A margin rule on the package's total time (D-162) was proposed to hide the risk.

The founder's rule, 28 November 2026: "if its because of an error, then it is 2x the time given to a question e.g. if every question is 15 sec then for 30 sec. If the quiz doesnt complete, then something is wrong." And earlier: "The game should go on until there is a winner ... Questions have fixed lengths for people to answer. e.g. 10 or 15 seconds to answe the question if they answer too many wrong they are out of the race"

Approval, in the Battle of Wits session, answering "Do you approve the Battle of Wits plan on issue #536?": "Approved" ([recorded on #536](https://github.com/nickejanssen/arcwright/issues/536#issuecomment-7247377423)). This ADR records what that plan approved. It adds nothing to it.

Alternatives considered:

- **A margin under the story limit (D-162).** It rejects some packages and still ends a healthy game by the clock.
- **No story limit at all.** It changes the story format and leaves a game that reports no steps with no limit.

## Decision

A healthy game ends by its own rules. A stuck game is caught by the time given to its current step. The story limit is a last resort.

### Stall backstop (part 1, pull request #540)

- A game may report its current step and that step's seconds. The engine names no game. A game that reports none behaves as before.
- On each clock check a due deadline is applied first, so a late check moves the game on instead of calling it stuck. If the step is still unchanged after 2 times its seconds, the run is cancelled through the existing cancel path with reason `stalled`. Paused time does not count.
- The story phase ends as `mini_game_error:stalled` and the host is told. Nobody wins and no reward is given.
- The public room view carries `notice: "mini_game_stalled"` during the phase that follows, and the screens say "That game got stuck, so we're moving on."
- Battle of Wits reports each question and each answer reveal as a step, both measured against that question's answer time.

### Version 1a story (part 1)

- Each mini-game phase limit rises from 75 to 600 seconds, as a last-resort cap only.
- Each mini-game result is held on screen for 10 seconds.

### Battle of Wits win rule (part 2, pull request #543)

- Choice questions give 15 seconds and sorting questions 20, then 5 seconds show the answer.
- Each player starts with 2 lives. A wrong or missing answer costs one. A sorting answer keeps the life with 2 or more items in the right place; points stay partial. A player with no lives goes to the van and keeps answering for a van score that wins nothing and changes no ranking (amended 14 December 2026 by D-197; originally they watched). A question waits for a van player unless they sat the last one out.
- If every player still in would go out on the same question, nobody loses a life for it.
- The quiz ends when one player is left, or after 15 questions or the end of the bank. A player alone plays until out of lives or questions.
- Order: players still in rank above players who are out. Players still in rank by lives, then points. Players who are out rank by how long they lasted, then points. Players level on both share a place. There is no speed tie-break.
- Catch-up help stays, for the lowest scorers still in.
- A new quiz starts with questions not yet asked; when those run out, the ones asked longest ago return first.
- Two optional, game-agnostic engine hooks support this: a game may read earlier runs of the same game when a run starts, and may score from its saved state when it ends.

## Consequences

### Positive consequences

- A healthy quiz is not cut off by a fixed part length.
- A frozen game ends after about twice one step's time instead of holding the room until the story limit.

### Negative consequences

- If the database or the server clock loop is failing, nothing can be saved, so the backstop cannot act until it recovers.
- A phone that drops out loses a life for each unanswered question.
- A bank that is too small ends quizzes before a single winner and repeats questions.

### Trade-offs

- A game that reports no step is protected only by the story limit, which is now 600 seconds in version 1a.

## References

- `docs/product/decisions-log.csv`: D-163, D-197
- `docs/roadmap/tasks/AW-376-battle-of-wits-plays-until-there-is-a-winner.md`
- Follow-ups: questions for the bank (issue #464); question kinds per round (issue #537)
