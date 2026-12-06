"""Play one authored mini-game package on phones over the local Wi-Fi network."""

from __future__ import annotations

import asyncio
import os
import shutil
import subprocess
import sys
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timezone
from hmac import compare_digest
from html import escape
from pathlib import Path
from secrets import choice, token_urlsafe
from tempfile import TemporaryDirectory
from typing import Any
from unicodedata import category
from uuid import UUID, uuid4

# Authored packages run without internet access.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

import uvicorn
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from engine.db.orm import Account, Character, MiniGameRun, Session, SessionParticipant
from engine.db.testing import make_sqlite_session_factory
from engine.events.bus import SessionEventBus
from engine.mini_games.audience_view import (
    Audience,
    AudienceRule,
    Viewer,
    build_run_view,
)
from engine.mini_games.loader import (
    LoadedMiniGame,
    MiniGamePackageError,
    load_mini_game_package,
)
from engine.mini_games.models import ContentMode
from engine.mini_games.plugins import default_registry
from engine.mini_games.resolver import (
    ResolvedMiniGameSnapshot,
    RunBinding,
    resolve_loaded_mini_game_snapshot,
)
from engine.mini_games.runtime import (
    MechanicRegistry,
    MiniGameRuntime,
    RunStateError,
    StatefulMechanicPlugin,
    UnknownMechanicTypeError,
)
from scripts.host_net import lan_ip, port_busy

ROOT = Path(__file__).resolve().parents[1]
RENDERER = Path("client/renderer.ts")
MAX_ANSWER_BYTES = 4096
FINAL = {"completed", "timed_out"}


class NotPlayable(ValueError):
    """The room cannot run this package. The message is one plain line."""


class Join(BaseModel):
    name: str = Field(max_length=40)
    code: str = Field(default="", max_length=16)


class Start(BaseModel):
    previous_run: UUID | None = None


class Answer(BaseModel):
    run_id: UUID
    submission_id: str = Field(min_length=1, max_length=100)
    payload: dict[str, Any]


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def reason(error: BaseException) -> str:
    """One line a person can act on."""
    if isinstance(error, ValidationError):
        first = error.errors()[0]
        parts = [str(part) for part in first["loc"]]
        if first["loc"] and isinstance(first["loc"][0], int):
            # Rules check a content list on its own, so name the entry.
            parts[0] = f"entry {first['loc'][0] + 1}"
        message = first["msg"].removeprefix("Value error, ")
        return f"{' '.join(parts)}: {message}" if parts else message
    lines = str(error).splitlines()
    text = lines[0] if lines else type(error).__name__
    if not isinstance(error, (ValueError, RuntimeError, NotImplementedError)):
        return f"{type(error).__name__}: {text}"
    cause = error.__cause__
    if isinstance(cause, ValidationError):
        # The first line ends with a count of errors. Name the first one instead.
        return f"{text.rsplit(': ', 1)[0]}: {reason(cause)}"
    if cause is not None and hasattr(cause, "lineno"):
        text += f" ({cause.msg}, line {cause.lineno})"
    return text


def load_playable(package: Path, registry: MechanicRegistry) -> LoadedMiniGame:
    """Load a package and check the pieces the room needs, in a fixed order."""
    try:
        loaded = load_mini_game_package(package)
    except MiniGamePackageError as exc:
        raise NotPlayable(reason(exc)) from exc
    definition = loaded.definition
    if definition.content_mode is not ContentMode.authored:
        raise NotPlayable(
            f"content_mode is {definition.content_mode.value}, which needs a paid "
            "model call. The room plays authored content only."
        )
    try:
        plugin = registry.get(definition.mechanic_type)
    except UnknownMechanicTypeError as exc:
        raise NotPlayable(
            f"no rules are registered for mechanic_type {definition.mechanic_type!r}."
        ) from exc
    if not isinstance(plugin, StatefulMechanicPlugin) or not isinstance(
        getattr(plugin, "audience_rule", None), AudienceRule
    ):
        raise NotPlayable(
            f"the rules for {definition.mechanic_type!r} are a placeholder with no "
            "timed play or phone view."
        )
    if not (loaded.package_path / RENDERER).is_file():
        raise NotPlayable("the phone screen client/renderer.ts is missing.")
    return loaded


async def _open_room(db: AsyncSession, room_id: UUID) -> None:
    account_id = uuid4()
    db.add(Account(account_id=account_id, firebase_uid=str(account_id)))
    await db.flush()
    db.add(
        Session(
            session_id=room_id,
            arc_id="standalone",
            current_beat_id="standalone",
            status="active",
            host_account_id=account_id,
            quality_tier="low",
            player_count=0,
        )
    )


async def _add_seat(db: AsyncSession, room_id: UUID, name: str) -> dict[str, str]:
    character_id = uuid4()
    participant_id = uuid4()
    token = token_urlsafe(32)
    db.add(Character(character_id=character_id))
    await db.flush()
    db.add(
        SessionParticipant(
            session_id=room_id,
            participant_id=participant_id,
            character_id=character_id,
            join_token=token,
            surface_type="phone",
            is_ai_controlled=False,
            display_name=name,
        )
    )
    return {
        "token": token,
        "character_id": str(character_id),
        "participant_id": str(participant_id),
    }


async def _start_round(
    game: MiniGameRuntime, room_id: UUID, snapshot: ResolvedMiniGameSnapshot
) -> MiniGameRun:
    binding = RunBinding(
        beat_id="standalone",
        binding_id=snapshot.game_id,
        phase_entry=0,
        release_content=False,
    )
    run = await game.create_run(
        room_id, snapshot.model_copy(update={"binding": binding})
    )
    return await game.start_run(run.run_id)


async def check_playable(package: Path) -> LoadedMiniGame:
    """Start one trial round in memory, so bad content is found before phones join."""
    loaded, _ = await _trial_package(package)
    return loaded


async def _trial_package(
    package: Path,
) -> tuple[LoadedMiniGame, ResolvedMiniGameSnapshot]:
    registry = default_registry()
    loaded = load_playable(package, registry)
    engine, factory = await make_sqlite_session_factory()
    try:
        async with factory() as db:
            room_id = uuid4()
            await _open_room(db, room_id)
            for number in range(loaded.definition.min_players):
                await _add_seat(db, room_id, f"Check {number + 1}")
            await db.flush()
            game = MiniGameRuntime(db, SessionEventBus(), registry)
            snapshot = await resolve_loaded_mini_game_snapshot(
                db, session_id=room_id, loaded_game=loaded, quality_tier="low"
            )
            await _start_round(game, room_id, snapshot)
    # Rules code can fail in any way on bad content. The caller needs the reason.
    except Exception as exc:
        raise NotPlayable(f"a trial round did not start. {reason(exc)}") from exc
    finally:
        await engine.dispose()
    return loaded, snapshot


def create_app(
    assets: Path,
    *,
    package: Path,
    clock: Callable[[], datetime] = _utc_now,
    reload: bool = False,
    validated: tuple[LoadedMiniGame, ResolvedMiniGameSnapshot] | None = None,
    host_token: str | None = None,
    join_code: str | None = None,
) -> FastAPI:
    # The standalone lab uses the existing test database adapter. Its rows and
    # mini-game events live only for this process.
    registry = default_registry()
    opened, last_good_snapshot = validated or (load_playable(package, registry), None)
    game_id = opened.definition.game_id
    title = opened.manifest.title
    max_players = opened.definition.max_players
    room_id = uuid4()
    lock = asyncio.Lock()
    active_run: UUID | None = None
    public_definition: dict[str, Any] | None = None
    revision = 0

    def can_start(offered: str | None) -> bool:
        return host_token is None or compare_digest(
            (offered or "").encode(), host_token.encode()
        )

    def runtime(db: AsyncSession) -> MiniGameRuntime:
        return MiniGameRuntime(db, SessionEventBus(), registry, clock=clock)

    async def watch(factory, previous: dict[Path, tuple[int, int]]) -> None:
        nonlocal \
            active_run, \
            last_good_snapshot, \
            max_players, \
            opened, \
            public_definition, \
            revision, \
            title
        while True:
            await asyncio.sleep(0.25)
            current = package_stamp(package)
            if current == previous:
                continue
            previous = current
            try:
                loaded, snapshot = await _trial_package(package)
                if (
                    loaded.definition.game_id != game_id
                    or loaded.definition.mechanic_type
                    != opened.definition.mechanic_type
                ):
                    raise NotPlayable("the package is now a different mini-game.")
                async with lock, factory.begin() as db:
                    if len(await roster(db)) > loaded.definition.max_players:
                        raise NotPlayable(
                            "the new player limit is below the number already seated."
                        )
                    await asyncio.to_thread(rebuild_screens, loaded, assets)
                    if active_run is not None:
                        run = await db.get(MiniGameRun, active_run)
                        if run is not None and run.status == "active":
                            await runtime(db).cancel_run(active_run)
                    active_run = None
                    opened = loaded
                    last_good_snapshot = snapshot
                    public_definition = None
                    max_players = loaded.definition.max_players
                    title = loaded.manifest.title
                    revision += 1
                print(
                    "Mini-game reloaded. Players kept their seats. Press Start for a new round.",
                    flush=True,
                )
            except (NotPlayable, OSError) as exc:
                print(f"Reload skipped: {reason(exc)}", file=sys.stderr, flush=True)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        nonlocal last_good_snapshot, opened
        if reload and last_good_snapshot is None:
            opened, last_good_snapshot = await _trial_package(package)
        engine, factory = await make_sqlite_session_factory()
        app.state.factory = factory
        async with factory.begin() as db:
            await _open_room(db, room_id)

        async def tick() -> None:
            while True:
                await asyncio.sleep(0.25)
                async with lock, factory.begin() as db:
                    await advance(db)

        tasks = [asyncio.create_task(tick())]
        if reload:
            tasks.append(asyncio.create_task(watch(factory, package_stamp(package))))
        try:
            yield
        finally:
            for task in tasks:
                task.cancel()
            try:
                for task in tasks:
                    with suppress(asyncio.CancelledError):
                        await task
            finally:
                await engine.dispose()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def protect_seat_state(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "private, no-store"
        return response

    async def advance(db: AsyncSession) -> MiniGameRun | None:
        if active_run is None:
            return None
        run = await db.get(MiniGameRun, active_run)
        if run is not None and run.status == "active":
            await runtime(db).check_timeout(run.run_id)
        return run

    async def roster(db: AsyncSession) -> list[SessionParticipant]:
        rows = await db.scalars(
            select(SessionParticipant).where(SessionParticipant.session_id == room_id)
        )
        return list(rows)

    async def seat(db: AsyncSession, authorization: str | None) -> SessionParticipant:
        scheme, _, token = (authorization or "").partition(" ")
        if scheme.lower() == "bearer" and token:
            player = await db.scalar(
                select(SessionParticipant).where(
                    SessionParticipant.session_id == room_id,
                    SessionParticipant.join_token == token,
                )
            )
            if player is not None:
                return player
        raise HTTPException(401, "Join this room to play.")

    async def room(
        db: AsyncSession,
        player: SessionParticipant,
        run: MiniGameRun | None,
        definition: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        players = await roster(db)
        names = {
            str(key): p.display_name
            for p in players
            for key in (p.character_id, p.participant_id)
        }
        state: dict[str, Any] | None = None
        if run is not None:
            view = build_run_view(
                registry, run, Viewer(Audience.player, str(player.character_id))
            )
            deadline = (
                run.deadline.replace(tzinfo=timezone.utc) if run.deadline else None
            )
            state = {
                "runId": str(run.run_id),
                "gameId": game_id,
                "definitionVersion": run.definition_version,
                "status": run.status,
                "deadlineAt": deadline.isoformat() if deadline else None,
                "runtimeState": view.runtime_state,
                "playerNames": names,
                "mySubmissions": [],
            }
            if runtime(db).stalled(run):
                state["stalled"] = True
            if run.status in FINAL:
                state["resultHold"] = {
                    "phaseEntry": 0,
                    "standing": (run.outcome or {}).get("standing", []),
                }
        return {
            "players": [p.display_name for p in players],
            "game": state,
            "definition": definition if definition is not None else public_definition,
            "revision": revision,
        }

    @app.get("/")
    async def index() -> HTMLResponse:
        page = (assets / "index.html").read_text(encoding="utf-8")
        safe_title = escape(title)
        return HTMLResponse(
            page.replace(
                "<title>Mini-game room</title>", f"<title>{safe_title}</title>"
            )
            .replace("<h1>Mini-game room</h1>", f"<h1>{safe_title}</h1>")
            .replace("__ROOM_REVISION__", str(revision))
            .replace("__ROOM_ACCESS__", "code" if join_code else "open"),
            headers={"Cache-Control": "no-store"},
        )

    # This directory contains just the standalone build, never the package tree.
    app.mount("/assets", StaticFiles(directory=assets / "assets", check_dir=False))

    @app.post("/api/join", status_code=201)
    async def join(
        request: Join, room_host: str | None = Header(default=None, alias="X-Room-Host")
    ) -> dict[str, str]:
        if join_code is not None and not (
            (host_token is not None and can_start(room_host))
            or compare_digest(request.code.strip().upper().encode(), join_code.encode())
        ):
            raise HTTPException(
                403, "Enter the join code shown in the host's PowerShell."
            )
        if any(category(char) == "Cc" for char in request.name):
            raise HTTPException(422, "Names cannot contain control characters.")
        name = request.name.strip()
        if not name:
            raise HTTPException(422, "Enter a name to join.")
        async with lock, app.state.factory.begin() as db:
            if active_run is not None:
                raise HTTPException(409, "This room has already started.")
            players = await roster(db)
            if len(players) >= max_players:
                raise HTTPException(409, "The room is full.")
            if any(
                (p.display_name or "").casefold() == name.casefold() for p in players
            ):
                raise HTTPException(409, "That name is taken in this room.")
            return await _add_seat(db, room_id, name)

    @app.get("/api/room")
    async def read_room(
        authorization: str | None = Header(default=None),
        room_host: str | None = Header(default=None, alias="X-Room-Host"),
    ) -> dict[str, Any]:
        async with lock, app.state.factory.begin() as db:
            player = await seat(db, authorization)
            return {
                **await room(db, player, await advance(db)),
                "canStart": can_start(room_host),
            }

    def load_failed(error: BaseException) -> HTTPException:
        # The reason can quote package files, so it stays on the PC.
        print(f"Could not start the round: {reason(error)}", file=sys.stderr)
        return HTTPException(
            503,
            f"The server could not load the {title} content. "
            "Check the terminal on the PC.",
        )

    @app.post("/api/start")
    async def start(
        request: Start,
        authorization: str | None = Header(default=None),
        room_host: str | None = Header(default=None, alias="X-Room-Host"),
    ) -> dict[str, Any]:
        nonlocal active_run, public_definition, max_players
        if not can_start(room_host):
            raise HTTPException(
                403, "Only the host can start. Use the host link in PowerShell."
            )
        async with lock:
            async with app.state.factory.begin() as db:
                player = await seat(db, authorization)
                run = await advance(db)
                if run is not None and (
                    (run.status not in FINAL and not runtime(db).stalled(run))
                    or request.previous_run != run.run_id
                ):
                    return await room(db, player, run)
                # Reloaded every round, so an edit plays on "Play again".
                try:
                    loaded = opened if reload else load_playable(package, registry)
                    if loaded.definition.game_id != game_id:
                        raise NotPlayable("the package is now a different game.")
                except NotPlayable as exc:
                    raise load_failed(exc) from None
                definition = loaded.definition
                low, high = definition.min_players, definition.max_players
                if not low <= len(await roster(db)) <= high:
                    raise HTTPException(
                        409, f"This game needs {low} to {high} players."
                    )
                try:
                    snapshot = last_good_snapshot if reload else None
                    if snapshot is None:
                        snapshot = await resolve_loaded_mini_game_snapshot(
                            db,
                            session_id=room_id,
                            loaded_game=loaded,
                            quality_tier="low",
                        )
                    run = await _start_round(runtime(db), room_id, snapshot)
                except Exception as exc:
                    raise load_failed(exc) from None
                safe_definition = definition.model_dump(
                    mode="json", exclude={"authored_content", "generation_constraints"}
                )
                safe_definition.update(
                    authored_content=None, generation_constraints=None
                )
                reply = await room(db, player, run, safe_definition)
            active_run = run.run_id
            public_definition = safe_definition
            max_players = high
            return reply

    @app.post("/api/answer")
    async def answer(
        request: Request, authorization: str | None = Header(default=None)
    ) -> dict[str, Any]:
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > MAX_ANSWER_BYTES:
                raise HTTPException(413, "The answer is too large.")
            body.extend(chunk)
        try:
            submitted = Answer.model_validate_json(body)
        except ValidationError:
            raise HTTPException(422, "Enter a valid answer.") from None
        async with lock, app.state.factory.begin() as db:
            player = await seat(db, authorization)
            if submitted.run_id != active_run:
                raise HTTPException(409, "That round has ended.")
            try:
                response = await runtime(db).submit_action(
                    submitted.run_id,
                    submitted.submission_id,
                    player.character_id,
                    submitted.payload,
                    participant_id=player.participant_id,
                )
            except (RunStateError, ValueError):
                raise HTTPException(409, "This answer is unavailable.") from None
            return {
                "submissionId": response.submission_id,
                "isAccepted": response.is_accepted,
            }

    return app


def build_screens(
    loaded: LoadedMiniGame, out: Path, *, diagnostics_to_stderr: bool = False
) -> None:
    node = shutil.which("node")
    vite = ROOT / "dashboard/node_modules/vite/bin/vite.js"
    if node is None or not vite.is_file():
        raise NotPlayable(
            "Node is not set up. Install Node, then run npm ci --prefix sdk "
            "and npm ci --prefix dashboard."
        )
    command = [
        node,
        str(vite),
        "build",
        "--config",
        "dashboard/standalone/vite.config.ts",
        "--outDir",
        str(out),
        "--emptyOutDir",
    ]
    environment = {**os.environ, "ROOM_RENDERER": str(loaded.package_path / RENDERER)}
    stdout = sys.stderr if diagnostics_to_stderr else None
    if subprocess.run(command, cwd=ROOT, env=environment, stdout=stdout).returncode:
        raise NotPlayable("the phone screen did not build. See the messages above.")


def package_stamp(package: Path) -> dict[Path, tuple[int, int]]:
    stamp = {}
    for path in package.rglob("*"):
        try:
            if not path.is_symlink() and path.is_file():
                stat = path.stat()
                stamp[path] = (stat.st_mtime_ns, stat.st_size)
        except FileNotFoundError:
            continue  # An editor may replace files while the folder is scanned.
    return stamp


def rebuild_screens(loaded: LoadedMiniGame, assets: Path) -> None:
    with TemporaryDirectory(prefix="mini-game-reload-", dir=assets.parent) as staged:
        target = Path(staged)
        build_screens(loaded, target)
        shutil.copytree(target / "assets", assets / "assets", dirs_exist_ok=True)
        (target / "index.html").replace(assets / "index.html")


def select_room_port(port: int | None, *, diagnostics_to_stderr: bool = False) -> int:
    if port is not None:
        if not 1 <= port <= 65535:
            raise NotPlayable("choose a port from 1 to 65535.")
        if port_busy(port):
            raise NotPlayable(f"port {port} is busy. Choose a different --port.")
        return port

    default = 8765
    for candidate in range(default, default + 10):
        if not port_busy(candidate):
            if candidate != default:
                print(
                    f"Port {default} is in use. Using port {candidate}.",
                    file=sys.stderr if diagnostics_to_stderr else None,
                    flush=True,
                )
            return candidate
    raise NotPlayable("ports 8765 to 8774 are all busy. Choose a free --port.")


def serve(
    package: Path,
    port: int | None,
    *,
    reload: bool = False,
    require_code: bool = False,
    local: bool = False,
) -> None:
    """Check the package, build its screen and run the room until Ctrl+C."""
    from scripts.toolkit_readiness import remember_use

    validated = asyncio.run(_trial_package(package))
    loaded, _ = validated
    port = select_room_port(port)
    host_token = token_urlsafe(32)
    code = (
        "".join(choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(7))
        if require_code
        else None
    )
    with TemporaryDirectory(prefix="mini-game-room-") as build:
        build_screens(loaded, Path(build))
        app = create_app(
            Path(build),
            package=loaded.package_path,
            reload=reload,
            validated=validated,
            host_token=host_token,
            join_code=code,
        )
        try:
            remember_use(loaded.package_path)
        except (ValueError, OSError) as exc:
            raise NotPlayable(str(exc)) from exc
        print(f"{loaded.manifest.title} is ready.", flush=True)
        print(
            f"Host only, open on this PC: http://127.0.0.1:{port}/#host={host_token}",
            flush=True,
        )
        if local:
            print("This room is available on this PC only.", flush=True)
        else:
            print(
                f"Players, open on the same trusted Wi-Fi: http://{lan_ip()}:{port}",
                flush=True,
            )
            if code:
                print(f"Join code for players: {code}", flush=True)
            else:
                print(
                    "Anyone on this Wi-Fi with the player address can join.", flush=True
                )
        print(
            "Keep this PowerShell window open while you play. To stop, press Ctrl+C here.",
            flush=True,
        )
        if reload:
            print(
                "Watching this mini-game for saves. Players keep their seats.",
                flush=True,
            )
        try:
            uvicorn.run(
                app,
                host="127.0.0.1" if local else "0.0.0.0",
                port=port,
                log_level="warning",
            )
        except KeyboardInterrupt:
            pass  # Uvicorn may replay Ctrl+C after shutting down the room.
