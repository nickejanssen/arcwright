"""Pretend players for Battle of Wits, used by ``minigame play --simulate``.

They answer at random after a made-up 2 to 10 seconds. Round 0 is different: it
keeps the original report, answering at once and waiting out every timer.
"""

TIME_NOTE = "D-163: M8 is a guide for this quiz, not a rule."

THINK_MS = (2000, 10000)


def answer(view, character, choice):
    """One valid answer for the open question, or ``None`` when locked in.

    ``choice`` picks which answer: the same number gives the same answer.
    """
    stage = view["stage"]
    player = view.get("player", {}).get(character, {})
    if stage["phase"] != "question" or player.get("locked"):
        return None
    index = stage["index"]
    options = [option["id"] for option in stage["options"]]
    if stage["kind"] == "choice":
        available = [o for o in options if o not in player.get("disabled", [])]
        return {
            "action": "choice",
            "question_index": index,
            "option_id": available[choice % len(available)],
        }

    pinned = player.get("pinned")
    if pinned:
        options.remove(pinned["id"])
    offset = choice % len(options)
    order = options[offset:] + options[:offset]
    if pinned:
        order.insert(pinned["position"], pinned["id"])
    return {"action": "sort", "question_index": index, "order": order}


def pretend_player(*, rules, rng, round_number, tie):
    ends = {}  # question number -> when its answer timer runs out
    plans = {}  # (seat, question number) -> when this seat answers

    def move(turn):
        stage = turn.view["stage"]
        index = stage["index"]
        legacy = round_number == 0 and not tie
        question = stage["phase"] == "question"
        if question:
            end = ends.setdefault(index, turn.deadline_ms)
        else:
            end = ends.get(index)
        if tie:
            choice = 0
        elif legacy:
            choice = turn.seat + index
        else:
            choice = rng.randrange(24)
        payload = answer(turn.view, turn.character, choice)
        if payload is None:
            # Locked in or watching. The original report waits out the timer here.
            waiting = legacy and end is not None and end >= turn.now_ms
            return (end + 1, None) if waiting else None
        opens = end - stage["answer_seconds"] * 1000
        if legacy:
            return opens, payload, opens
        seat = 0 if tie else turn.seat  # a tie needs everyone at the same moment
        if (seat, index) not in plans:
            plans[seat, index] = opens + rng.randint(*THINK_MS)
        return plans[seat, index], payload, opens

    return move
