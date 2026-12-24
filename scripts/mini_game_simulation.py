"""Drive an authored mini-game through the standalone room without a server.

Each package brings its own pretend player in ``pretend_player.py``. This file
only runs the room on a fake clock and measures what happened. See
``docs/toolkit/play-a-mini-game.md``.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

import httpx

from engine.db.orm import MiniGameRun
from scripts import mini_game_room as room

PRETEND_PLAYER = "pretend_player.py"
# M7 needs more than one round. 12 splits evenly between 2, 3 and 4 seats.
ROUNDS = 12
M8_LIMIT_SECONDS = 150  # mini-game bar, M8: intro to result under 2.5 minutes
M6_LIMIT_SECONDS = 15  # mini-game bar, M6: nobody waits longer with nothing to do
MAX_MOVES = 5000
# Boards and lock timings are drawn from the start time, so fix it per round.
FIRST_START = datetime(2026, 1, 1, tzinfo=timezone.utc)


class InvalidPlayerCount(ValueError):
    """The requested number is outside the package's supported player count."""


@dataclass(frozen=True)
class Turn:
    """What one pretend player can see when asked for its next move."""

    seat: int
    character: str
    now_ms: int
    deadline_ms: int
    # What this seat's phone is sent.
    view: dict[str, Any]
    # The saved run, standing in for what a person reads off the shared screen.
    state: dict[str, Any]


# (when, payload). ``None`` as the payload means "nothing to press until then",
# and the clock may pass the step's deadline to get there.
Move = tuple[int, dict[str, Any] | None]


def load_pretend_player(package: Path) -> dict[str, Any]:
    """Run the package's ``pretend_player.py`` without leaving a cache behind."""
    path = package / PRETEND_PLAYER
    if not path.is_file():
        raise room.NotPlayable(
            f"this package has no {PRETEND_PLAYER}, so it has no pretend players."
        )
    module: dict[str, Any] = {"__file__": str(path), "__name__": "pretend_player"}
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), module)
    return module


def checked(response: httpx.Response) -> dict:
    if not response.is_success:
        detail = response.json().get("detail", "the room refused the request")
        raise room.NotPlayable(f"simulation stopped: {detail}")
    return response.json()


async def play_round(
    package: Path,
    names: list[str],
    player: Callable[[Turn], Move | None],
    number: int,
) -> dict[str, Any]:
    """One round from Start to the result, on a clock only this function moves."""
    start_time = now = FIRST_START + timedelta(hours=number)
    registry = room.default_registry()
    app = room.create_app(package, package=package, clock=lambda: now)
    accepted = 0
    waits = [0] * len(names)
    longest = [0] * len(names)
    moved = [False] * len(names)

    def elapsed(moment: datetime) -> int:
        return int((moment - start_time) / timedelta(milliseconds=1))

    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://room"
        ) as client:
            seats = [
                checked(await client.post("/api/join", json={"name": name}))
                for name in names
            ]

            def auth(seat: dict) -> dict[str, str]:
                return {"Authorization": f"Bearer {seat['token']}"}

            first = auth(seats[0])
            game = checked(await client.post("/api/start", headers=first, json={}))[
                "game"
            ]
            run_id = UUID(game["runId"])
            seated = {
                seat[key]: name
                for seat, name in zip(seats, names, strict=True)
                for key in ("character_id", "participant_id")
            }
            for step in range(MAX_MOVES):
                # Read the saved run straight from the room's database: asking the
                # room after every move doubles the time a simulation takes.
                async with app.state.factory() as db:
                    run = await db.get(MiniGameRun, run_id)
                    if run.status in room.FINAL:
                        return {
                            "status": run.status,
                            "standings": [
                                [seated[str(member)] for member in rank]
                                for rank in (run.outcome or {}).get("standing", [])
                            ],
                            "accepted": accepted,
                            "seconds": int((now - start_time).total_seconds()),
                            "longest_waits": longest,
                            "moved": moved,
                        }
                    if run.deadline is None or room.MiniGameRuntime.stalled(run):
                        break
                    deadline = run.deadline.replace(tzinfo=timezone.utc)
                    state = room.MiniGameRuntime._mechanic_state(run)
                    views = [
                        room.build_run_view(
                            registry,
                            run,
                            room.Viewer(room.Audience.player, seat["character_id"]),
                        ).runtime_state
                        for seat in seats
                    ]
                moves: list[tuple[int, int, dict[str, Any] | None]] = []
                idle = [True] * len(seats)
                for index, seat in enumerate(seats):
                    move = player(
                        Turn(
                            seat=index,
                            character=seat["character_id"],
                            now_ms=elapsed(now),
                            deadline_ms=elapsed(deadline),
                            view=views[index],
                            state=state,
                        )
                    )
                    if move is not None:
                        at, payload = move
                        idle[index] = payload is None
                        moves.append((max(at, elapsed(now)), index, payload))
                next_move = min(moves, key=lambda move: move[:2], default=None)
                timed_out = next_move is None or (
                    next_move[2] is not None and next_move[0] > elapsed(deadline)
                )
                target = (
                    deadline + timedelta(milliseconds=1)
                    if timed_out
                    else start_time + timedelta(milliseconds=next_move[0])
                )
                passed = elapsed(target) - elapsed(now)
                for index in range(len(seats)):
                    waits[index] = waits[index] + passed if idle[index] else 0
                    longest[index] = max(longest[index], waits[index])
                now = max(now, target)
                if timed_out or next_move[2] is None:
                    # The room moves the game on when somebody looks at it.
                    checked(await client.get("/api/room", headers=first))
                    continue
                _, index, payload = next_move
                response = await client.post(
                    "/api/answer",
                    headers=auth(seats[index]),
                    json={
                        "run_id": str(run_id),
                        "submission_id": f"simulate-{step}-{index}",
                        "payload": payload,
                    },
                )
                if response.status_code == 409:
                    now += timedelta(milliseconds=1)
                else:
                    ok = bool(checked(response)["isAccepted"])
                    accepted += ok
                    moved[index] = True
                    waits[index] = 0
    raise room.NotPlayable(
        "the pretend round did not finish. Check the package's rules and timing."
    )


def tied_for_first(standings: list[list[str]]) -> bool:
    """No places, or a shared top place: nobody wins (D-213)."""
    return not standings or len(standings[0]) > 1


async def simulate(package: Path, players: int) -> dict[str, Any]:
    opened = room.load_playable(package, room.default_registry())
    definition = opened.definition
    if not definition.min_players <= players <= definition.max_players:
        raise InvalidPlayerCount(
            f"this package needs {definition.min_players} to {definition.max_players} players."
        )
    pretend = load_pretend_player(opened.package_path)
    names = [f"Pretend player {index}" for index in range(1, players + 1)]

    async def play(number: int, *, tie: bool = False) -> dict[str, Any]:
        rng = random.Random(f"{definition.game_id}:{players}:{number}")
        player = pretend["pretend_player"](
            rules=definition.rules, rng=rng, round_number=number, tie=tie
        )
        return await play_round(opened.package_path, names, player, number)

    # Round 0 is the round the report describes. The bar is measured on the rest.
    headline = await play(0)
    rounds = [await play(number) for number in range(1, ROUNDS + 1)]
    winners = dict.fromkeys([*names, "nobody"], 0)
    for played in rounds:
        standings = played["standings"]
        winners["nobody" if tied_for_first(standings) else standings[0][0]] += 1
    longest_waits = {
        name: round(max(played["longest_waits"][seat] for played in rounds) / 1000, 1)
        for seat, name in enumerate(names)
    }
    longest_round = max(played["seconds"] for played in rounds)

    tie_run = None
    if players > 1:
        tied = await play(1, tie=True)
        tie_run = {
            "status": tied["status"],
            "standings": tied["standings"],
            "tie_for_first": tied_for_first(tied["standings"]),
            "simulated_seconds": tied["seconds"],
        }

    return {
        "minigame": definition.game_id,
        "simulated": True,
        "counts_as_playtest": False,
        "status": headline["status"],
        "players": names,
        "standings": headline["standings"],
        "accepted_submissions": headline["accepted"],
        "simulated_seconds": headline["seconds"],
        "bar": {
            "rounds": ROUNDS,
            "total_time": {
                "longest_seconds": longest_round,
                "limit_seconds": M8_LIMIT_SECONDS,
                "over_limit": longest_round > M8_LIMIT_SECONDS,
                "note": pretend.get("TIME_NOTE", ""),
            },
            "idle_players": {
                "limit_seconds": M6_LIMIT_SECONDS,
                "longest_wait_seconds": longest_waits,
                "waited_too_long": [
                    name
                    for name, seconds in longest_waits.items()
                    if seconds > M6_LIMIT_SECONDS
                ],
                "never_acted": [
                    name
                    for seat, name in enumerate(names)
                    if not any(played["moved"][seat] for played in rounds)
                ],
            },
            "winners": winners,
            "tie_run": tie_run,
        },
    }
