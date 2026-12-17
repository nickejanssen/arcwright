---
id: engineeringpractice.superpowers.plans.2026-12-16-aw-442-economy-simulation
namespace: engineering-practice
title: AW-442 Simulate The Sleuth Economy And Tune Catch-Up
owner: Nico Janssen
status: active
review_by: "2027-01-31"
sensitivity: internal
source: authored
tags: [aw-442, nightcap, evening-design, economy]
supersedes: []
---

# AW-442 Simulate the sleuth economy and tune catch-up: plan

**Status:** approved by the founder on 16 December 2026 ("Yes, approve the simulation plan with 60%", recorded on #705) and built. Results: `docs/design/fun-redesign/sleuth-economy-simulation.md`, which also lists where the build differs from this plan. The resulting economy numbers need his separate yes. Issue [#705](https://github.com/nickejanssen/arcwright/issues/705), task record `docs/roadmap/tasks/AW-442-simulate-the-sleuth-economy-and-tune-catch-up.md`.

## The short version

I'll write a small program that plays about 20,000 pretend evenings for each set of numbers, at 2, 3 and 4 players, and counts who wins and why. You get one page back: a table of options, and one set of numbers I recommend for your yes. It uses no AI and costs nothing to run.

Before running anything, this plan fixes what "fair" means, so I can't pick the definition after seeing the results:

- The mini-game leader wins the case less than half the time.
- The player who is last on the Ledger before the final sweep still wins a real share of the time.
- Losing a mini-game on purpose never helps.
- The 2-sleuth finale prize changes the winner in no more than 1 evening in 10.
- The best detective at the table still wins clearly more often than anyone else.

Three things I expect the simulation to test hard. They come from reading the rules and the code, and none is measured yet:

1. **More sleuths or fewer may not fix the leader problem.** When two or more players solve the case, today's rule gives the win to whoever won the most mini-games (D-125). In an easy case where most players solve, the mini-game leader wins almost by definition. If that is what the numbers show, the lever is the tie-break, and I'll say so.
2. **At 2 players, the Tip-off may cancel the first prize exactly.** The winner of mini-game 1 gets 1 sleuth and the loser gets a free look worth 1.
3. **At 4 players, the Tip-off may not be catch-up at all.** After mini-game 1, three of the four players are tied for fewest wins, so three of them get one.

One decision is yours: the pass bar at 2 players. See section 7.

## 0. Task contract

- **Interaction profile:** independent execution, as the task record says. The founder's approval of the plan comes first, and his yes on the resulting numbers is a separate approval (evening-design.md, "What needs your yes", item 3).
- **Scope:** a script, its tests, a preset file and a short report. No change to the engine, the arc, the schema, any screen or any dependency. L3b and L4c apply the numbers later.
- **Branch:** `claude/aw-442-economy-sim-85eec4`, as dispatched.

### Is AW-441 (#704) a blocker?

**No. It informs this work and does not block the simulation.**

- The task record says the simulation "uses AW-441's proof sets". AW-441 is open with no branch or PR as of 16 December.
- The simulation needs only the shape of a case: how many places there are, and how many looks a proof takes. Those are inputs. It runs on synthetic cases over a range of shapes and never opens a case file.
- Part of AW-441 already exists. The case loader's rule A3 refuses a case that one player cannot solve within the budget (`docs/specs/0093-engine-spine-for-the-thin-version.md:125`, `engine/case/authored/rules.py:302`).
- What does wait for AW-441: any claim about case 1a itself. The report will say "for a fair-play case of this shape". When AW-441 lands, its counts for case 1a (numbers only) can be fed in and the run repeated in minutes.

## 1. The model of an evening

### What happens, in order

| Step | What the model does | Source |
|---|---|---|
| Start | Every player gets 6 sleuths. One pool for the whole evening; unspent sleuths carry over | `evening-design.md:409`; `nightcap/agency-race-1a.arc.json:24`; `engine/session/choices.py:152-155`; spec 0093 line 163 and 168 |
| Hunt 1 | Each player spends some sleuths. A new look costs 1. Several players can take the same look | spec 0093 lines 115 and 132; `engine/session/choices.py:708` |
| Mini-game 1 (Search and Find) | A standing is drawn. The top tier gets 1 sleuth | `evening-design.md:278`; `engine/session/mini_game_reward.py:120-168` |
| Round 2 card | Whoever has won the fewest prize sleuths gets a Tip-off | `evening-design.md:411` |
| Hunt 2, mini-game 2 (Alibi Hour) | As above, prize 1 | `evening-design.md:279` |
| Round 3 card | Tip-off again | `evening-design.md:411` |
| Hunt 3, mini-game 3 (lock race) | As above, prize 1 | `evening-design.md:280` |
| Mini-game 4 (Battle of Wits) | Prize 2. Last place gets the lifeline, which raises their odds in this game | `evening-design.md:281, 299`; D-202, D-204 |
| Final-sweep card | Last Tip-off. The finale's 2 count towards "prize sleuths won" | `evening-design.md:411` |
| Final sweep | Players spend what is left | `evening-design.md:96` |
| Last Call | Four cards: suspect, motive, method, evidence. Solved means all four right | D-184 |
| Winner | See below | `engine/session/winner.py` |

### How the evening is won

1. One player solves: they win.
2. Several solve: most mini-games won, then the lowest sum of placings across all mini-games, then a shared win (D-125; `engine/session/winner.py:66-91`). A mini-game where the whole room ties is won by nobody (`winner.py:49-55`).
3. Nobody solves: the player with the most cards right wins, if that is at least 2 (D-187; `winner.py:94-104`).
4. A tie for closest goes to sudden death, up to two attempts, and can still end shared (D-187; the `contest` beat in the arc).
5. Nobody has 2 cards right: no winner.

The simulation imports `decide_winners` and `decide_closest` from `engine/session/winner.py`. They are pure functions, so the winner rule in the simulation is the one in the game and cannot drift from it.

### Where design and engine disagree today

| Topic | Design says | Code or arc today | What the simulation does |
|---|---|---|---|
| Mini-game order | Search and Find, Alibi Hour, lock race, Battle of Wits | Battle of Wits is in round 1, then Search and Find, then Steady Hands; no round 4 mini-game (`agency-race-1a.arc.json`, `beats`) | Simulates the design order (D-204). L3b changes the arc |
| Finale prize | 2 sleuths | No finale slot; every reward is 1 | 2 by default, with 0 and 1 compared |
| Tip-offs | Three free looks by rule | Do not exist; no config field for them | Modelled as config, on and off |
| Partial tie for first in a mini-game | "A tie says plainly that nobody gets it" (`evening-design.md:293`) | Every player in the top tier is paid, unless the top tier is the whole room (D-126; `mini_game_reward.py:139-166`) | Default follows the engine. "A tie pays nobody" is run as a sensitivity check. L3b needs to know which wording goes on the rules card |
| Nobody solves | Closest detective wins | Same (D-187) | Same. The older GDD line saying no one is crowned is superseded |

### What the design leaves open, and what I propose to assume

| Not specified | Assumption | Checked by |
|---|---|---|
| Who picks the Tip-off place, and how good it is | A random look that no player has taken yet, so it can miss | Also run "as good as an aimed look" (the most generous case) |
| What happens when every place has been visited | The Tip-off becomes a random look that this player has not taken | Case sizes of 16, 24 and 36 places |
| Whether a find shared on the TV counts as held by the others | A shared useful find counts for another player with probability 0.5 | 0, 0.5 and 1 |
| Whether a questioning costs like a search | Yes, 1 sleuth (D-183). The model has one kind of look | Not varied |
| How strong the lifeline is | Last place's mini-game weight is multiplied by 1.3 in the finale only | 1.0, 1.3 and 1.6 |
| Who is "last place" for the lifeline when tied | All tied players get it | Not varied |
| How sudden death resolves | By mini-game skill among the tied players; 10% end shared | Not varied |
| Whether there is time to spend 11 sleuths | Yes | Reported as a risk for the rehearsal; the simulation cannot measure time |

## 2. Inputs

Every economy number is a field in a preset JSON file. Nothing is a constant in the script. With `--arc <path>`, the starting budget and existing reward amounts are read from the arc file (`choice_config.budget`, `mini_games[].reward.amount`), as the task record requires; the preset supplies what the arc does not have yet.

| Field | Default | Meaning |
|---|---|---|
| `economy.starting_budget` | 6 | Sleuths per player at the start |
| `economy.prizes` | `[1, 1, 1, 2]` | Sleuths paid per mini-game slot, finale last |
| `economy.tie_pays` | `top_tier` | `top_tier` (engine today) or `nobody` |
| `economy.tipoff.enabled` | `true` | Catch-up on or off |
| `economy.tipoff.before_hunts` | `[2, 3, 4]` | Which cards hand one out |
| `economy.tipoff.looks` | 1 | Free looks per Tip-off |
| `economy.tipoff.max_recipients` | `null` | `null` means all tied players, as designed; a number means nobody gets one when more players than that are tied |
| `economy.lookup_cost` | 1 | Price of a new look |
| `case.places` | 24 | Looks available in the case |
| `case.proof_looks` | 5 | Looks a perfect player needs for all four cards; must be at most the starting budget |
| `case.options_per_card` | 4 | Sets the odds of a blind guess |
| `players.count` | 2, 3, 4 | All three are always run |
| `players.profile` | `equal` | See below |
| `players.styles` | mixed | Spending style per seat, drawn at random |
| `players.share_probability` | 0.3 | Chance a useful find is shown to the room |
| `players.skill_correlation` | 0 | Whether good detectives are also good at mini-games |
| `rules.lifeline_boost` | 1.3 | Finale help for last place |
| `run.evenings`, `run.seed` | 20000, 442 | Sample size and seed |

### How a pretend player works

Each player has three numbers:

- **Aim**: the chance that a paid look lands on something the proof needs, rather than a random place. It rises a little as useful finds appear on the shared board.
- **Read**: the chance they get a card right once they hold its proof. Without the proof they guess, with better odds the more of it they hold.
- **Mini-game weight**: their odds of placing well. Standings are drawn from the weights (a standard Plackett-Luce draw), with a chance of ties.

Profiles:

| Profile | Table |
|---|---|
| `equal` | Everyone identical. This isolates what the rules do on their own |
| `ace_detective` | One player with clearly better aim and read, average at mini-games |
| `ace_gamer` | One player clearly better at mini-games, average as a detective |
| `ladder` | Strong, good, fair, weak (cut to 2 or 3 seats as needed) |

Spending styles, the three named in the task:

- **Spread**: splits what they have roughly evenly over the hunts left.
- **Hoard**: spends 1 per hunt and the rest in the final sweep.
- **Follow the board**: spends like spread, with a bigger aim bonus from shared finds.

### Which of this is guesswork, and how it is kept honest

Read from the design or the code: the order of the evening, the prizes, the Tip-off rule, the winner rule.

**Guesses, with no playtest data behind them:** aim, read, the size of the board bonus, share probability, case size, proof size, tie frequency, lifeline strength and how skilled people differ.

A simulation can prove whatever its guesses assume. Three guards:

1. **A grid.** The recommended option is re-run with each guess moved low and high, one at a time, and with a few hundred random combinations of all of them. A bar is reported as "holds" only if it passes at the defaults and in at least 80% of the random combinations. The report names the guess that flips each failing bar.
2. **The solve rate is reported as a curve.** How hard the case is will likely matter more than any sleuth number, so the headline bars are shown at low, middle and high solve rates, never as one blended figure.
3. **Paired runs.** Options are compared on the same pretend evenings (same seed, same mini-game results, same luck), so a difference between two rows comes from the rule and not from noise. Every percentage is printed with its 95% interval.

## 3. What is measured

**Definitions.**

- **Trailing player**: the player or players with the fewest prize sleuths won, which is what the room can see on the Ledger and what the Tip-off rule uses. Read at two checkpoints: after mini-game 2 (halfway) and at the final-sweep card (after the finale). The sweep card is the headline.
- **Mini-game leader**: the single player with the most mini-games won at Last Call. Evenings with no single leader are counted separately and left out of that percentage.
- **Win**: a sole win counts 1, a win shared by k players counts 1/k.

**Measures.**

| Question | Measure |
|---|---|
| Can the trailing player still win? | **Mathematically can:** hold the rivals' cards as they ended up, give the trailing player the best possible remaining looks and all four reads right. Do they win or share? This accounts for a rival who also solved and beats them on the tie-break |
| Does the trailing player win? | **Actually does:** how often they won, played normally. Reported next to their fair share (1 divided by players) |
| How far can the leader pull ahead? | Gap in sleuths received by the sweep (median, 95th percentile, maximum); how often the mini-game leader wins the case; how often nobody else can mathematically win before the sweep starts |
| Does the 2-sleuth finale prize decide too many games? | Same evenings with the finale paying 0, 1 and 2, race result unchanged. Share of evenings where the winner changes. The finale win's effect on the tie-break is reported separately, since it exists at any prize |
| Do Tip-offs do anything? | Same evenings with Tip-offs on and off: trailing win rate, leader win rate, share of evenings where the winner changes, and how many players got a Tip-off at each card |
| Can losing be a strategy? | Same evenings, one player throws mini-game 1 on purpose. Change in that player's win rate |
| Do mini-games still matter? | Change in win rate from winning mini-game 1 alone |
| Does skill still matter? | The ace detective's win rate against their fair share, with catch-up on and off |
| Can a player with no wins solve? | Two numbers: every generated fair case is solvable with 6 sleuths and no prizes or Tip-offs (a yes or no check), and how often such a player actually solves |
| What decides evenings? | Share won by a lone solver, by each tie-break, by closest, by sudden death, and with no winner |

**Options compared**, each at 2, 3 and 4 players:

| | Option | Why it is in the table |
|---|---|---|
| A | As designed: 6 start, prizes 1/1/1/2, Tip-offs at three cards | The proposal |
| B | A without Tip-offs | Is catch-up doing anything? |
| C | A with a 1-sleuth finale | Is the 2 too strong? |
| D | A with no Tip-off at the round 2 card | The card where nearly everyone qualifies |
| E | A with a Tip-off only when one player alone is last | Catch-up aimed at one person |
| F | A with 5, and with 7, starting sleuths | How much the starting number matters |
| G | A, but several solvers are split by fewest sleuths spent before mini-game wins | A diagnostic for risk 1 only. It would change D-125, so it is recommended only if A to F cannot meet the leader bar, and it would need the founder's yes |

## 4. Proposed pass bars

Set now, before any run. Measured with the `equal` profile unless the row says otherwise.

| # | Bar | 2 players | 3 players | 4 players | Why |
|---|---|---|---|---|---|
| 1 | Mini-game leader wins the case | at most 60% | under 50% | under 50% | The task's own target: mini-games help, detective work decides. At 2 players a coin flip is already 50% (see section 7) |
| 2 | Trailing player at the sweep card can mathematically win | at least 60% | at least 60% | at least 60% | In most evenings the last ten minutes should still be live for them |
| 3 | Trailing player at the sweep card actually wins | at least 30% | at least 20% | at least 15% | A bit over half their fair share: behind, but it happens often enough that people have seen it |
| 4 | Throwing mini-game 1 on purpose | gains at most 1 point | at most 1 point | at most 1 point | Catch-up must never make losing the smart play |
| 5 | Winning mini-game 1 | adds at least 3 points | at least 3 points | at least 3 points | The other direction: if catch-up cancels the prize, the mini-game is decoration |
| 6 | The finale prize (2 instead of 0, sleuths only) changes the winner | at most 10% of evenings | at most 10% | at most 10% | "The finale prize cannot decide the case alone" (`evening-design.md:413`) |
| 7 | **Skill still matters:** the ace detective wins (`ace_detective` profile) | at least 65% | at least 48% | at least 38% | About 1.3 to 1.5 times their fair share. Fair catch-up must not turn a detective game into a raffle |
| 8 | A player with no mini-game wins can solve a fair-play case | every case | every case | every case | The task's second target, checked as yes or no on every generated case |

If no option passes every bar, the report says so plainly, names the bars in conflict and recommends the least bad option. I won't move a bar after seeing results without saying so in the report.

## 5. Tests

In `scripts/tests/test_economy_simulation.py`, stdlib plus pytest, synthetic fixtures only.

1. Same seed and preset give identical output; a different seed gives different evenings.
2. Sleuths are conserved: received = 6 + prizes won, spent never exceeds received, Tip-off looks are free.
3. Prize payout: sole winner, partial tie under `top_tier`, partial tie under `nobody`, whole-room tie pays nobody.
4. Tip-off recipients: fewest prize sleuths, all ties included, finale's 2 counted at the sweep card, `max_recipients` respected, none when disabled.
5. The winner comes from `engine.session.winner`: one case each for lone solver, mini-game wins, placings, shared, closest, closest tie, no winner.
6. "Mathematically can": true for a trailing player who can solve alone; false when a rival already solved and beats them on every tie-break; false when they have no looks left and cannot reach the needed proof.
7. Paired runs: turning Tip-offs off leaves every mini-game standing unchanged, so comparisons are like for like.
8. Fair case: every generated case is solvable within the starting budget; a preset with `proof_looks` above the budget is refused.
9. Spending styles: hoard holds sleuths for the sweep, spread does not; neither overspends.
10. Metrics on a hand-built set of five evenings with known answers, so a percentage cannot be computed over the wrong denominator.
11. `--arc` reads the budget and reward amounts from a small fixture arc.
12. The script's source contains no game name.

## 6. Where it lives and what comes back

- `scripts/economy_simulation.py`: one file, a few hundred lines, stdlib only (`random`, `json`, `argparse`, `statistics`, `hashlib`) plus the import of the engine's pure winner functions. Game-agnostic: it knows about players, budgets, prizes, looks and cards, and no game names. Rule-based, no model calls.
- `nightcap/economy/case-1a-presets.json`: options A to G and the default guesses. Game numbers are content, so they sit in the game's folder. No case content.
- **Seeding:** every random draw comes from a `random.Random` keyed by a SHA-256 of (seed, evening number, stream name). Not Python's `hash()`, which changes between runs. Separate streams for mini-games, looks and reads keep paired runs aligned.
- **Runtime target:** under 2 minutes for the options table and under 15 for the full sensitivity grid on a laptop. This is a target; the report will state the measured time. Tests use small runs and finish in seconds.
- **To run it** (from the repo root): `python scripts/economy_simulation.py --presets nightcap/economy/case-1a-presets.json`.
- **Step 2 deliverable:** `docs/design/fun-redesign/sleuth-economy-simulation.md`, about one page, written and then passed through the humanizer and plain-english skills. Conclusion first, the options table against the eight bars, one recommended set of numbers, what the simulation cannot tell us, and the exact command that reproduces it. The yes is asked for on #705.
- **Checks before the PR is ready:** `pytest scripts/tests/test_economy_simulation.py`, `ruff check` and `ruff format --check` on the new files, and the documentation validation CI.

### Order of work after approval

1. Model and winner wiring, tests 1 to 5 and 8 first.
2. Measures and paired runs, tests 6, 7 and 9 to 12.
3. Run options A to G, then the grid on the leading two.
4. Write the report, run the two writing skills, update the task record.
5. PR ready for review, then the independent review and Codex on the exact head.

### Knowledge base misses found while planning (D-199)

- **Ranked search is unavailable in a fresh worktree.** `python scripts/team_ai_cli.py search --root team-ai "..."` returns "index not built", so both SMEs fell back to grep. Local setup issue; the fix it names is `reindex`.
- **`arc-execution-sme` could not find where the investigation budget is specified or implemented.** It answered "not found" for budget fields, carry-over and reward payout. They are owned by `docs/specs/0093-engine-spine-for-the-thin-version.md` Part D (engineering-practice namespace) and implemented in `engine/session/choices.py` and `engine/session/mini_game_reward.py`. `docs/architecture/03-arc-execution.md` has no `Implemented by` line for either.
- **Proposed fix, in this PR at step 2** (not made now, because this dispatch is plan only and eval changes are approval-gated; approving this plan approves it): add an `Implemented by` line for the budget and reward to `03-arc-execution.md`, and one probe to `team-ai/evals/` asking "where is the per-player investigation budget defined and do unspent charges carry over", expecting spec 0093.

## 7. The one decision that is yours

**At 2 players, should "the mini-game leader wins less than half the time" be relaxed to "at most 60%"?**

With two players, one of them wins. Even if mini-games had no effect at all, the leader would win about 50% of the time, so "under half" at 2 players can only be met by making a mini-game win hurt you. At 3 and 4 players the target works as written.

**Recommendation: yes. Keep under 50% at 3 and 4 players and use 60% at 2.** Approving this plan as it stands approves that. Everything else here I can decide, and the numbers themselves come back to you with the results.
