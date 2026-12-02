---
id: nightcap.design.fun-redesign.mocks
namespace: nightcap
title: Fun redesign mocks
owner: Nico Janssen
status: draft
review_by: "2027-01-15"
sensitivity: internal
source: authored
x-scope-evidence: none
tags: [fun-redesign, battle-of-wits, mock, aw-389, aw-390]
supersedes: []
---

# Fun redesign mocks

> Status: Draft. Throwaway design mocks for the founder to react to. Nothing here is approved, and none of it is product code.
> Last updated: 2026-12-02
> Canonical path: docs/design/fun-redesign/mocks/README.md
> Tasks: AW-389 (#565, make Battle of Wits fun), AW-390 (#570, make case 1a feel like a game)

## What is here

| File | What it is |
|---|---|
| `battle-of-wits-round.html` | A tap-through mock of one full Battle of Wits round for three players: join, a ten-second how-to-play demo, a staged intro, "what you just saw", stakes, question 1, lock-in, the staged reveal, lives lost, question 2 (fast-forward), the final question and its reveal, standings, and the winner taking the prize back into the case. |

The mock is a throwaway. It exists so the founder can approve or redirect the look, the pacing and the host's voice before anyone builds the real thing (the agreed plan in #565 and #570). It is not a starting point for code: nothing here goes into `dashboard/`, `engine/` or `nightcap/`. The fonts load from Google Fonts only because the mock is a hosted page; the art direction's self-hosted font rule applies to the product, not to this sketch.

## How to use it

- Tap **Start**, then **Next** and **Back**. **Replay beat** plays the current beat again. Arrow keys also work on a computer.
- **Style direction** switches between three looks at any beat (below).
- **Show** picks the TV or the phone. On a phone you see one at a time; on a computer both sit side by side.
- Sound starts on the first tap and is made in the browser (placeholder synth). **Sound on** at the top mutes it.
- Under the screens, each beat names the fun-bar line it is meant to pass (from the draft fun bar, `docs/conventions/fun-bar.md`, PR #582) and what to look for, so each beat can be marked pass or fail.
- You play Detective Ash on the phone. Quill and Moth are invented, and every answer is scripted. If you tap a different answer, the mock says so and plays the script.
- Adding `#b=8&s=noir&v=tv` to the address opens beat 8 in style B on the TV view.

The scene, the client and the three detectives are invented for this mock. No case content is used. Every question can be answered from the "what you just saw" beat, which is fun-bar line M9.

## The three style directions

| Direction | Mood board | Vesper plays | What it feels like |
|---|---|---|---|
| A. Deco quiz night | `docs/design/moodboards/seance-1928.md` | Master of Ceremonies | Gold on black, a deco sunburst, brass cameo chips, a warm serif (Fraunces). The founder's first-ranked wrapper and register (warm, theatrical). |
| B. Rain-lit case board | `docs/design/moodboards/neon-noir.md` | The fixer who runs the back room | Cool rain over near-black, one amber lamp, pinned answer cards, cyan ID-scan chips, a technical grotesk (Space Grotesk). The most "detective agency" of the three. |
| C. Ringmaster spotlight | `docs/design/moodboards/big-top-1899.md` | Ringmaster | Red curtains, a marquee of bulbs, a spotlight, playbill chips and ticket-stub phone cards, a poster slab (Rozha One). The loudest, most showy of the three. |

The 1a framing is a dysfunctional detective agency competing for one client (`docs/design/session-1-variants/1a-agency-race.md`). None of the twelve mood boards is an agency, so each direction dresses the agency in one board's look.

## Questions for the founder

1. **Which direction feels right: A, B or C?** Or a mix, for example C's staging with B's colours. Recommendation: C for Battle of Wits, because the reveal is the show and the Ringmaster register makes reveals land loudest; the tradeoff is that it is the furthest from the art direction's "not a game show" line (next question).
2. **The art direction says "Not a game show. No point-total shouting, no lit-up buzzer aesthetic"** (`docs/design/nightcap-art-direction.md`, section 1), while 1a says "the score is shown loudly". The mock shows lives and standings loudly but has no points totals or buzzers. Is that the right line, or should 1a break the art-direction rule on purpose?
3. **Is the pacing right?** The reveal takes about 8 seconds against about 4 to answer. Too slow, too fast, or right for a living room?
4. **Is a "what you just saw" scene the right source of questions?** It makes every question answerable (M9). The benchmark study also suggests some questions about people, where one player fools another (`docs/design/fun-redesign/party-game-benchmarks.md`, section 4.2, item 1, PR #578). The mock does not show that yet.
5. **Does Vesper sound like Vesper here?** The lines are new and drafted for this mock only; nothing was taken from the line libraries.
6. **Does the prize land?** The winner interviews the client first and gets one extra investigation. Is that enough to care about, and is "what this changes in the case" clear?

## What happens after approval

Approving a direction approves the look and pacing for a build spec, not the build itself. The next step is a short spec for Battle of Wits that names the chosen direction, the beats, and the fun-bar lines it must pass, for the founder to approve before any code.
