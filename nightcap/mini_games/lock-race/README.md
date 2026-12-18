# The Lock Race (lock-race)

Status: draft, v0.1.0. Port of the founder's MG-3 draft (L3a, PR for MG-3).

## What a player sees

Every agent picks the same lock at once. A needle sweeps a brass track and a gold line drifts across it. Tap while the needle is on the gold to set the pin. There are four pins, each faster and narrower than the last. First to set all four wins. At the whistle, the most pins wins.

- A hit sets the pin.
- A miss drops your last pin (frozen decision, founder 17 Dec 2026: keep the draft's miss rule).
- Two misses in a row jam your pick for two seconds.
- A 3-2-1 count-in comes first. Taps before the go are refused.

## Who decides what

Python owns the rules: `engine/mini_games/plugins/_lock_race.py`. The phone sends only `{"tap": true}`. The engine judges the tap against its own clock at the moment it arrives, so a phone cannot report a better time. The gold line is a pure function of the run's start and a seed, so the screens draw the same line the engine judges against. TypeScript only draws and submits.

- Finish order is by the engine's clock, never by which message arrived first among simultaneous ones.
- After the first racer finishes, the race stays open for `settle_ms` (1.5 s) so the other screens see it and later finishers still rank.
- Finishes within `heat_ms` (50 ms) are a dead heat. A tie pays nobody (D-212 to D-214); the result says so.
- No finish: most pins wins; ties on pins go to whoever reached that count first, within `heat_ms` it is a tie.
- Racers with no pin share last place.

## Decisions to know about

- **4 pins here, 3 pins in Steady Hands (D-198).** They are different games. Steady Hands is a 25-second accuracy game (closest total wins). The Lock Race is a race. Neither replaces the other, and this PR does not touch the arc: `agency-race-1a.arc.json` still binds Steady Hands. Whether to bind the Lock Race anywhere is the orchestrator's call.
- **Result text** reads "4 pins in 31.2 s" or "3 pins", never raw numbers (#683). The pin count rides the existing `claim-counts` outcome key; the finish time comes from the last floor state the TV saw.
- **No titles** ("Chief Inspector" versus "Agency Director" in the drafts): the screens only say "agent" and use names.
- **One Vesper.** Her lines show in the TV's Vesper box. No second portrait is drawn.
- **Fonts and network.** Nothing is fetched. No web fonts.

## Known limit: network delay

Judging uses the engine's arrival time. A phone on a slow link loses a few tens of milliseconds to a phone on a fast one. `grace` (18 per mille of the track) widens the gold a little and `heat_ms` calls near-simultaneous finishes level. The drawn needle on a phone depends on the clock sample the server sends with each state.

## Known limits to decide on before an arc binds it

- **Judging time.** The engine judges at the moment it handles the tap (after the run lock), not at the moment the network delivered it. Under a lock queue the later tap can be judged a little later. The reviewer flagged that a 100 ms phone delay already shifts a pin-4 tap by about a third of its gold. Options when this matters: clamp a phone-estimated server time into the window `[received_at - cap, received_at]`, or subtract a measured half round trip. Not done: the founder's rule is that the phone never supplies a time, so this is a decision for him, after a live test on a throttled phone.
- **Pause.** The game clock is wall time. A pause during the count-in or a jam lets it run on. Not handled here.
- **Dropped pin and the tie-break.** `reached` is reset when a pin drops, so the "got there first" tie-break counts from the last change in pin count.
- **Tie list.** When the top two tie, the TV lists all racers together, because the engine reports no places on a tied lead (D-212 to D-214).

## Not tried live

A real phone session, sound, the real Vesper portrait, touch and pinch behaviour, reduced motion, and pausing mid-race.

## For L3b (#699)

One-line verb: "Tap when the needle hits gold." Tease for the lobby: "Four pins. One lock. First one in wins." Prize: one extra sleuth. The engine gives `winners` (a list of seats, empty on a tie) plus a readable summary per seat ("4 pins in 31.2 s").

## Lines written for this game (all DRAFT, Codex to review)

See the PR description for the full list.
