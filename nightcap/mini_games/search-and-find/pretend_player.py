"""Pretend players for Search and Find, used by ``minigame play --simulate``.

A person finds things by looking at the picture. A pretend player cannot look,
so it reads where the wanted things are from the saved run, then takes a made-up
2 to 7 seconds to "spot" one. Now and then it taps empty floor and freezes.
"""

from datetime import datetime, timedelta

FIND_MS = (2000, 7000)
MISS_CHANCE = 0.1


def empty_spot(spots, decoys):
    """A point of the picture that no object covers."""
    areas = [a for group in spots.values() for a in group] + list(decoys)
    grid = [(x / 20, y / 20) for x in range(1, 20) for y in range(1, 20)]
    return max(
        grid,
        key=lambda point: min(
            ((point[0] - x) ** 2 + (point[1] - y) ** 2) ** 0.5 - reach
            for x, y, reach in areas
        ),
    )


def pretend_player(*, rules, rng, round_number, tie):
    plans = {}  # (seat, finds so far, misses so far) -> (item or None, when)

    def move(turn):
        state = turn.state
        me = turn.character
        finds = state["finds"].get(me, 0)
        misses = state["misses"].get(me, 0)
        # In a tie every seat follows one plan, so each take is a dead heat.
        key = (0 if tie else turn.seat, finds, misses)
        item, at = plans.get(key, (None, None))
        stale = at is not None and item is not None and item not in state["wanted"]
        if stale and tie and item in state["claims"]:
            stale = False  # the rest of the seats take it at the same moment
        if at is None or stale:
            if not state["wanted"]:
                return None
            opens = rules.get("lead_ms", 0)
            start = max(turn.now_ms, opens)
            at = start + rng.randint(*FIND_MS)
            miss = not tie and rng.random() < MISS_CHANCE
            item = None if miss else rng.choice(state["wanted"])
            plans[key] = (item, at)
        if item is None:
            x, y = empty_spot(state["spots"], state["decoys"])
        else:
            x, y, _ = state["spots"][item][0]
        # The count-in, or a freeze that ends after it: taps before are refused.
        ready = rules.get("lead_ms", 0)
        until = state["frozen_until"].get(me)
        if until:
            since = datetime.fromisoformat(until) - datetime.fromisoformat(
                state["opens_at"]
            )
            ready = max(ready, ready + since // timedelta(milliseconds=1))
        return max(at, ready), {"action": "tap", "x": x, "y": y}, ready

    return move
