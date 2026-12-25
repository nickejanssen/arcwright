"""Load check for Lock Race taps (AW-457): where one tap spends its time.

One engine process (uvicorn, real HTTP, Postgres), one TV and four phones, and
four racers tapping once a second. Each screen holds the two event streams the
dashboard holds. The TV reads the run after taps, one read at a time, as
``dashboard/src/mini-games/client.ts`` does, and every screen's shell reads the
lobby and the room when its stream speaks, as ``dashboard/src/shell/feed.ts``
does.
Sign-in is a locally signed token checked with real RSA, so no Firebase is used.

It makes its own database on the server in ``DATABASE_URL`` and drops it after:

    DATABASE_URL=postgresql+asyncpg://... python scripts/lock_race_load_check.py

It exits 1 when fewer than 95 in 100 taps arrive within 600 ms.
"""

from __future__ import annotations

import argparse
import asyncio
import contextvars
import json
import os
import re
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PARTS = ("server", "sign_in", "pool", "row_lock", "queries", "publish", "commit")
BUDGET_MS = 600

_spent: contextvars.ContextVar[dict[str, float] | None] = contextvars.ContextVar(
    "spent", default=None
)


def _add(part: str, seconds: float) -> None:
    spent = _spent.get()
    if spent is not None:
        spent[part] = spent.get(part, 0.0) + seconds * 1000


def _timed(owner, name: str, part):
    """Time an async method into ``part`` (a name, or a function of its args),
    leaving out the time already counted as waiting for a connection."""
    original = getattr(owner, name)

    async def wrapper(*args, **kwargs):
        spent = _spent.get()
        pool_before = (spent or {}).get("pool", 0.0)
        start = time.perf_counter()
        try:
            return await original(*args, **kwargs)
        finally:
            pool = ((spent or {}).get("pool", 0.0) - pool_before) / 1000
            label = part(*args) if callable(part) else part
            _add(label, time.perf_counter() - start - pool)

    setattr(owner, name, wrapper)


def serve(port: int, public_key: str, log: Path) -> None:
    """The real app, with timers around each part of a request."""
    import uvicorn
    from google.auth import jwt
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.pool import AsyncAdaptedQueuePool

    import api.auth as auth
    from api.main import app
    from engine.events.bus import SessionEventBus

    key = Path(public_key).read_text()

    def decode(token: str):
        start = time.perf_counter()
        try:
            return jwt.decode(token, certs=key, audience="load-check")
        finally:
            _add("sign_in", time.perf_counter() - start)

    auth._decode_bearer = decode

    checkout = AsyncAdaptedQueuePool._do_get

    def timed_checkout(pool):
        start = time.perf_counter()
        try:
            return checkout(pool)
        finally:
            _add("pool", time.perf_counter() - start)

    AsyncAdaptedQueuePool._do_get = timed_checkout

    def kind(_session, statement, *_):
        if getattr(statement, "_for_update_arg", None) is not None:
            return "row_lock"
        if "session_participants.character_id \n" in str(statement):
            return "sign_in"
        return "queries"

    _timed(AsyncSession, "execute", kind)
    _timed(AsyncSession, "flush", "queries")
    _timed(AsyncSession, "commit", "commit")
    _timed(SessionEventBus, "publish", "publish")

    out = log.open("w", encoding="utf-8")

    async def timing(scope, receive, send):
        headers = dict(scope.get("headers") or [])
        sent = headers.get(b"x-sent-at")
        if scope["type"] != "http" or sent is None:
            return await app(scope, receive, send)
        spent = {"server": max(0.0, time.time() - float(sent)) * 1000}
        token = _spent.set(spent)
        start = time.perf_counter()
        status = 0

        async def reply(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        try:
            await app(scope, receive, reply)
        finally:
            _spent.reset(token)
            spent["total"] = spent["server"] + (time.perf_counter() - start) * 1000
            row = {"id": headers[b"x-tap-id"].decode(), "status": status, **spent}
            out.write(json.dumps(row) + "\n")
            out.flush()

    uvicorn.run(timing, port=port, log_level="warning")


async def seed(database_url: str) -> dict:
    """A session with four seats and a Lock Race that has just started."""
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

    from engine.db.orm import Account, Character, Session, SessionParticipant
    from engine.events.bus import SessionEventBus
    from engine.mini_games.loader import load_mini_game_package
    from engine.mini_games.plugins import default_registry
    from engine.mini_games.resolver import ResolvedMiniGameSnapshot
    from engine.mini_games.runtime import MiniGameRuntime

    package = ROOT / "nightcap" / "mini_games" / "lock-race"
    definition = load_mini_game_package(package).definition
    snapshot = ResolvedMiniGameSnapshot(
        game_id=definition.game_id,
        definition_version=definition.version,
        source_content_mode=definition.content_mode,
        mechanic_type=definition.mechanic_type,
        participation_mode=definition.participation_mode.value,
        min_players=definition.min_players,
        max_players=definition.max_players,
        duration_seconds=definition.duration_seconds,
        rules=definition.rules,
        behavioral_outputs=tuple(definition.behavioral_outputs),
        clue_fallback=definition.clue_fallback,
        resolved_content=dict(definition.authored_content or {}),
    )
    engine = create_async_engine(database_url)
    session_id, account_id = uuid4(), uuid4()
    seats = [(uuid4(), uuid4()) for _ in range(4)]
    async with AsyncSession(engine, expire_on_commit=False) as db:
        db.add(Account(account_id=account_id, firebase_uid=f"load-{account_id}"))
        await db.flush()
        db.add(
            Session(
                session_id=session_id,
                arc_id="arc-1",
                status="active",
                host_account_id=account_id,
                current_beat_id="beat-1",
                quality_tier="standard",
                player_count=len(seats),
            )
        )
        for participant_id, character_id in seats:
            db.add(Character(character_id=character_id, behavior_profile={}))
        await db.flush()
        for participant_id, character_id in seats:
            db.add(
                SessionParticipant(
                    participant_id=participant_id,
                    session_id=session_id,
                    character_id=character_id,
                    join_token=f"load-{participant_id}",
                    surface_type="phone",
                    is_ai_controlled=False,
                )
            )
        await db.flush()
        runtime = MiniGameRuntime(db, SessionEventBus(), default_registry())
        run = await runtime.create_run(session_id, snapshot)
        run = await runtime.start_run(run.run_id)
        state = run.clue_unlock_record["runtime_state"]
        await db.commit()
    await engine.dispose()
    return {
        "session_id": str(session_id),
        "run_id": str(run.run_id),
        "seats": [str(participant_id) for participant_id, _ in seats],
        "started_at": state["started_at"],
        "lead_ms": definition.rules["lead_ms"],
    }


def shell_skips() -> set[str]:
    """The events ``dashboard/src/api/events.ts`` does not read again for."""
    source = (ROOT / "dashboard" / "src" / "api" / "events.ts").read_text("utf-8")
    block = re.search(r"const NOTHING_TO_READ = new Set\(\[(.*?)\]\)", source, re.S)
    return set(re.findall(r'"(\w+)"', block.group(1))) if block else set()


async def drive(base: str, game: dict, tokens: list[str], seconds: int) -> list[dict]:
    import httpx

    session = f"{base}/v1/sessions/{game['session_id']}"
    started = datetime.fromisoformat(game["started_at"]).astimezone(timezone.utc)
    taps: list[dict] = []
    read_wanted = asyncio.Event()

    def auth(token: str | None) -> dict:
        return {"Authorization": f"Bearer {token}"} if token else {}

    async def stream(client, token: str | None, ready: asyncio.Event) -> None:
        async with client.stream(
            "GET", f"{session}/events", headers=auth(token), timeout=None
        ) as response:
            response.raise_for_status()
            ready.set()
            async for line in response.aiter_lines():
                if token is None and '"mini_game_lock_tap"' in line:
                    read_wanted.set()

    async def tv_reads(client) -> None:
        while True:
            await read_wanted.wait()
            read_wanted.clear()
            await client.get(f"{session}/mini-games/active/display")

    reads: list[int] = []
    skips = shell_skips()

    async def feed(client, ready: asyncio.Event) -> None:
        """The screen's own shell (``shell/feed.ts``): it reads the lobby and the
        room on every event and every two seconds, one read at a time."""
        wanted = asyncio.Event()

        async def listen() -> None:
            async with client.stream("GET", f"{session}/events", timeout=None) as res:
                res.raise_for_status()
                ready.set()
                async for line in res.aiter_lines():
                    if line.startswith("data:"):
                        if json.loads(line[5:])["event_type"] not in skips:
                            wanted.set()

        listening = asyncio.create_task(listen())
        try:
            while True:
                try:
                    await asyncio.wait_for(wanted.wait(), 2)
                except TimeoutError:
                    pass
                wanted.clear()
                for route in ("lobby", "room"):
                    response = await client.get(f"{session}/{route}")
                    reads.append(response.status_code)
        finally:
            if listening.done():
                print("a shell stream stopped:", repr(listening.exception()))
            listening.cancel()

    async def tap(client, token: str, tap_id: str) -> None:
        now = datetime.now(timezone.utc)
        at_ms = int((now - started).total_seconds() * 1000)
        headers = {**auth(token), "X-Sent-At": str(time.time()), "X-Tap-Id": tap_id}
        response = await client.post(
            f"{session}/mini-games/{game['run_id']}/submissions",
            headers=headers,
            json={"submission_id": tap_id, "payload": {"tap": True, "at_ms": at_ms}},
        )
        taps.append({"id": tap_id, "status": response.status_code})

    async def racer(client, index: int) -> None:
        sent = []
        for number in range(seconds):
            due = started.timestamp() + game["lead_ms"] / 1000 + number + index / 4
            await asyncio.sleep(max(0.0, due - time.time()))
            sent.append(
                asyncio.create_task(tap(client, tokens[index], f"{index}-{number}"))
            )
        await asyncio.gather(*sent)

    # One client per screen, so no screen waits behind another's connections.
    clients = [httpx.AsyncClient(timeout=60) for _ in range(5)]
    ready = [asyncio.Event() for _ in range(10)]
    background = [
        asyncio.create_task(stream(client, token, event))
        for client, token, event in zip(clients, [None, *tokens], ready)
    ]
    background += [
        asyncio.create_task(feed(client, event))
        for client, event in zip(clients, ready[5:])
    ]
    try:
        await asyncio.wait_for(asyncio.gather(*(e.wait() for e in ready)), 10)
        background.append(asyncio.create_task(tv_reads(clients[0])))
        await asyncio.gather(*(racer(clients[i + 1], i) for i in range(4)))
    finally:
        for task in background:
            task.cancel()
        await asyncio.gather(*background, return_exceptions=True)
        for client in clients:
            await client.aclose()
    statuses = {code: reads.count(code) for code in set(reads)}
    print(f"\nshell reads answered: {len(reads)} {statuses}")
    return taps


def percentile(values: list[float], share: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(share * len(ordered)))] if ordered else 0.0


def report(rows: list[dict], sent: int) -> bool:
    # A tap is judged by when it arrives: the wait for the server, sign-in and
    # any wait for a connection come before the engine's arrival stamp.
    arrival = [
        row["server"] + row.get("sign_in", 0) + row.get("pool", 0) for row in rows
    ]
    within = sum(a <= BUDGET_MS for a in arrival)
    statuses: dict[int, int] = defaultdict(int)
    for row in rows:
        statuses[row["status"]] += 1
    print(f"\ntaps sent {sent}, logged {len(rows)}, statuses {dict(statuses)}")
    print(f"{'part (ms)':<12}{'middle':>9}{'95th':>9}{'worst':>9}")
    for part in (*PARTS, "total"):
        values = [row.get(part, 0.0) for row in rows]
        print(
            f"{part:<12}{percentile(values, 0.5):>9.1f}"
            f"{percentile(values, 0.95):>9.1f}{max(values):>9.1f}"
        )
    print(
        f"{'arrival':<12}{percentile(arrival, 0.5):>9.1f}"
        f"{percentile(arrival, 0.95):>9.1f}{max(arrival):>9.1f}"
    )
    share = 100 * within / max(1, sent)
    print(f"arrived within {BUDGET_MS} ms: {within}/{sent} ({share:.1f}%)")
    return share >= 95


async def admin(url: str, statement: str) -> None:
    import asyncpg

    connection = await asyncpg.connect(url.replace("+asyncpg", ""))
    try:
        await connection.execute(statement)
    finally:
        await connection.close()


def check(port: int, seconds: int) -> int:
    import tempfile

    import httpx
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from google.auth import crypt, jwt

    server_url = os.environ["DATABASE_URL"]
    name = f"lock_race_load_{os.getpid()}"
    database_url = f"{server_url.rsplit('/', 1)[0]}/{name}"
    asyncio.run(admin(server_url, f'CREATE DATABASE "{name}"'))
    process = None
    try:
        env = {**os.environ, "DATABASE_URL": database_url}
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=ROOT,
            env=env,
            check=True,
            capture_output=True,
        )
        with tempfile.TemporaryDirectory() as folder:
            key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            public = Path(folder) / "public.pem"
            public.write_bytes(
                key.public_key().public_bytes(
                    serialization.Encoding.PEM,
                    serialization.PublicFormat.SubjectPublicKeyInfo,
                )
            )
            signer = crypt.RSASigner.from_string(
                key.private_bytes(
                    serialization.Encoding.PEM,
                    serialization.PrivateFormat.PKCS8,
                    serialization.NoEncryption(),
                )
            )
            log = Path(folder) / "taps.jsonl"
            process = subprocess.Popen(
                [sys.executable, __file__, "--serve", str(public), str(log)]
                + ["--port", str(port)],
                cwd=ROOT,
                env=env,
            )
            base = f"http://127.0.0.1:{port}"
            for _ in range(100):
                try:
                    httpx.get(f"{base}/health").raise_for_status()
                    break
                except httpx.HTTPError:
                    time.sleep(0.2)
            game = asyncio.run(seed(database_url))
            now = int(time.time())
            tokens = [
                jwt.encode(
                    signer,
                    {
                        "aud": "load-check",
                        "iat": now,
                        "exp": now + 3000,
                        "uid": seat,
                        "arcwright_role": "player",
                        "arcwright_player_id": seat,
                        "arcwright_session_id": game["session_id"],
                    },
                ).decode()
                for seat in game["seats"]
            ]
            taps = asyncio.run(drive(base, game, tokens, seconds))
            process.terminate()
            process.wait(10)
            rows = [json.loads(line) for line in log.read_text().splitlines()]
            return 0 if report(rows, len(taps)) else 1
    finally:
        if process and process.poll() is None:
            process.terminate()
            process.wait(10)
        asyncio.run(admin(server_url, f'DROP DATABASE "{name}" WITH (FORCE)'))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=8457)
    parser.add_argument("--seconds", type=int, default=30)
    parser.add_argument("--serve", nargs=2, metavar=("PUBLIC_KEY", "LOG"))
    args = parser.parse_args()
    if args.serve:
        serve(args.port, args.serve[0], Path(args.serve[1]))
    else:
        sys.exit(check(args.port, args.seconds))
