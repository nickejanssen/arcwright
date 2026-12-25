"""Pretend players for Alibi Hour, used by ``minigame play --simulate``.

They write a numbered made-up answer and vote for a card at random. In the tie
run everyone finds the true card every time, which leaves the scores level.
"""

TIME_NOTE = "D-215: the founder allows longer Alibi Hour games under M8."


def pretend_player(*, rules, rng, round_number, tie):
    plans = {}  # (seat, turn, phase) -> (when, payload)

    def move(turn):
        state = turn.state
        phase, me = state["phase"], turn.character
        if phase not in ("write", "vote") or me in state["ready"]:
            return None
        if phase == "vote" and me == state["subject"]:
            return None
        key = (turn.seat, state["turn"], phase)
        if key not in plans:
            if phase == "write":
                delay = rng.randint(6000, 20000)
                payload = {
                    "turn": state["turn"],
                    "text": f"Pretend answer {turn.seat + 1} for round {state['turn'] + 1}",
                }
            else:
                delay = rng.randint(3000, 8000)
                choices = state["private"][me]["choices"]
                truth = next(c["id"] for c in state["deck"] if c["truth"])
                card = truth if tie else rng.choice(choices)["id"]
                payload = {"turn": state["turn"], "card": card}
            plans[key] = (turn.now_ms + delay, payload)
        return plans[key]

    return move
