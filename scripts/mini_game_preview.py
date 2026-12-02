"""Serve a local, read-only preview of a mini-game's phone and TV screens."""

from __future__ import annotations

import asyncio
import sys
from datetime import timedelta, timezone
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from uuid import uuid4

import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from scripts import mini_game_room as room


async def collect_states(package: Path) -> tuple[room.LoadedMiniGame, dict[str, Any]]:
    registry = room.default_registry()
    loaded = room.load_playable(package, registry)
    definition = loaded.definition
    count = max(definition.min_players, min(2, definition.max_players))
    names = [f"Pretend player {index}" for index in range(1, count + 1)]
    now = room._utc_now()
    database, factory = await room.make_sqlite_session_factory()
    frames = []
    try:
        async with factory.begin() as db:
            room_id = uuid4()
            await room._open_room(db, room_id)
            seats = [await room._add_seat(db, room_id, name) for name in names]
            await db.flush()
            snapshot = await room.resolve_loaded_mini_game_snapshot(
                db, session_id=room_id, loaded_game=loaded, quality_tier="low"
            )
            runtime = room.MiniGameRuntime(
                db, room.SessionEventBus(), registry, clock=lambda: now
            )
            run = await room._start_round(runtime, room_id, snapshot)
            first = seats[0]
            player_names = {
                seat[key]: name
                for seat, name in zip(seats, names, strict=True)
                for key in ("character_id", "participant_id")
            }
            viewers = {
                "phone": room.Viewer(room.Audience.player, first["character_id"]),
                "shared_display": room.Viewer(room.Audience.shared_display),
            }
            for label in ("Opening", "After the opening timer"):
                deadline = (
                    run.deadline.replace(tzinfo=timezone.utc) if run.deadline else None
                )
                remaining = (
                    int((deadline - now).total_seconds() * 1000) if deadline else None
                )
                common = {
                    "runId": str(run.run_id),
                    "gameId": definition.game_id,
                    "definitionVersion": run.definition_version,
                    "status": run.status,
                    "playerNames": player_names,
                    "mySubmissions": [],
                }
                frames.append(
                    {
                        "label": label,
                        "remainingMs": remaining,
                        "surfaces": {
                            surface: {
                                **common,
                                "runtimeState": room.build_run_view(
                                    registry, run, viewer
                                ).runtime_state,
                            }
                            for surface, viewer in viewers.items()
                        },
                    }
                )
                if label != "Opening" or deadline is None or run.status != "active":
                    break
                now = deadline + timedelta(milliseconds=1)
                await runtime.check_timeout(run.run_id)
    except Exception as exc:
        raise room.NotPlayable(
            f"Could not build pretend state. {room.reason(exc)}"
        ) from exc
    finally:
        await database.dispose()
    safe_definition = definition.model_dump(
        mode="json", exclude={"authored_content", "generation_constraints"}
    )
    return loaded, {
        "definition": {
            **safe_definition,
            "authored_content": None,
            "generation_constraints": None,
        },
        "participantId": first["participant_id"],
        "characterId": first["character_id"],
        "frames": frames,
    }


def create_app(assets: Path, title: str, state: dict[str, Any]) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.mount("/assets", StaticFiles(directory=assets / "assets"))

    @app.get("/")
    def index() -> HTMLResponse:
        page = (assets / "index.html").read_text(encoding="utf-8")
        heading = f"{escape(title)} preview"
        return HTMLResponse(
            page.replace("<title>Mini-game room</title>", f"<title>{heading}</title>")
            .replace("<h1>Mini-game room</h1>", f"<h1>{heading}</h1>")
            .replace('content="__ROOM_MODE__"', 'content="preview"'),
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/api/preview")
    def get_state() -> JSONResponse:
        return JSONResponse(state, headers={"Cache-Control": "no-store"})

    return app


def preview(package: Path, port: int | None, *, check: bool) -> dict[str, Any]:
    loaded, state = asyncio.run(collect_states(package))
    with TemporaryDirectory(prefix="mini-game-preview-") as directory:
        assets = Path(directory)
        room.build_screens(loaded, assets, diagnostics_to_stderr=True)
        app = create_app(assets, loaded.manifest.title, state)
        if not check:
            port = room.select_room_port(port, diagnostics_to_stderr=True)
            print(
                f"Open preview on this PC: http://127.0.0.1:{port}",
                file=sys.stderr,
                flush=True,
            )
            print(
                "Keep PowerShell open. Press Ctrl+C to stop.",
                file=sys.stderr,
                flush=True,
            )
            try:
                uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
            except KeyboardInterrupt:
                pass
    return {
        "preview_checked": check,
        "version": loaded.definition.version,
        "surfaces": ["phone", "shared_display"],
        "states": [frame["label"] for frame in state["frames"]],
        "counts_as_playtest": False,
    }
