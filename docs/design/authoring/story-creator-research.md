---
id: engineeringpractice.design.authoring.story-creator-research
namespace: engineering-practice
title: "Story Creator: What Good Looks Like And What Beats It"
owner: Nico Janssen
status: draft
review_by: "2027-03-26"
sensitivity: internal
source: authored
x-scope-evidence: D-231
tags: [authoring, story-creator, no-code, research, twine, panel]
supersedes: []
---

# Story Creator: What Good Looks Like And What Beats It

> Current version: v1.2
> Last updated: 2026-12-29
> Status: Draft, step 0 of [AW-466](../../roadmap/tasks/AW-466-story-creator.md). Approves nothing.
> Canonical path: docs/design/authoring/story-creator-research.md
> Next: [the build plan](../../superpowers/plans/2026-12-26-story-creator-build-plan.md)

## Correction, 29 December 2026

This research missed decisions we already had, so do not use its answer on its own.

- **The graphical tool for reading and changing stories without code was decided long before this.** It is called Visual Storyworld ([scope](../../prd/03-scope.md#visual-storyworld-roadmap)). D-122 says viewing, editing and building are one graphical tool, and to adopt one first. D-114 says to build only what makes Arcwright unique. D-232 later left building and adapting both open.
- **The earlier comparison of story tools** is in [section 4 of the competitor document](../../product/2026-11-15-competitor-and-prior-art.md). It has articy:draft X, Arcweave and Twine passing D-122.
- **Where it stands:** Nico rejected the first drag-and-drop mock-up. articy is not adopted, not bought and not installed. He agreed to try it on a private copy of a case, then put that [on hold](https://github.com/nickejanssen/arcwright/issues/359#issuecomment-8170545370) on 28 December. Build or adopt is still his open choice.

## The answer

**Build a small creator of our own, on the question editor's pattern.** Copy the best habits of the tools below. Adopting Twine, articy or Arcweave would give us a map of scenes quickly, but nothing we saw in any of them checks whether a mystery is fair, and that is where a writer needs help.

Two measurements make this cheaper than the plan expected:

- **The fairness check is fast enough to run while you type.** On the real case it took about 1.4 seconds (*Measured*, 26 December). It was recently made about six times faster ([#768](https://github.com/nickejanssen/arcwright/pull/768)).
- **"Play from this scene" looks practical.** Robots on the real engine reached round 4 of the invented case in 2.7 seconds and finished the evening in 5.6 (*Measured*, one evening, two robot players).

## How a case is changed today

An AI walked through this on 26 December. It is not a writer's time. The invented case was edited; the real case was only counted and checked, never changed or copied. No live game was started, so the game steps come from the code and from earlier measurements.

**The real case:** 3,164 lines in one file. The words a writer writes come to about 8,400, spread over 139 facts, 76 things to do and 24 places or people. 38 of the 139 facts are hidden bookkeeping that no player sees.

### Change one line

| Step | Where | Wait |
| --- | --- | --- |
| Find the line among 3,164 | The case file, in a code editor | Not timed; it depends on the person |
| Change it without breaking a quote or comma | Same file | Not timed |
| Check it | Terminal: `python -m engine.case.authored <file> --arc-id nightcap-agency-race-1a` | 4.4 s |
| Make a new room: type `new` | The launcher window | Not timed |
| Join again with the TV and at least two phones | TV and phones | Not timed |
| Press Start, which checks the case again | Phone | 8.4 s for the first start ([#747](https://github.com/nickejanssen/arcwright/issues/747), 24 December) |
| Sit through the tutorial and the opening | TV | 181 s set in the game file, unless the host skips |
| Play to the round you changed | TV and phones | Up to 5 minutes of choices a round, plus its mini-game |

**Correction to the handoff page:** a changed case does not need the engine restarted. The code reads the file again for each new game (`cached_arc_case` in `engine/session/case_seating.py`). A room already playing keeps the old words.

### Add one clue

The clue has to be written in **four separate parts of the file**, joined by ID codes typed by hand: the fact, the place that gives it, the truth it helps prove, and the answer it supports.

| What was tried on the invented case | What the check said |
| --- | --- |
| Wrote the clue and stopped, so nobody could ever find it | **PASS.** No warning |
| Left only one way to reach a truth | `truth 't_who' has fewer than two routes` |
| Mistyped one ID | `opportunity 'o_gate' refers to unknown concept 'c_legder'`, and the other nine checks did not run |
| Made a place need a clue nobody can find | Three rules failed for one mistake, in ID codes |

**What this tells us:**

1. The slow part is getting back to the moment you changed, not the checking.
2. The check knows the right things but says them in code.
3. It has a gap: a clue nobody can find passes. The invented test case already contains one.
4. It proves logic, not sense. In that same test case the closing line blames the porter while the accepted answer is someone else, and it passes. Only a person playing it would notice.

## The two routes, tried

| | Adopt: Twine | Build: our own |
| --- | --- | --- |
| Tried how | Opened in a browser, no account, 26 December. Made a story, wrote a scene with three links | [Clickable mock-up](https://claude.ai/artifact/4wNPMuA3m6bBL4AqgvmcAQ) with the invented case. Private to Nico |
| Very good at | Starting in seconds. Typing a link makes the next scene on the map. "Test From Here" sits on every scene | Changing a clue shows at once what broke, in plain words. Play from any round |
| Fell short | A scene that opens only after a clue needs code: `(if: $ledger is true)[...]`. Nothing ever set `$ledger`, so that scene could not be reached, and no warning appeared | It is a mock-up. Its notes really check the story, with a shortened copy of our rules; its game is pretend |
| Still needed | An importer, a convention for clues, lies and truths, and an export and import on every change | The page itself, saving, and a real play button |
| Not checked | Playing the test: the page opens a new tab, which this browser blocked | A person using it who isn't an AI |

**The other two, read only** (both need an install or an account):

- **Arcweave:** the free plan [may not be used for commercial projects](https://arcweave.com/pricing). Pro is $15 a member a month, billed yearly. The free plan includes JSON export.
- **articy:draft X FREE:** [commercial use is allowed, with 700 objects a project](https://www.articy.com/en/articydraft/free/), on Windows and macOS. Our real case has 139 facts, 76 things to do and 24 places before any links, so it would probably fit (*Inferred*).

**A ready-made creator for this kind of mystery:** one search, found nothing. It turned up AI generators and templates, not an editor that checks fairness. Chinese-language tools for scripted mystery games were not searched.

## The panel, named before judging

All views are **Inferred**: our reading, not anything these people said.

- **Players and craft, P1 to P27**, from [the test plan, section 2](../../roadmap/operations/nightcap-test-plan-and-report-card.md).
- **Five expert lenses**, from [expert personas](../../agents/expert-personas.md): Product Lead, Storyteller, Developer Stakeholder, Engineering, CEO Advisor.
- **Five writers and makers of cases:** Nico writing case 2; a mystery novelist who can't code; a game master who prepares in an evening; an editor who hunts plot holes; a level designer.
- **Four makers of tools or mysteries, chosen for the evidence below:** Nintendo (Super Mario Maker), Media Molecule (Dreams), inkle (Inky), and the makers of The Case of the Golden Idol.

## The evaluation: one row for each thing Nico asked for

| Nico's word | What good looks like | What beats it | Who says so |
| --- | --- | --- | --- |
| **Intuitive** | The page shows a story: rounds, places, clues, lies, the truth. No IDs, no code words | You tap a truth and every clue that leads to it lights up | **Fact:** Media Molecule [swapped menus and sliders for gestures](https://www.gamedeveloper.com/design/how-media-molecule-designed-a-fun-and-robust-toolset-for-i-dreams-i-) so people without a technical background could join in. **Inferred:** P7 easily confused, P26, P27, novelist, Storyteller |
| **Easy** | Every note says what is wrong, why it matters and where to fix it. Undo always works | It catches what a tired writer misses: a clue nobody can find, a lie nobody can catch | **Fact:** Golden Idol's makers say they ["failed to create a reliable framework for mystery building"](https://www.gamedeveloper.com/design/case-of-the-golden-idol) and leaned on playtests. The [Three Clue Rule](https://thealexandrian.net/wordpress/1118/roleplaying-games/three-clue-rule) asks for at least three clues to each conclusion; our check asks for two ways. **Inferred:** plot-hole editor, game master, P4, P17 |
| **Fun** | Making is the enjoyable part, with something to try in the first minute | Robots play your case and you see where they got lost | **Fact:** Nintendo wanted [more than a course editor](https://www.nintendoworldreport.com/interview/37850), with playful extras from Mario Paint. Dreams uses "Stealth Create": simple tasks that lead deeper. **Inferred:** P3 easily bored, P8, P14 Hazelight lens, level designer |
| **Immersive** | You see it as a player does: on a phone, in the round, holding the clues you would hold | You change the words while playing and carry on from the same moment | **Fact:** Inky [remembers your choices and fast-forwards you to where you were](https://github.com/inkle/inky) after an edit. **Inferred:** P1, P11 to P13, Nico writing case 2 |
| **No code** | No file and no terminal after the page opens | A stranger finishes a small case from the guide alone (D-129) | **Fact:** in our Twine trial, one locked scene already needed code. **Inferred:** novelist, P21, P27, Product Lead |
| **Quick to iterate** | Change to playing it in under 5 minutes (*Guess*, from the handoff page) | Under 30 seconds to the round you changed (*Guess*; the robots' share was under 3 seconds on the invented case) | **Fact:** Nintendo built Mario Maker so you could [make a course, then instantly edit it](https://www.nintendoworldreport.com/interview/37850). Hazelight's director says [trying ideas is quick and polish is the hard part](https://www.techradar.com/au/gaming/split-fiction-preview). **Inferred:** P9, P10, Engineering, game master |

### What the other lenses add (*Inferred*)

| Lens | What they ask of the creator | Where it lands in the plan |
| --- | --- | --- |
| P2 skeptical, P5 party fan, P6 ADHD player | Cases that are fair, quick and never leave anyone idle | Robots report who had nothing to do (step 4) |
| P15 engineer, P16 architect, Engineering | One copy of the case, and the engine's own check, never a second set of rules | Step 1, and every step after |
| P18 playtest, P19 research | Tie what players missed to the clue itself, and never call robots a playtest | Steps 4 and 7 |
| P20 product manager, P22 executive, P23 private equity, CEO Advisor | Small steps, each useful alone, with a point to stop | The stop rule after step 2 |
| Developer Stakeholder | Keep the case file open and documented, so another tool could still be used | The file format does not change |
| P24 artist, P25 art director | It should look like part of Arcwright's world, and show the real screens | Step 1 reuses the question editor's look |

### Nico's inspirations, and what each one asks of the creator

| Inspiration | What we checked | What it asks for (*Inferred*) |
| --- | --- | --- |
| Jackbox | A supplier says it built [a content tool for Jackbox's writers, editors and artists](https://brainhub.eu/portfolio/jackboxgames/) (its own claim) | Writers need their own tool, not the engineers' files |
| Hazelight (It Takes Two, Split Fiction) | About [20 to 30% of ideas are cut](https://www.videogameschronicle.com/features/interviews/split-fiction-game-interview/) | Make throwing an idea away cheap: undo and saved versions |
| Sunderfolk | Looked for how its missions are made, found nothing | People in one room, on phones: test on phones, not only a PC |
| Mario Party, Civilization V | Not researched for this | "One more go": always leave the writer one small next thing |
| RollerCoaster Tycoon | Not researched for this | Show what guests think. Robots should say where they got stuck |
| Minecraft, Roblox | Not researched for this | Making and playing are the same place |
| Murdle | Not researched for this | A small, complete case is worth making. Start new writers there |
| Dungeon Crawler Carl, Knives Out, Archer, Slow Horses, Psych, Sherlock | Tone references (D-171, D-188) | Nothing for the tool. They guide what Nico writes in it |
| Skyrim, No Man's Sky, Pokemon, Unravel 2 | Looked at our own notes, found nothing for a creator | None |

## How the panel split

**The question:** adopt a writing tool, or build a small one of our own?

| View | Who | Count |
| --- | --- | --- |
| **Build small** | P3, P4, P8, P10, P11, P12, P13, P14, P16, P17, P20, P26, P27; Product Lead, Storyteller, Engineering; Nico as writer, novelist, game master, plot-hole editor, level designer; all four makers | 25 |
| **Adopt first** | P15 expert engineer, P21 entrepreneur, P22 executive, P23 private equity; Developer Stakeholder, CEO Advisor | 6 |
| **No view on the route, only the result** | P1, P2, P5, P6, P7, P9, P18, P19, P24, P25 | 10 |

25 of the 31 with a view is 81%, past the two thirds in D-228. **It does not settle the question.** Building our own changes earlier decisions, so it is Nico's.

**The best argument against:** our own tool is ours to look after, and nobody outside has asked for it yet. The plan answers it by building one thin loop first and stopping if it isn't quicker and more fun than today. **The novelist's condition:** it must feel like writing, not filling in a form.

## What we take, and what we don't

| Take | From |
| --- | --- |
| Play from any point | Twine |
| Go back to the same moment after an edit; jump from a problem to its place | Inky |
| Easy tasks first that lead deeper | Dreams |
| Making and playing in one place | Super Mario Maker |
| A preview, review and undo that never lose work | Our own question editor |

| Leave | Why |
| --- | --- |
| A canvas of boxes and arrows | It shows the order of scenes. A Nightcap case is mostly about which clues prove what |
| Rules written as code | It fails "no code" |
| AI that writes the case | Architecture principle 2: people write |

## How small detective game teams build their writing and scene staging tools

Checked 29 December 2026. These are facts about other teams. They approve nothing here.

- **The Incident at Galley House (2026).** The story lives in spreadsheets outside the engine. A script checks it, turns it into data, and one key press reloads the running game. The team built its own scene tool to place and time characters. Its designer never learned the engine, Godot. [Read: the programmer's account](https://eviltrout.com/blog/2026-07-28-building-galley-house/).
- **The Roottrees are Dead (2025).** Also spreadsheets feeding Godot. The programmer says the sheets became prone to human error, and that they partly wished they had built a small web app for the data. [Read: the programmer's account](https://eviltrout.com/blog/2025-01-27-building-the-roottrees/).
- **Yarn Spinner Story Solver.** In closed testing, not released. Its makers say it checks story logic and finds content players can't reach and places they get stuck. It is the nearest thing found to our case checks, so compare the two before extending ours. [Read: product page](https://www.yarnspinner.dev/storysolver).
- **StoryNexus.** Failbetter's public tool for making games like Fallen London. Its worlds were due to go offline on 27 January 2026 after about 12 years in maintenance, with little play. [Read: closing notice](https://www.failbettergames.com/news/storynexus-worlds-will-shut-down-on-27th-january-2026).

**What this suggests (inferred):** keep the story outside the engine, make every change quick to see, and give writers a simple way to stage scenes. Our tool covers words and checks. It does not yet cover pictures, voices, movement, music or timing.

## The founder's idea: you write the arcs, the game master fills the gaps

Restated by the founder on 29 December 2026: what if someone could build the story arc and side arcs, and an AI model filled in the gaps as a great dungeon master would? It is recorded here as an idea. No scope, prompt or build is approved.

- **What fits already:** the author owns the truth and the outcome, characters speak only from what they know, and each element can be written or generated ([architecture 1.6](../../architecture/01-overview.md#16-the-dungeon-master-analogy)).
- **What is missing in code, checked the same day:** there is no side arc in `engine/arc/models.py`. `generative_triggers` on a beat is declared but nothing in `engine/` or `api/` reads it. Of the `generative_elements` settings, only `killer_assignment` was found in use.
- **What others do (search extracts, not played):** Hidden Door starts from authored worlds and moved to a model-driven game master in October 2026 ([review](https://arcanumrpgs.com/blog/hidden-door-review)). A preprint tested human-written scripts plus live AI with 12 people and reports better coherence with slightly less player freedom ([summary](https://arxiv.org/abs/2611.01954)).
- **Limits any version must keep:** AI does not change the truth, the winner or the proof, and does not invent a clue. A written line is the fallback.

## What was not checked

- No person has used the mock-up yet. No real game was started, and no phone or TV was used.
- Robot timings are from the invented case. The real case is bigger and will be slower.
- Quotes and facts about other tools come from the linked pages, read on 26 December by an AI reader; interviews are the makers' own account. The TechRadar, VGC, Brainhub and Three Clue Rule facts come from search extracts, not the full pages.
- Twine's own reference page on testing did not load, so what is said about Twine is what was seen in the trial.
