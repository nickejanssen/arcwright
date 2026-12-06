---
id: engineeringpractice.superpowers.plans.2026-12-05-aw-399-m4-four-card-report
namespace: engineering-practice
title: AW-399 M4 Four-Card Report
owner: Nico Janssen
status: active
review_by: "2027-03-05"
sensitivity: internal
source: authored
tags: [aw-399, nightcap, endgame]
supersedes: []
---

# AW-399 M4 Four-Card Report Implementation Plan

**Goal.** Make Last Call feel like filing an accusation and let the host pace the payoff from the first accusation through the winner.

**Spec.** [M4 brief on issue #609](https://github.com/nickejanssen/arcwright/issues/609#issuecomment-7439894468), [approved AW-399 plan](2026-12-04-aw-399-case-1a-playtest-fixes-real-build.md), [spec 0094](../../specs/0094-endgame-for-the-thin-version.md), and D-184 and D-187 in the [decision log](../../product/decisions-log.csv). The founder instructed this build to use the one-pin precision duel, replay a tied attempt once, and share the win if the replay ties. He will judge the evening at his playtest. The earlier design review is superseded for this build.

**Architecture.** Python owns the report offer, correctness, winners, contender eligibility, timer, scoring and retry. The API projects saved state. The React dashboard renders it and submits authenticated actions. Use existing decision, run and submission rows. The build needs no model call, database migration, dependency, deploy or spend. Use invented cases in tracked tests. Keep the real case, screenshots and rehearsal traces local.

## Before changes

M3 is the baseline at `91cd1701`. The real local API, throwaway Postgres migrated to head, Vite and headless Chrome reached the recap with a TV page and two phone seats. Two legacy reports were filed. The dashboard baseline passed 298 tests and the case checker passed A1 through A8 at 2, 3 and 4 players, with five paid choices sufficient before changes. The original Python baseline run was interrupted before it produced a result. A fresh baseline is running.

The captured report shows a sentence with dropdowns and a separate proof control. At phone width the player has to read the form structure before seeing what they are accusing someone of. The accusation TV changes who is speaking on a two-second client timer, even inside the host-paced phase. The Truth already has host paging. The Verdict shows solved status with a timed introduction of rows, which limits the room's time to read it and leaves out the near misses.

Local baseline captures in `C:/Users/nicke/aw399-shots/` have prefix `m4-before-`, including `report-360`, `report-390`, `last-call-tv`, `reveal-tv`, `truth-tv`, `result-tv` and `recap-tv`.

## Phone layout

In Chrome at 360 by 844, the invented all-expanded report measured 1,845px tall, with the file button beginning at 1,769px. With one open card and four visible summaries, the button began at 664px. The two local screenshots are `m4-layout-expanded-360.png` and `m4-layout-focused-360.png`. Keep the four summaries and let players open one card at a time so they can check progress and reach the filing action without scrolling past every other answer.

## Acceptance checklist

- [ ] An options list accepts three through six distinct visible choices with exactly one accepted value, demonstrated by `test_authored_slot_options_accept_valid_choices` and five independent option-refusal tests.
- [ ] A selectable wrong answer that the authored facts establish is refused, demonstrated by `test_authored_slot_options_refuse_proven_distractor`.
- [ ] The report only accepts options the engine offered and only accepts held evidence, demonstrated by `test_report_refuses_unoffered_and_unheld_answers`.
- [ ] All four cards count, with four right solving the case, demonstrated by `test_four_card_result_counts_each_correct_card` at zero through four.
- [ ] The one-solver rule and the D-125 wins, placings and shared branches still decide solver results, demonstrated by the individual winner tests and a result using a recorded final-race standing.
- [ ] An unsolved report with a unique closest score of at least two wins, a closest tie of two or three opens the duel, and a top score of one or zero awards the case, demonstrated by independent `test_unsolved_*` cases.
- [ ] Public room and closing reads and other players' reads contain no card correctness before The Truth, demonstrated by `test_room_and_closing_hide_card_correctness_before_truth`.
- [ ] The real host action advances exactly one accusation and each ending beat on the M4 arc, demonstrated by `test_m4_ending_advances_only_on_host_actions` and the live screenshots.
- [ ] A real admitted duel run scores a one-pin press, refuses a spectator and uses its standing to decide the evening, demonstrated by `test_duel_only_runs_for_tied_players_and_decides_winner`.
- [ ] A tied first run gets one fresh rules card and attempt and a tied second run shares the win, demonstrated by `test_duel_replays_once_then_shares`.
- [ ] A legacy case and its unchanged fixture still reach the ending, demonstrated by `test_endgame_headless.py`.
- [ ] A lost lock response can be retried and returns the same saved result, and new locks outside the visit, after its deadline or while paused are refused, demonstrated by independent API tests in `test_theory_api.py`.
- [ ] The report and the ending render at 360 and 390 phone pixels and 1280x720 and 1920x1080 TV pixels, with wrapped labels and zones that do not overlap, demonstrated by `tv-zones.test.tsx` and private screenshots.
- [ ] The report text measures at least 11px on phones, TV body text targets at least 28px at 1080p, and new text and button colour pairs pass 4.5:1, demonstrated by the browser and contrast tests.
- [ ] The local case passes at 2, 3 and 4 players and the real run reaches solved, closest and duel conclusions, demonstrated by the case checker and three loopback Chrome rehearsals.
- [ ] Every G2 critical test fails in isolation under a deliberate defect that is then restored, demonstrated by the mutation list in the handoff.
- [ ] Two quality passes score all eight rubric lines and the full diff receives an adversarial review, demonstrated by the handoff's scores, findings and fixes.
- [ ] The full G7 command list and CI pass, demonstrated by the output tails and PR checks.

## Staging

| Beat | TV and Vesper | Phones | Advance |
| --- | --- | --- | --- |
| Last Call briefing | LC-01, with four labels visible and the instructions on a solid panel. | Four cards are introduced first. **Got it** is clear. | Existing briefing flow. The report's clock starts after the briefing. |
| Last Call report | LC-02 warning and LC-03 transition, per the voice script. Show who's still working. | Review and file Suspect, Motive, Method and Evidence. **Report filed** and names of the detectives still working. | All reports filed, or the existing Last Call backstop or host control. |
| Accusations | END-01 and one detective's nomination at a time, in seat order. | Eyes up. The host sees **Next**. | Host taps through the accusations before The Truth. |
| The Truth | END-02. Case-authored explanation on dedicated pages with silence for the key reveal. | Eyes up. The host sees **Next**. | Host taps through the pages. |
| Verdict | Cards right for each detective and solved or unsolved status. END-03 to END-06 inform the outcome copy. The winner has a separate reveal. | Eyes up, with the host identified. | Host continues to the duel briefing if needed, otherwise to the winner. |
| Sudden death briefing | SD-01 with one large visual demo. One press, closest to the mark wins. Show which detectives are playing. | Contenders see the rule and ready control. Everyone else gets **Eyes up**. | Contenders ready or the host starts. The scored timer starts only after this visit. |
| Duel and replay | Show contenders and who has pressed, then the landing marks. If another attempt is needed, keep the rule visible in that visit's briefing. | One large tap target per eligible contender. Local confirmation and wait. | The engine closes the heat when the contest finishes. Host moves on from the hold. The second visit opens only after a tie. |
| Winner and closing | Name the winner or shared winners. Keep **Case unsolved** visible if applicable. SD-02 after a duel and END-07 for the closing. | Eyes up, followed by the existing private result and survey. | Host paces the winner and recap. |

### Vesper captions

- **LC-01:** “Last Call. The police are at the door. Four cards: who, why, how, and your proof. Fill them in private. Lock them in. No take-backs. I mean it. I've tried.”
- **LC-02:** “One minute. The police are wiping their feet. They never wipe their feet.”
- **LC-03:** “Every report locked. Now we find out who's a detective and who's just wearing the hat.” If some reports did not lock, start with “Reports are closed.”
- **END-01:** “Let's hear who you've named. Suspects, do try to look innocent. It is your one job tonight.”
- **END-02:** “And now, the truth.”
- **END-03 to END-06:** “Solved. One detective saw it all.” / “Solved by more than one of you. Annoying.” / “Nobody solved it. But one of you came closest.” / “Nobody solved it. The case wins.” Hold the single closest line for that winner. On a duel path, use “Nobody solved it. We have a tie.”
- **SD-01:** “A tie. How embarrassing for both of you. Sudden death. One game. One winner. One very long silence afterwards.” For three or four, say “all of you.” Use “One shot each” in place of “One winner” to reflect the possible shared finish. On the repeat, “Again. One shot each.”
- **SD-02:** “Settled. The loser may now lie down.” If shared, “Settled. The agency has to print more certificates.”
- **END-07:** “That's the evening. Fill in the survey. Honestly, please.”

## Choices and implementation

1. **Offers and validation.** Add optional fixed value IDs to `AuthoredSlot`. Concept choices use the authored concept's short name when present. For fixed concept options, accepted `needs` name the findings that prove the answer. A true authored proposition cannot be a distractor. Keep the evidence card on the player's held visible concepts and use the same offer to validate saves. Existing slots still use their original offer. Run the new A6 refusal tests before changing `engine/case/authored/models.py`, `rules.py`, and `engine/session/commit_phase.py`.
2. **Report and winner.** Compute the count from `TheoryCheck.slots`, carry it through `endgame.py`, `winner.py`, and `closing.py`, and preserve the established solver rules. Use the presence of authored options on the four-card report to enable the M4 closest rule. Store final and pending outcome data in existing decision rows. Add lock retry semantics by checking the authenticated seat and saved visit before fresh action validation. A previously accepted player lock can replay, while an automatic deadline lock is not a successful repeat of a player request. Give the M4 ending host-only advances and keep the existing capped host-paced setting for earlier arcs. Touch `api/routers/rounds.py`, `api/schemas/` and the existing theory, closing and host pacing tests where needed.
3. **Duel.** Use the existing authored mini-game phase, briefing and hold lifecycle with two conditional placements after Verdict. Pass the saved eligible roster into the mini-game runtime. Restrict the replay to the top tied tier. Register an authored one-pin mechanic, reusing the prototype's triangular sweep schedule and Python judgement. Clients submit an elapsed press position against the common schedule. Score in integer units so equal input stays tied, enforce a single press and current visit, and hold the visual result before moving on. Share a second tied result. Stay on the ordinary run and submission tables. No standings or rewards from this duel enter the policy for solver ties. Implement in `engine/arc/models.py`, `engine/session/phases.py`, `engine/session/mini_game_phase.py`, `engine/mini_games/` and the case-free Nightcap arc and package. Verify the runtime roster, no-op visits, and terminal standing before UI work.
4. **Screens.** Use the saved host page for on-screen accusation order, the existing TV zones for the ending, and the package renderer for the one-pin rules, play and result. Compare a card-by-card report and a four-card overview at 360px before choosing the default. Record the chosen layout and why. Touch `dashboard/src/screens/endgame/`, `dashboard/src/screens/round/pageSplit.ts`, `dashboard/src/api/`, relevant shared tokens and copy, and the endgame, contrast and browser tests.
5. **Private case and gates.** Back up the local case to the requested folder before editing it. Author distractors against real findings and red-team the options without consulting the findings. Keep private writing, browser captures and logs off the branch. Run the local case check in summary mode. Record the paid-choice minimum before and after. Compare private case strings of eight or more characters with each proposed diff, commit text and PR body before uploading, and report the result. Commit by exact paths. Add a dated handover line. Open the requested PR only after local gates support it and leave it for the separate reviewer.

## Review focus

- Check that the theatre never decides which player solved, won, is eligible, or has submitted.
- Check wait, retry and reconnect behavior across entry changes, including the host pressing Next twice.
- Check that arriving first gives no points and that spectators cannot submit through the API.
- Check that the result before The Truth cannot be inferred from ordering, correct option placement or early private payloads.
- Keep the untracked design review and the pre-existing package metadata directory out of all commits.
