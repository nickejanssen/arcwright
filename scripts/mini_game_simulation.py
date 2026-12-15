"""Drive an authored mini-game through the standalone room without a server."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx

from scripts import mini_game_room as room


class InvalidPlayerCount(ValueError):
    """The requested number is outside the package's supported player count."""


def quiz_answer(state: dict[str, Any], character: str, seat: int) -> dict | None:
    stage = state["stage"]
    player = state.get("player", {}).get(character, {})
    if stage["phase"] != "question" or player.get("locked"):
        return None
    index = stage["index"]
    options = [option["id"] for option in stage["options"]]
    if stage["kind"] == "choice":
        available = [
            option for option in options if option not in player.get("disabled", [])
        ]
        return {
            "action": "choice",
            "question_index": index,
            "option_id": available[(seat + index) % len(available)],
        }

    pinned = player.get("pinned")
    if pinned:
        options.remove(pinned["id"])
    offset = (seat + index) % len(options)
    order = options[offset:] + options[:offset]
    if pinned:
        order.insert(pinned["position"], pinned["id"])
    return {"action": "sort", "question_index": index, "order": order}


def checked(response: httpx.Response) -> dict:
    if not response.is_success:
        detail = response.json().get("detail", "the room refused the request")
        raise room.NotPlayable(f"simulation stopped: {detail}")
    return response.json()


async def simulate(package: Path, players: int) -> dict[str, Any]:
    opened = room.load_playable(package, room.default_registry())
    definition = opened.definition
    if definition.mechanic_type != "battle-of-wits":
        raise room.NotPlayable(
            "pretend players currently support Battle of Wits rules."
        )
    if not definition.min_players <= players <= definition.max_players:
        raise InvalidPlayerCount(
            f"this package needs {definition.min_players} to {definition.max_players} players."
        )

    start_time = now = datetime.now(timezone.utc)
    app = room.create_app(package, package=package, clock=lambda: now)
    names = [f"Pretend player {index}" for index in range(1, players + 1)]
    accepted = 0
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
            for step in range(2 * definition.rules["max_questions"] + 2):
                if game.get("resultHold"):
                    return {
                        "minigame": definition.game_id,
                        "simulated": True,
                        "counts_as_playtest": False,
                        "status": game["status"],
                        "players": names,
                        "standings": [
                            [game["playerNames"][character] for character in rank]
                            for rank in game["resultHold"]["standing"]
                        ],
                        "accepted_submissions": accepted,
                        "simulated_seconds": int((now - start_time).total_seconds()),
                    }
                if not game["deadlineAt"] or game.get("stalled"):
                    break
                stage = game["runtimeState"]["stage"]
                if stage["phase"] == "question":
                    # Pretend players wait out the countdown like real ones.
                    now = max(
                        now,
                        datetime.fromisoformat(game["deadlineAt"])
                        - timedelta(seconds=stage["answer_seconds"]),
                    )
                    for index, seat in enumerate(seats):
                        headers = auth(seat)
                        view = checked(await client.get("/api/room", headers=headers))[
                            "game"
                        ]
                        payload = quiz_answer(
                            view["runtimeState"], seat["character_id"], index
                        )
                        if payload is not None:
                            response = checked(
                                await client.post(
                                    "/api/answer",
                                    headers=headers,
                                    json={
                                        "run_id": game["runId"],
                                        "submission_id": f"simulate-{step}-{index}",
                                        "payload": payload,
                                    },
                                )
                            )
                            accepted += int(response["isAccepted"])
                now = datetime.fromisoformat(game["deadlineAt"]) + timedelta(
                    milliseconds=1
                )
                game = checked(await client.get("/api/room", headers=first))["game"]
    raise room.NotPlayable(
        "the pretend round did not finish. Check the package's rules and timing."
    )
