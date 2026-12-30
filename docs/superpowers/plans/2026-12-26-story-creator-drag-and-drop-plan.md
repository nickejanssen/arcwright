---
id: productroadmap.superpowers.plans.2026-12-26-story-creator-drag-and-drop-plan
namespace: product-roadmap
title: Story Creator Drag And Drop Plan
owner: Nico Janssen
status: draft
review_by: "2027-02-28"
sensitivity: internal
source: authored
x-scope-evidence: D-233
tags: [authoring, story-creator, no-code, drag-and-drop, plan, nightcap]
supersedes: []
---

# Story Creator Drag And Drop Plan

**Status:** rejected as presented, and not a build plan. Nico turned down this plan's mock-up, partly because the research behind it was too thin. See the [correction](../../design/authoring/story-creator-research.md#correction-29-december-2026). The table of what is fixed outside a case file is still accurate for 26 December. Nothing here is built. D-233, his wish for no-code drag and drop, still stands. **Decision:** D-233. **Tasks:** AW-469 to AW-473.

## Start here

- **Nico:** nothing to do here.
- **A builder:** do not build from this plan. AW-469 to AW-473 wait for a new plan with his yes.
- **A reviewer:** read "The expert reviews".

## The answer

**Is case 1a a configurable story? The story is. Its look and its games are not.** The story creator opens case 1a today, because it uses the same file format as a new case. These parts sit outside that file:

| Part of the evening | Changed in the creator today? | Where it lives now | Task |
| --- | --- | --- | --- |
| People, places, clues, lies, rounds, the briefing and the ending words | Yes, by form | The case file | Done (AW-467) |
| Moving things by drag and drop | No, except clicking a map position | Nowhere yet | AW-470 |
| A new conversation with a person | No, only the words of one that exists | The case file | AW-470 |
| The map | Pin positions only | One shared private folder | AW-471 |
| Pictures between rounds | No | One shared private folder | AW-469, AW-471 |
| Recorded voices | No | Shared folders | AW-471 |
| Which mini-game goes in which round | No | The game's setup file, the same for every case | AW-472 |
| Quiz questions | No | One list of 14; 4 mention the Lido | AW-469, AW-472 |
| The four questions players answer | Words and choices only | The case file and the report screens | Left out, see below |

*Measured* on 26 December by reading the code and both case files.

## Buy or build

**Recommendation: keep building our own, with our own drag code and no new package.**

| Option | Good | Why not | Checked |
| --- | --- | --- | --- |
| **Our creator plus our own drag code** (pick) | Keeps the fairness check, saving, Play and robots in one place. The mock-up already drags, taps, uses the keyboard and undoes with no package | We own its bugs | The mock-up, in a real browser |
| Our creator plus [SortableJS](https://github.com/SortableJS/Sortable) | Proven list dragging, MIT licence | It reorders lists, which is one of our four kinds of drag. A new dependency | Licence at the source |
| Our creator plus [React Flow](https://github.com/xyflow/xyflow) | Best for free canvases joined by lines, MIT licence, [moves by keyboard](https://reactflow.dev/learn/advanced-use/accessibility) | Rounds are columns, not a free canvas. The creator would have to be rewritten in React | Licence at the source |
| [Blockly](https://github.com/RaspberryPiFoundation/blockly) | Drag blocks that can't be joined wrongly, Apache 2.0 licence | It looks like learning to code | Licence at the source |
| [Arcweave](https://arcweave.com/pricing) | Polished, exports JSON on every plan | A second copy of the story, no fairness check, no Play. Its API needs the Team plan | Its pricing page, through search |
| [articy:draft X](https://www.articy.com/en/articydraft/free/) | Built for game writers, free for commercial use up to 700 objects | The same second copy | Its own page, through search |
| [Twine](https://github.com/klembot/twinejs) | Free and quick | A locked place needed code when we tried it. GPL licence | [Our trial](../../design/authoring/story-creator-research.md) |

**What we take from others:** columns of cards that you drag, as in Trello; pieces that show where they fit, as in Blockly; and tap-then-tap as the second way to do every drag, which [WCAG 2.2 rule 2.5.7](https://www.w3.org/WAI/WCAG22/Understanding/dragging-movements) asks for.

**When to change our mind:** if stories need scenes joined freely by lines, look at React Flow again.

## The steps

Sizes and usage are *Guess*. The first two builds and their checks took about 5 points of the weekly limit (35% to 40%).

| Step | What Nico gets | How we will know | Size | Can run |
| --- | --- | --- | --- | --- |
| **1. Nothing borrowed** (AW-469) | A new case never shows case 1a's pictures or asks its questions, and its places can be read on the TV | A lighthouse evening is watched on the TV in every round, with case 1a's pictures on the PC | S | First, beside 2 |
| **2. Drag and drop** (AW-470) | Drag places, clues and pins on the real creator | The mock-up's moves work on a real case, are undone, saved and played | M | First, beside 1 |
| **3. Its own look** (AW-471) | Pick or add a map, drop in pictures and recordings | The lighthouse has its own map on the TV and phone | M | After 1 and 2 |
| **4. Its own games** (AW-472) | Drag mini-games between rounds, write its quiz | A swapped order is played to the ending | M, design review first | After 2 |
| **5. The expert reviews** (AW-473) | A verdict from every expert view, with everything below the bar fixed | The table below is filled in with proof | S, then fixes | Last |

**Usage:** about 15 to 20 points of the weekly limit in all (*Guess*). It was 41% on 26 December and the stop is 60%, so steps 1 and 2 go first and we look again.

## The expert reviews

Every view judges the **finished** creator and an evening made with it, in a fresh chat that did not build it. **Pass** means it meets the bar with proof. **Below** means it is fixed and the same view judges it again. The panel's players and experts are P1 to P27 in [the report card](../../roadmap/operations/nightcap-test-plan-and-report-card.md), section 2; business development, legal and compliance are new.

| View | The bar it must meet |
| --- | --- |
| Business development | A stranger can be shown it in five minutes and wants it. Nothing in it works only for Nightcap without a reason |
| Legal | We may use every library, font, picture and sound, with its notice kept. A writer is told who owns their story and confirms their rights to what they add. No copied trade dress |
| Compliance | WCAG 2.2 AA on every page, by mouse, tap, keyboard and screen reader. No personal data leaves the PC. Content limits are enforced by the engine, not the page |
| Art and design (P24, P25) | One look across the creator, TV and phone. No stand-in art left |
| Usability (P7, P26, P27) | A first-time writer makes a move, sees what broke and undoes it without the guide |
| Game design (P8, P9, P14) | Every round of a case made here has a real choice, and nobody is idle |
| Story (P11, P12, P13) | The tool helps with a hook, a turn and an ending, and never writes the story |
| Party and mystery players (P1 to P6) | The evening made here is as fun and as fair as case 1a |
| Production and quality (P10, P15 to P18) | No lost words, no crash, and the engine decides everything by rule |
| Business (P20 to P23) | It is worth its cost, and a second game could use it |

**What an AI review can't do.** These verdicts are our AI's reading of each expert, labelled *Inferred*. They are not legal advice and not a real player. Two things still need people:

- **A lawyer**, before outsiders use or buy it: writer terms, and the name "Nightcap", whose clearance is still open in [the product document](../../prd/04-non-goals.md). This costs money, so it is Nico's call.
- **A writer who can't code**, making a case from the guide alone (D-129).

**What these views already changed in this plan** (*Inferred*): tap and keyboard beside every drag (compliance, usability); a rights question when a picture is added (legal); each case's files kept apart (legal, art); no case format change without a design review (engineering).

**How the panel split on buy or build** (*Inferred*). For our own: game design, usability, engineering, architecture, product, legal, compliance, art. For a bought tool first: business executive and entrepreneur, who would rather not own an editor. That is over two thirds for our own.

## Left out on purpose

| Left out | Why |
| --- | --- |
| More or fewer than four rounds or four questions | It changes the report, the ending and the timing of the whole evening. Ask again after case 2 |
| AI that writes the story, draws the map or records the voice | People write (principle 2), and it would spend money |
| Accounts, a website, sharing | One writer on one PC until a stranger needs it |

## Open questions for Nico, one at a time

1. **Now:** is this plan, with our own drag code, a yes?
2. **Before step 4:** may a writer move Battle of Wits, or is it always the last mini-game (D-204)?
3. **Before step 5:** should the product documents stop saying "not a no-code platform" (`docs/prd/03-scope.md`) and stop parking the no-code builder (`docs/prd/04-non-goals.md`)?

## Your steps

1. Open the mock-up on your PC. Drag "A wet boot print" to "Clues not in the story" and read the line at the top. Press **Undo**.
2. Press **Map** and drag a pin.
3. Say yes, or say what feels wrong.
4. After steps 1 and 2 are built, try them on your PC. Nothing merges until you have.

## Rules for every builder

- One job per chat, Sonnet, with an independent review before merge.
- Test with the invented lighthouse case. Never copy, change or quote case 1a.
- No new package, no game name in `engine/`, no new spending.
- Look at every change on a 1920x1080 TV, a 375 px phone and a 1280 px PC.
