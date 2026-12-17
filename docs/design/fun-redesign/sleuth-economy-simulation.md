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

16 December 2026. AW-442, [#705](https://github.com/nickejanssen/arcwright/issues/705). Every number here comes from simulated evenings. No people played them.

## The answer

The economy as designed is not fair. The player who wins the most mini-games wins the case 61% to 70% of the time, and at four players the person in last place before the final sweep wins 9% of the time.

Changing the number of sleuths doesn't fix it. The cause is the tie-break: when two players both solve the case, today's rule gives the win to whoever won more mini-games, so the mini-games decide. Let the solvers share the win, make three smaller changes, and the game passes all eight bars you approved, at 2, 3 and 4 players.

## Your yes or no

| | Proposed | Today or as designed | If you say no to this one |
|---|---|---|---|
| 1 | **6 sleuths each, 1 sleuth for winning a mini-game** | No change | Starting with 5 or 7 was tested. Neither helps |
| 2 | **Battle of Wits pays 1 sleuth, like the others.** No 2-sleuth finale prize | Design proposes 2 | With shared wins, a 2-sleuth finale changes who wins in 13% of evenings at 3 and 4 players. Your limit is 10% |
| 3 | **No Tip-offs** | Design proposes a free look at three points | As designed they change the winner in only 2% to 6% of evenings. Made strong enough to matter, they make losing a mini-game the smart play |
| 4 | **Everyone who solves the case shares the win** | The solver with the most mini-game wins takes it (D-125). This one changes a decision you made | The leader keeps winning 58% to 71% of the time, whichever of the other numbers you pick |
| 5 | **A tie for first in a mini-game pays nobody** | Your design says nobody. The engine pays everyone tied (D-126) | Nearly as good. At 4 players the best detective lands at 37.7%, just under the 38% bar |

**Recommendation: yes to all five.** The one to think about is 4, because of how it will feel: with these numbers the win is shared in about 1 evening in 5 at two players, 4 in 10 at three and 2 in 3 at four. If that is too many joint winners for a competitive game, the next thing to test is a sudden-death mini-game between the solvers, which is what already happens when nobody solves and two people are closest. I haven't simulated that.

## The options against your eight bars

Each cell reads 2 players / 3 players / 4 players. **Bold** misses the bar. 20,000 evenings per option and player count; every percentage is within about 1 point.

| Option | 1. Leader wins (max 60 / 50 / 50) | 2. Last can still win (min 60) | 3. Last does win (min 30 / 20 / 15) | 4. Gain from losing on purpose (max +1) | 5. Gain from winning game 1 (min +3) | 6. Finale prize changes winner (max 10) | 7. Best detective wins (min 65 / 48 / 38) | 8. No wins, can still solve |
|---|---|---|---|---|---|---|---|---|
| A. As designed | **70** / **63** / **61** | **57** / **30** / **19** | 33 / **16** / **9** | -8 / -8 / -8 | +15 / +21 / +23 | 8 / 9 / 8 | **64** / **46** / **36** | yes |
| B. A without Tip-offs | **71** / **63** / **61** | **53** / **27** / **17** | 33 / **16** / **9** | -9 / -9 / -8 | +17 / +21 / +24 | 9 / 9 / 8 | **65** / **47** / **36** | yes |
| C. A, finale pays 1 | **68** / **61** / **60** | **47** / **30** / **17** | 31 / **17** / **9** | -8 / -8 / -8 | +15 / +20 / +23 | 5 / 5 / 5 | 65 / **47** / **36** | yes |
| D. A, no Tip-off at round 2 | **70** / **63** / **61** | **58** / **30** / **19** | 33 / **16** / **9** | -8 / -9 / -8 | +17 / +21 / +24 | 9 / 9 / 8 | **65** / **47** / **36** | yes |
| E. A, Tip-off only if one player is alone in last | **70** / **63** / **61** | **58** / **29** / **17** | 33 / **16** / **9** | -8 / -9 / -8 | +15 / +21 / +24 | 9 / 9 / 8 | **65** / **47** / **36** | yes |
| F5. A, start with 5 | **69** / **60** / **58** | 60 / **34** / **23** | 33 / **17** / **10** | -7 / -7 / -7 | +13 / +18 / +20 | **11** / **13** / **12** | 65 / **48** / **37** | yes |
| F7. A, start with 7 | **70** / **64** / **63** | **55** / **27** / **16** | 34 / **16** / **9** | -8 / -9 / -9 | +16 / +22 / +25 | 5 / 5 / 4 | **63** / **45** / **34** | yes |
| G. A, solver ties go to whoever needed fewest sleuths | 57 / 39 / 30 | 66 / **46** / **35** | 43 / 29 / 22 | -1 / -1 / -1 | **+2** / **+2** / **+2** | 6 / 5 / 3 | 73 / 58 / 47 | yes |
| H. A, solver ties shared | 58 / 39 / 30 | 96 / 95 / 94 | 42 / 28 / 21 | -2 / -1 / -1 | +5 / +3 / **+3** | 9 / **13** / **13** | 66 / **48** / **37** | yes |
| I. H, finale pays 1 | 57 / 39 / 29 | 96 / 96 / 94 | 43 / 29 / 22 | -3 / -2 / -1 | +6 / +4 / +3 | 6 / 8 / 8 | 66 / 48 / **38** | yes |
| J. I, no Tip-offs | 59 / 40 / 30 | 81 / 81 / 76 | 41 / 29 / 21 | -5 / -2 / -1 | +9 / +6 / +4 | 6 / 8 / 8 | 67 / 49 / **38** | yes |
| **J-tie. J, a tied mini-game pays nobody (recommended)** | **Pass:** 59 / 40 / 30 | **Pass:** 81 / 75 / 72 | **Pass:** 41 / 28 / 21 | **Pass:** -5 / -2 / -1 | **Pass:** +9 / +6 / +5 | **Pass:** 6 / 7 / 7 | **Pass:** 67 / 49 / 38 | **Pass** |
| K. I, with a Tip-off that always finds something needed | 46 / 31 / 24 | 100 / 99 / 100 | 54 / 35 / 26 | **+4** / **+2** / +1 | **-8** / **-5** / **-3** | 3 / 4 / 4 | **61** / **44** / **33** | yes |

Numbers are rounded. Where a rounded number sits on the bar, bold shows which side the unrounded one fell (I and J at 4 players are 37.5 and 37.7; J-tie is 38.3). For options C, I, J, J-tie and K, column 6 compares a finale paying 1 with a finale paying nothing.

## The two risks, measured

### A. The tie-break hands the case to the mini-game leader

In every simulated evening where the leader and at least one other player both solved, the leader won. That situation is common: two or more players solve in 25% of evenings at two players, 53% at three and 72% at four.

It gets worse as the case gets easier, because more people solve:

| Mini-game leader wins the case (2 / 3 / 4 players) | Hard case (about 1 in 5 players solve) | Middle case (about half) | Easy case (about 4 in 5) |
|---|---|---|---|
| Today's tie-break (A) | 57 / 45 / 39 | 70 / 63 / 61 | 85 / 84 / 84 |
| Solvers share the win (H) | 55 / 40 / 31 | 58 / 39 / 30 | 54 / 35 / 26 |
| Fewest sleuths needed (G) | 54 / 39 / 30 | 57 / 39 / 30 | 58 / 43 / 36 |
| Recommended (J) | 55 / 40 / 31 | 59 / 40 / 30 | 55 / 36 / 26 |

(The difficulty rows were run with J. J-tie differs from it only in what a tied mini-game pays.)

To settle it, share the win between solvers (item 4). "Fewest sleuths needed" brings the leader down as far, but it makes a mini-game win nearly worthless (+2 points), it leaves the last player with no route back in most evenings at 3 and 4 players, and it would reward players for not searching.

### B. What a tied mini-game pays

About 1 mini-game in 7 ended with a partial tie for first at 3 and 4 players (that rate is an assumption). At 2 players the two rules are identical, because a tie is the whole room and already pays nobody.

| | Tie pays everyone tied (engine today) | Tie pays nobody (your design) |
|---|---|---|
| As designed, last player wins, 3 / 4 players | 16% / 9% | 18% / 11% |
| Recommended, best detective wins, 3 / 4 players | 48.5% / 37.7% | 49.3% / 38.3% |
| Recommended, finale prize changes winner, 3 / 4 players | 8.0% / 8.1% | 6.6% / 6.7% |
| Recommended, last player can still win, 3 / 4 players | 81% / 76% | 75% / 72% |

To settle it, pay nobody (item 5). It is what your design already says, it is easier to explain on a rules card, and it is slightly better on most measures. The cost is a few points on "last player can still win", which stays well over the bar. It is a small engine change and a change to D-126.

## How much the results depend on my guesses

I had no playtest data for how good players are, how much they share or how big the case is. So I re-ran the recommended option 200 times with all of those picked at random from a wide range. This is how often each bar still passed:

| Bar | 2 players | 3 players | 4 players |
|---|---|---|---|
| 1. Leader doesn't run away with it | 86% | 100% | 100% |
| 2. Last player can still win | 96% | 81% | **72%** |
| 3. Last player does win | 100% | 100% | 100% |
| 4. Losing on purpose doesn't pay | 100% | 100% | 100% |
| 5. Winning a mini-game is worth it | 94% | **76%** | **62%** |
| 6. Finale doesn't decide it | 100% | 98% | 98% |
| 7. Best detective wins clearly more | **44%** | **40%** | **36%** |
| 8. Fair case is solvable | 100% | 100% | 100% |

The plan called a bar solid if it passed in 80% or more. So:

- Solid: the leader, the last player winning, no reward for losing on purpose, and the finale.
- Depends on the case: whether winning a mini-game is worth it at 3 and 4 players. If the case is easy or players share a lot, most people solve anyway and an extra sleuth buys little. At 4 players the same goes, the other way, for "last player can still win" when the case is hard or nobody shares.
- Weak: how often the best detective wins. It passes at my middle settings, by 0.3 points at four players, and fails in most other combinations. In an easy case everyone solves and shares, so being better shows up less. How hard the case is will matter more to this than any sleuth number. That is one to watch in the friend playtest.

The same grid on the economy as designed (A) passes bar 1 in only 11% to 33% of combinations, so the main finding does not depend on the guesses.

## What this can't tell us

- Whether it is fun, or whether a shared win feels like winning.
- Anything about case 1a itself. The simulation uses made-up cases (24 places, 5 finds to prove everything) and never opened a case file. AW-441 is what checks the real one.
- Whether there is time on the night to spend the sleuths.
- How people react to the rules. The pretend players don't bluff, gang up, or decide to coast.
- Tip-offs as theatre. Vesper handing one to a player who is losing may be worth having for the laugh. This only measures what they do to the result.

## Where this differs from the approved plan

- The bars did not move. Options H, I, J, J-tie and K were added after a first small run showed the tie-break was the cause, so the recommended row was found by looking. The full run and the sensitivity grid came after.
- The grid ran on A, J and J-tie, 2,000 evenings per combination.
- The plan's "good at mini-games" and "ladder" player types are in the script but were not run. Skill was varied through the best detective's advantage and the difficulty levels.
- It is slower than the plan's target of 17 minutes: about 41 minutes.

## Run it yourself

In a terminal, from the repository's top folder, with Python 3.11 or later. No installs, no accounts, no cost.

```bash
python scripts/economy_simulation.py --presets nightcap/economy/case-1a-presets.json --grid
```

It prints the tables when it finishes. Measured on an 8-thread Windows laptop: 34 minutes for all options and the grid on A and J, plus 7 for the grid on J-tie. The seed is fixed, so you get the same numbers. For a one-minute rough version, drop `--grid` and add `--evenings 1500`. Every number above is a setting in `nightcap/economy/case-1a-presets.json`.
