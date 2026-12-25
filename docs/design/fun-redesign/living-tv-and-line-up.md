---
id: nightcap.design.fun-redesign.living-tv-and-line-up
namespace: nightcap
title: "Living TV And Staged Ending: The Map And The Line-Up"
owner: Nico Janssen
status: draft
review_by: "2027-03-01"
sensitivity: internal
source: authored
x-scope-evidence: "D-225"
tags: [nightcap, case-1a, tv, ending, line-up, map, design]
supersedes: []
---

# Living TV and staged ending: the Map and the Line-up

> Version: v1.0, 25 December 2026
> Status: **Direction approved** by the founder on 25 December 2026 (D-225). The build, the final words and the new pictures each still need their own yes.
> Canonical path: `docs/design/fun-redesign/living-tv-and-line-up.md`
> Mock-up (private, opens for the founder only): https://claude.ai/artifact/RRVmM17ZVvjM3Nf2FaxTWE
> Used by: packages N2, N3 and N4 in the [work list](../../superpowers/plans/2026-12-25-world-class-work-list.md). Issues: [#772](https://github.com/nickejanssen/arcwright/issues/772), [#748](https://github.com/nickejanssen/arcwright/issues/748), [#632](https://github.com/nickejanssen/arcwright/issues/632).
> No case content is here (D-153). The mock-up's names, clues and lines are invented. All its words are placeholders.

## What was picked

- **The Map (N2).** While everyone searches, the TV shows the house. Agents walk between rooms, rooms light up when someone finds something, and in Last Call the lights go out room by room.
- **The Line-up (N3 and N4).** The suspects stand under lamps, and the TV shows who each player accused, one player at a time. On a solve the innocent lights go out one by one, then why, how and the proof each get a picture. The players then take the same stage, and their lights go out from last place to first.

Not picked: "Headlines" (full-screen news cards) and "Case file" (black bars sliding off the answers). If the Map feels too quiet with real players, try bigger full-screen cards first.

## Rules for the build

1. **No pressing during the accusations.** The mock-up first had players hold their phone to point. That was cut: the report is already sealed, so the press would decide nothing.
2. **TV first, phone second.** On a solved case each phone shows its own yes or no for a card about one second after the TV reveals that answer, so nobody's cheer gives it away. The engine must not send a phone its yes or no early.
3. **An unsolved case reveals nothing** (D-192, D-219). All the lights go out at once. No score, no yes or no, and nothing about who was right, on any screen or in any API reply. The TV names only who came closest.
4. **Public facts only on the Map.** A visit to a place that isn't on the map stays private, so the TV must not hint at it. The TV says a room was searched, never what was found.
5. **Four suspects fit** in one row, with two-line names. That is how many people case 1a lets a player accuse. A case with more needs a new layout check.
6. **Reduced motion:** things cut instead of walking, zooming or shaking.
7. **No character stands still for over a minute** (D-222), and no TV text is ever cut off (D-194). Keep it at 40 px or more at 1080p (a guess, to check from a sofa).

## Timings

These are guesses, to tune in a rehearsal. A squirm on the TV keeps today's 7 s (`dashboard/src/screens/round/ThinkingTv.tsx`).

| Moment | Length |
|---|---|
| Search: something new to look at | About every 20 s, one beat at a time, each up at least 3 s |
| Search: nobody has done anything | The house gives a beat of its own, such as a Vesper line |
| Last Call: a room goes dark | Every 30 s |
| Last Call: a sealed report gets its stamp | 3 s |
| Last Call: one lamp and a big clock | The last 30 s |
| Accusations | 6 s a player |
| Innocent light goes out | 4 s each |
| Why, how and the proof | About 18 s each |
| Verdict | 4 s a place, then 8 s for the winner |
| Awards | 7 s each, up to three |
| Whole ending, solved, four players | About 2 min 20 s |
| Unsolved, after the accusations | 17 s, then awards. The [evening design](evening-design.md) has 35 s, for the escape and Vesper's dressing-down: settle this when the ending is built |

A tie keeps both lights on and goes to today's sudden death. A shared win leaves both lights on.

## What the engine must supply

1. **Map:** each agent's latest place on the map, in order, as a public fact. Today only an unordered list of visitors per place is public.
2. **Line-up:** the public list of people who can be accused.
3. **Line-up:** which line of the truth reveals who, why, how and the proof. The TV isn't told that today.
4. **Phones:** a private yes or no per card, only when the case is solved and only once the TV has shown that answer.

## Missing pictures and sounds

- **Pictures for the Line-up:** one portrait per suspect in the same framing, an empty line-up room, and one picture each for why, how and the proof. The grey figures in the mock-up are stand-ins.
- **Pictures for the Map:** none. It uses the founder's map.
- **Sounds:** footsteps, a lamp click, a heavy lamp going off and on, a lamp buzz, and three award stings.

Follow the capability ladder (D-207) for these. Making them needs the founder's yes first.

## What this changes

- The [evening design](evening-design.md) said all accusations flip at once. They now show one player at a time.
- On 26 November the founder decided a phone shows its own result only after the verdict ([#436](https://github.com/nickejanssen/arcwright/issues/436)). On solved cases, each phone now shows its yes or no during the truth.

## Not proven yet

- No real player has seen either one. The choice rests on one AI's reading of the gameplay, UI and UX personas in the [test plan](../../roadmap/operations/nightcap-test-plan-and-report-card.md), and the same AI drew the mock-up.
- Watch in the next playtest: does everyone just follow the leader around the map?
- The mock-up hasn't been seen on a real TV or heard with sound, and it shows four players only.
