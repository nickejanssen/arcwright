# The Lock Race (lock-race)

Status: draft, v0.1.0. Port of the founder's MG-3 draft (L3a, PR for MG-3).

## What a player sees

Every agent picks the same lock at once. A needle sweeps a brass track and a gold line drifts across it. Tap while the needle is on the gold to set the pin. There are four pins, each faster and narrower than the last. First to set all four wins. At the whistle, the most pins wins.

- A hit sets the pin.
- A miss drops your last pin (frozen decision, founder 17 Dec 2026: keep the draft's miss rule).
- Two misses in a row jam your pick for two seconds.
- A 3-2-1 count-in comes first. Taps before the go are refused.

## Who decides what

Python owns the rules: `engine/mini_games/plugins/_lock_race.py`. The screens only draw and send a tap. The engine decides every hit, miss, dropped pin, jam and finish.

**The time of a tap is the phone's own (D-216, founder 18 Dec 2026: "Use the phone's time"; same idea as Steady Hands, D-198).** The phone sends `{tap: true, at_ms}`, where `at_ms` is when it tapped on the game clock it draws the needle by (the server-time sample it was given, counted from the start of the race). The engine keeps that beside the moment it received the tap and judges at:

1. `at_ms`, but no later than the arrival time plus the 1 s skew allowance (`CLOCK_SKEW_MS`, the same as Steady Hands). A faked future time is cut back to that.
2. And no earlier than the arrival time minus `max_lag_ms` (600 in the definition). A backdated time is cut forward to that. 600 ms covers a bad mobile link plus a wait on the run lock, and it is small enough that a tap cannot be moved far back. On the last pin the gold is about 40 ms wide either side, so a long backdate would be a cheat; 600 ms is the most a slow honest phone needs.
3. A tap whose time falls before the count-in ended, or while that racer's pick was locked or jammed, is refused with no penalty. It was never a tap on that racer's pick.

The arrival time is taken as the request reaches the engine, before the sign-in check and any wait for the database, so a busy engine never counts as a slow phone (AW-457). Unless the engine stalls for longer than the last wait at the finish, waiting on the run lock or arriving after another phone decides nothing: two phones that tap at the same game time get the same result whatever their delays and whichever the engine handles first. The same judged time is used for hits, misses, jams and finish times.

- After the first finish the race stays open for `settle_ms` (1.5 s) so the other screens see it and later finishers still rank. The deadline is never later than the run's own end.
- Finishes within `heat_ms` (50 ms) are a dead heat. A tie pays nobody (D-212 to D-214); the result says so.
- No finish: most pins wins; ties on pins go to whoever reached that count first, within `heat_ms` it is a tie. A drop resets "reached" to the time of the drop.
- Racers with no pin share last place.
- **Pause:** every time in the race is counted from its start, and resuming moves the start (and the count-in) forward by the length of the pause. So the count-in, pin timing, jams and the finish deadline all stand still during a pause, and the first finish after a pause cannot close the race early.

On the phone, a tap shows at once (sound, a held needle), and the lane stays still at the moment of the tap until the engine's next state says what it was. The phone never decides hit or miss, and a tap made while waiting is still sent.

## How long taps take

Every tap writes one `timed_submission` line in the engine's log, refused taps included. After a race, run this from the repo folder:

```
py scripts/tap_times.py
```

It reads the newest race in `.host-game/engine.log` and shows the delay from tap to engine, the wait inside the engine, the taps later than 600 ms and why any were refused. The phone's clock is the server time it was last given, so "tap to engine" also holds the time that sample took to reach the phone.

## Decisions to know about

- **4 pins here, 3 pins in Steady Hands (D-198).** They are different games. Steady Hands is a 25-second accuracy game (closest total wins). The Lock Race is a race. Neither replaces the other, and this PR does not touch the arc: `agency-race-1a.arc.json` still binds Steady Hands. Whether to bind the Lock Race anywhere is the orchestrator's call.
- **Result text** reads "4 pins in 31.2 s" or "3 pins", never raw numbers (#683). The pin count rides the existing `claim-counts` outcome key; the finish time comes from the last floor state the TV saw.
- **No titles** ("Chief Inspector" versus "Agency Director" in the drafts): the screens only say "agent" and use names.
- **One Vesper.** Her lines show in the TV's Vesper box. No second portrait is drawn.
- **Fonts and network.** Nothing is fetched. No web fonts.

## Known limits

- A tampered phone can report a false time inside the limits above (accepted, as in Steady Hands).
- **Tie list.** When the top two tie, the TV lists all racers together, because the engine reports no places on a tied lead (D-212 to D-214).

## Not tried live

A real phone session on a slow link, sound, the real Vesper portrait, touch and pinch behaviour, reduced motion, and a live pause and resume (the pause is covered by tests only).

## For L3b (#699)

One-line verb: "Tap when the needle hits gold." Tease for the lobby: "Four pins. One lock. First one in wins." Prize: one extra sleuth. The engine gives `winners` (a list of seats, empty on a tie) plus a readable summary per seat ("4 pins in 31.2 s").

## Lines written for this game (all DRAFT, Codex to review)

See the PR description for the full list.
