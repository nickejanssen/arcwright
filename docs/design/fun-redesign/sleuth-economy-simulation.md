---
id: nightcap.design.fun-redesign.sleuth-economy-simulation
namespace: nightcap
title: "Sleuth Economy Simulation: Results And Recommended Numbers"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
tags: [nightcap, case-1a, evening-design, economy, aw-442]
supersedes: []
---

# Sleuth economy simulation: results and recommended numbers

17 December 2026. AW-442, [#705](https://github.com/nickejanssen/arcwright/issues/705). Every number here comes from simulated evenings, 20,000 per rule set and player count. No people played them.

## The answer

As designed, the player who wins the most mini-games wins the case 70% of the time at two players, 63% at three and 61% at four. The cause is the tie-break. When two players both solve the case, today's rule gives it to whoever won more mini-games. Changing the number of sleuths doesn't fix that. Changing the tie-break does, and the set below passes all eight bars you approved, at 2, 3 and 4 players.

## Your yes or no

Each "if you say no" figure was measured with that one item changed and the other four as proposed.

| | I recommend | If you say no to this one |
|---|---|---|
| 1 | **6 sleuths each, 1 for winning a mini-game** (no change) | Starting with 5 also passes all eight. Starting with 7 fails: the best detective wins too rarely, and at 3 and 4 players winning a mini-game stops being worth it |
| 2 | **Battle of Wits pays 1, like the others** | Paying 2 as designed passes everything except one: at four players the best detective wins 37.5% against your 38%. A close call |
| 3 | **Keep Tip-offs: a free look at a random place nobody has searched** | Turning them off also passes all eight. The last player can then still win in 81% / 75% / 72% of evenings instead of 96% / 94% / 93%, and winning a mini-game is more reliably worth it (that bar holds in 93% / 76% / 62% of re-runs with different guesses, against 78% / 56% / 44% with them on). Your choice; see below |
| 4 | **If two or more players solve, they play a sudden-death Battle of Wits for it** (changes D-125) | A shared win also passes all eight, but the night then ends with joint winners 25% / 48% / 68% of the time. Today's rule fails: the leader wins 68% / 60% / 58% |
| 5 | **A tie for first in a mini-game pays nobody**, as your design says (changes D-126) | Paying everyone tied passes everything except one: at four players the best detective wins 37.3% against your 38% |

**I recommend yes to all five.** Item 4 is the one that matters. The other four move the result by a few points.

**One known risk if you say yes.** At two players, if one of them is much better at mini-games, that player wins the case 63% of the time, over your 60% bar. Item 4 causes part of it: with a shared win the same pair sits on the line at 60%. Cheap fixes we could try, none of them tested: keep the shared win for two-player nights only, make the sudden death a one-tap game that is closer to luck, or give the lifeline to whichever solver has won fewer mini-games.

## Item 4: the choice

All three columns use items 1, 2, 3 and 5 as recommended. Figures are 2 / 3 / 4 players.

| | Sudden death (my pick) | Shared win | Today (D-125) |
|---|---|---|---|
| Mini-game leader wins the case (bar: max 60 / 50 / 50) | 57 / 39 / 30 | 57 / 39 / 29 | **68 / 60 / 58** |
| Last player can still win before the sweep (min 60) | 96 / 94 / 93 | 96 / 94 / 93 | **47 / 33 / 21** |
| Last player does win (min 30 / 20 / 15) | 43 / 29 / 22 | 43 / 29 / 22 | 31 / **18** / **10** |
| Gain from losing game 1 on purpose (max +1) | -3 / -2 / -1 | -3 / -2 / -1 | -8 / -8 / -8 |
| Winning game 1 against coming last in it (min +3) | +6 / +4 / +4 | +6 / +4 / +3 | +15 / +19 / +22 |
| Finale prize changes the winner (max 10) | 4 / 4 / 3 | 6 / 7 / 7 | 5 / 5 / 4 |
| Best detective wins (min 65 / 48 / 38) | 67 / 49 / 38 | 66 / 49 / 38 | 65 / 48 / **37** |
| A player with no wins can solve a fair case | yes | yes | yes |
| Night ends with joint winners | 2 / 3 / 3 | 25 / 48 / 68 | 8 / 5 / 5 |
| Night needs a sudden-death game | 23 / 47 / 67 | never | never |
| Leader wins, when one player is much better at mini-games | **63** / 46 / 36 | **60.01** / 41 / 30 | **71 / 62 / 59** |

I pick sudden death because it gets nearly all the fairness of sharing and still ends with one winner about 97 nights in 100. The reveal ends on a game with something riding on it.

Two things count against it. It adds a short game to about half of three-player nights and two thirds of four-player nights, and I haven't checked that the evening has the time. And it gives some of the advantage back to a strong gamer. With equal players a face-off is close to a coin flip, which flatters it. With one player winning mini-games at about 2.5 times the others' rate, that leader wins 63% at two players, over your 60% bar, and 5 points more than under a shared win at three and four. Shared also misses at two players with that player, by a hair.

How I ran the sudden death: only the players who solved take part, and one game decides it. If the top two tie, those two play once more. If that ties too, they share. That is the same "two attempts, then shared" you set in D-187. I assumed a tie in 1 attempt in 5. For "can the last player still win", reaching a sudden death counts as yes. That measure counts only what the player could find with their own remaining sleuths. It ignores proof another player might share later, so it undercounts: the true figure can be higher, in every column.

## Item 3: Tip-offs are a real choice

The bars do not require you to drop your catch-up. With Tip-offs on or off, under sudden death or a shared win, all eight pass.

- On: the last player can still win in 93% to 96% of evenings, against 72% to 81% with them off. They change who wins in about 4% of evenings.
- The rule I measured: a look at a random place nobody has searched, with no steer. When I made half of them point at something the player needs, losing on purpose started to pay at two and three players and winning a mini-game stopped being worth it.
- Keeping them unsteered removes the losing-on-purpose problem: that bar passed in 100% of re-runs at every player count, the same as with Tip-offs off. It does not remove the other cost. Winning a mini-game stayed worth it in 78% / 56% / 44% of re-runs, against 93% / 76% / 62% with Tip-offs off. (The independent reviewer's run: sudden death, the same 200 random combinations, 2,000 evenings each, seed 442. The presets command does not print it, because its random combinations also vary how often a Tip-off points at something useful.)
- Off is the safer choice if you expect Vesper's Tip-offs to drift into real hints, or if a mini-game win mattering is more important to you than the catch-up.

## What it costs in time

Estimate, not measured. A solvers-only face-off should take about 2 minutes with its intro and staged result, or about 3 if the first attempt ties and they replay. That comes from the [evening minute by minute](evening-design.md#the-evening-minute-by-minute), which gives the lock race (25 to 60 seconds of play) a 2-minute slot, and from today's sudden-death game in the arc file, which is 20 seconds of play per attempt, two attempts at most.

It fits on a four-player night, including the two in three that need it. That schedule reaches Play again at 45:30, against a target of 50 minutes within 5, so a face-off before the verdict moves Play again to about 47:30, or 48:30 with a replay. The schedule's own times are planned and haven't been timed with people, and today's sudden-death screens wait for the host to tap, so a slow host adds more. If the evening runs long, the first things to give up are the postmortem awards (1 minute) and the practice case for players who have done it (about 3 minutes).

## Read the passes with these in mind

- **Bar 6 and the finale.** You approved bar 6 as "a 2-sleuth finale changes the winner in 10% of evenings or fewer". With a shared win that fails at three and four players (10.4% and 10.3%) and passes only because the finale pays 1. With sudden death it passes at 2 (7% / 7% / 5%).
- **Bar 5 is forced first against forced last** in the first mini-game. Against playing that game normally, winning it is worth about +2.5 points at each player count.
- **Bar 8 is true by construction.** It asks whether a player who never wastes a sleuth could solve on the starting 6, and the made-up cases need 5. The measured rate at which a player with no mini-game wins actually solves is 35% / 40% / 44%. The gap between the most and fewest sleuths players have received by the final sweep is 1 sleuth at two players and 2 at three and four (medians), 3 at the 95th percentile and 4 at most.
- **Why today's rule fails.** Two or more players solve in 25% / 53% / 72% of evenings as designed. The leader and another player both solve in 18% / 29% / 35%. The leader wins every one of those, which follows from D-125 by construction.
- **Some passes are thin.** The best detective at four players passes at 38.0%.

## How much this depends on my guesses

I had no playtest data for how good players are, how much they share or how big the case is. I re-ran the recommended rules 200 times with all of those picked at random, including how often a Tip-off happens to point at something useful (anywhere from never to half the time). Share of runs where each bar passed:

| Bar | 2 players | 3 players | 4 players |
|---|---|---|---|
| 1. Leader doesn't run away with it | 100% | 100% | 100% |
| 2. Last player can still win | 100% | 100% | 100% |
| 3. Last player does win | 100% | 100% | 100% |
| 4. Losing on purpose doesn't pay | **77%** | 88% | 96% |
| 5. Winning a mini-game is worth it | **14%** | **6%** | **4%** |
| 6. Finale doesn't decide it | 100% | 100% | 100% |
| 7. Best detective wins clearly more | **30%** | **27%** | **30%** |
| 8. Fair case is solvable | 100% | 100% | 100% |

The plan called a bar solid at 80% or more.

- Solid: the leader, the last player's chances, the finale.
- Depends on Tip-offs: bar 4 needs them unsteered, and bar 5 holds less often with them on at all (see item 3 above). The low bar 5 figures in this table also include the runs where Tip-offs point at something useful.
- Weak whatever we pick: the best detective winning clearly more. In an easy case most people solve, so being better shows up less. How hard the case is will matter more here than any sleuth number. Watch it in the friend playtest.

The same test on the economy as designed passes bar 1 in only 11% to 33% of runs, so the main finding does not depend on the guesses.

By difficulty, the leader wins the case (2 / 3 / 4 players):

| | Hard (1 in 5 players solve) | Middle (about half) | Easy (4 in 5) |
|---|---|---|---|
| As designed | 57 / 45 / 39 | 70 / 63 / 61 | 85 / 84 / 84 |
| Recommended numbers, shared win | 53 / 38 / 29 | 57 / 39 / 29 | 54 / 36 / 27 |

## Other rules tested

All of these fail at least one bar: the design with no Tip-offs, with the finale at 1, with Tip-offs limited in two ways, starting with 5 or 7, or with ties paying nobody. Giving a tied solve to whoever needed the fewest sleuths brings the leader down to 57% / 39% / 30%, but winning a mini-game becomes nearly worthless (+2 points) and at four players the last player can still win in only 57% of evenings. Every row is in the presets file.

## What this can't tell us

- Whether it is fun, or whether a sudden death at the reveal feels good or cruel.
- Anything about case 1a itself. The simulation uses made-up cases (24 places, 5 finds to prove everything) and never opened a case file. AW-441 is what checks the real one.
- Whether there is time on the night to spend the sleuths, or to play the extra game.
- How people react to the rules. The pretend players don't bluff, gang up, or decide to coast.
- Tip-offs as theatre. This only measures what they do to the result.

## Where this differs from the approved plan

- The bars did not move. Shared win, sudden death and most combinations were added after earlier runs showed the tie-break was the cause, so the recommended rules were found by looking.
- The difficulty curve reports bar 1 (the leader) only, not all eight bars.
- The plan asked for the effect of the finale's tie-break to be shown separately from its sleuths. That was not separated.
- Per-cell confidence intervals are not in these tables. They are in the script's output; every percentage from the 20,000-evening runs is within 2 points.
- "Last player" leaves out evenings where everyone is level on mini-game prizes, because then nobody is last.
- A shared first place in a mini-game counts as a win when deciding who the leader is, as it does in the engine's tie-break, even when the tie paid nobody.
- Of the plan's player types, "good at mini-games" was run for item 4. "Ladder" is in the script and was not run.
- It is much slower than the plan's target of 17 minutes.

## Run it yourself

In a terminal, from the repository's top folder, with Python 3.11 or later. No installs, no accounts, no cost.

```bash
python scripts/economy_simulation.py --presets nightcap/economy/case-1a-presets.json --grid
```

It prints every table when it finishes. Allow well over an hour on a laptop for everything. For a rough version in a few minutes, drop `--grid` and add `--evenings 1500`. The seed is fixed, so the same command gives the same numbers. In the output, the recommended rules are the row `S-on`, the shared win is `L` and today's tie-break is `L-d125`.
