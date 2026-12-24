"""Pretend players for Lock Race, used by ``minigame play --simulate``.

Each waits for the marker to reach the gold, then taps with a made-up wobble,
so some taps miss. The engine's own hit test says when the gold is under the
marker, and the engine still judges every tap.
"""

from engine.mini_games.plugins._lock_race import is_hit

REACTION_MS = (300, 1500)
WOBBLE_MS = 90


def pretend_player(*, rules, rng, round_number, tie):
    plans = {}  # (seat, pin, when its sweep began, taps so far) -> when

    def move(turn):
        state, me = turn.state, turn.character
        if me in state["finish"]:
            return None
        pin, since = state["pins"][me], state["since"][me]
        ready = max(since, state["jam_until"][me], state["lock_until"][me])
        key = (0 if tie else turn.seat, pin, since, state["last"][me][0])
        if key not in plans:
            earliest = max(turn.now_ms, ready) + rng.randint(*REACTION_MS)
            wanted = next(
                (
                    at
                    for at in range(earliest, turn.deadline_ms, 10)
                    if is_hit(rules, state["seed"], pin, since, at)
                ),
                None,
            )
            if wanted is not None:
                wobble = 0 if tie else int(rng.gauss(0, WOBBLE_MS))
                wanted = max(ready, wanted + wobble)
            plans[key] = wanted
        at = plans[key]
        opens = max(ready, rules["lead_ms"])
        return None if at is None else (at, {"tap": True, "at_ms": at}, opens)

    return move
