---
id: engineeringpractice.plans.toolkit-slice-1-2026-11-28
namespace: engineering-practice
title: Toolkit Slice 1 Implementation Plan
owner: Nico Janssen
status: active
review_by: "2027-02-28"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

# Toolkit Slice 1 Implementation Plan

> **Status: built.** Approved by the founder on 28 November 2026: "Approved" (D-161), with an early start for Tasks 2 to 5 ("Yes", [recorded on #527](https://github.com/nickejanssen/arcwright/issues/527#issuecomment-7247310803)). Merged: Task 1 in [#529](https://github.com/nickejanssen/arcwright/pull/529) and [#534](https://github.com/nickejanssen/arcwright/pull/534), Tasks 2 and 3 in [#539](https://github.com/nickejanssen/arcwright/pull/539), Tasks 4 and 5 in [#542](https://github.com/nickejanssen/arcwright/pull/542). Do not build it again.
>
> **This page is the plan as written.** The merged code differs in places (see those pull requests). The checks with a new reader and with both AIs have not been run; [spec 0096](../../specs/0096-toolkit-slice-1.md) lists what is open.
>
> **Timing changed after approval.** D-163 and [ADR 0027](../../decisions/0027-timed-mini-games-end-by-their-own-rules-and-a-stall-backstop.md) replace any timing limit written in this plan, including its test code and the guide text in Task 5. Check them before copying either.
>
> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers-extended-cc:subagent-driven-development (recommended) or superpowers-extended-cc:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One sentence to an AI ends with two phones playing a changed Battle of Wits within 5 minutes.

**Architecture:** Move the Battle of Wits Wi-Fi room into a package-agnostic module that reads everything from the package, and call it from the mini-game tool. Give rules tests their own copy of the package so live edits do not break them. Add one pointer, one guide and the tests that keep both honest.

**Tech Stack:** Python 3.11+, FastAPI, uvicorn, pytest; TypeScript, Vite, happy-dom, Node's test runner. No new dependency.

**User decisions (already made):**
- "Approve slice 1" (28 November, D-160).
- "The freeze can be ignored as I am asking for this because it is making play testing and iterating more difficult" (D-159).
- "Mini-games first" (AW-373, question 1).
- One command set for all mini-game work, tied to the mini-game skill (AW-372).

**Spec:** [0096](../../specs/0096-toolkit-slice-1.md). **Tasks:** AW-372 (#520), AW-374 (#527).

---

## Rules for the build session

- Read `AGENTS.md`, spec 0096 and both task records first. Run `git fetch origin` and check open pull requests.
- Never open or quote anything in `nightcap/cases/`.
- No change under `engine/` except `engine/tests/`. No dependency, schema, migration, prompt or deploy.
- One pull request per task, or one for all four if the founder prefers. Independent review before merge.
- Approved timing (D-161): Task 1 now, so question edits for AW-355 do not break tests; Tasks 2 to 5 after the 1 December test. Changed the same day (see the status note).
- Build order: Task 1 (N4), Tasks 2 and 3 (N1), Task 4 (N3), Task 5 (N2). If a 1 or 5 December target slips, drop Task 4, then Task 5.
- Every commit message ends with the attribution lines the session is given.

## File map

| File | Task | Responsibility |
|---|---|---|
| `engine/tests/fixtures/mini_games/battle-of-wits/` | 1 | Fixed copy of the package for rules and room tests |
| `engine/tests/test_battle_of_wits_live_package.py` | 1 | What must stay true of the live package |
| `scripts/mini_game_room.py` | 2 | The room for any package, and the playability check |
| `scripts/play_battle_of_wits.py` | 2 | Short alias |
| `dashboard/standalone/vite.config.ts`, `index.html` | 2 | Build one package's screen; keep private files out |
| `dashboard/src/standalone-room.ts` | 2 | Browser room for any screen (renamed) |
| `docs/skills/arcwright-minigame/scripts/minigame_tool.py` | 3 | `play`, and `validate` suggests it |
| `docs/skills/arcwright-minigame/SKILL.md` | 3 | Commands section and playtest step |
| `.claude/commands/arcwright-minigame.md`, `.agents/skills/arcwright-minigame/SKILL.md`, `docs/skills/arcwright-minigame/agents/openai.yaml` | 4 | Pointers |
| `docs/toolkit/play-a-mini-game.md` | 5 | The guide |

---

### Task 1: Tests use their own copy of the package (N4)

**Goal:** Editing a question or time in the live package leaves the tests passing.

**Files:**
- Create: `engine/tests/fixtures/mini_games/battle-of-wits/manifest.json`
- Create: `engine/tests/fixtures/mini_games/battle-of-wits/definitions/0.1.0.json`
- Create: `engine/tests/fixtures/mini_games/battle-of-wits/server/questions-0.1.0.json`
- Create: `engine/tests/fixtures/mini_games/battle-of-wits/client/renderer.ts`
- Create: `engine/tests/test_battle_of_wits_live_package.py`
- Modify: `engine/tests/test_battle_of_wits.py:35-37`
- Modify: `tests/test_play_battle_of_wits.py:12`
- Modify: `engine/tests/test_agency_race_1a.py:98`

**Acceptance Criteria:**
- [ ] The number of tests in `engine/tests/test_battle_of_wits.py` and `tests/test_play_battle_of_wits.py` is unchanged and all pass.
- [ ] With `choice_seconds` set to 15 in the live package, `python -m pytest -q` and `npm test --prefix dashboard` pass.
- [ ] With every live question replaced (new prompts and option IDs), both commands pass.
- [ ] A live package whose time limit is too small for its questions fails a live-package test. Story limits follow D-163 and ADR 0027.

**Verify:** `python -m pytest engine/tests/test_battle_of_wits.py engine/tests/test_battle_of_wits_live_package.py engine/tests/test_agency_race_1a.py tests/test_play_battle_of_wits.py -q` → all pass

**Trial on 28 November** (live files edited, whole suite run, files restored): changing `choice_seconds` to 15 failed 10 of 1,749 tests; replacing every question failed 15. The failures were in `test_battle_of_wits.py`, `test_play_battle_of_wits.py` and `test_agency_race_1a.py`. Dashboard tests passed both times.

**Steps:**

- [ ] **Step 1: Create the fixed copy** from the committed files.

```bash
FIXTURE=engine/tests/fixtures/mini_games/battle-of-wits
mkdir -p $FIXTURE/definitions $FIXTURE/server $FIXTURE/client
cp nightcap/mini_games/battle-of-wits/manifest.json $FIXTURE/
cp nightcap/mini_games/battle-of-wits/definitions/0.1.0.json $FIXTURE/definitions/
cp nightcap/mini_games/battle-of-wits/server/questions-0.1.0.json $FIXTURE/server/
```

`engine/tests/fixtures/mini_games/battle-of-wits/client/renderer.ts` (the room only checks that a screen exists):

```ts
export default { gameId: "battle-of-wits", mount: () => ({}) };
```

- [ ] **Step 2: Point the rules tests at the copy.** In `engine/tests/test_battle_of_wits.py` replace the three constants:

```python
GAME_ID = "battle-of-wits"
# A fixed copy: editing the live package must not change what these tests expect.
ROOT = "engine/tests/fixtures/mini_games"
PACKAGE = Path(__file__).resolve().parents[2] / ROOT / GAME_ID
```

- [ ] **Step 3: Point the room tests at the copy.** In `tests/test_play_battle_of_wits.py` replace the import and pass the copy everywhere `create_app` is called:

```python
from pathlib import Path

from scripts.play_battle_of_wits import create_app as live_app

PACKAGE = (
    Path(__file__).resolve().parents[1]
    / "engine/tests/fixtures/mini_games/battle-of-wits"
)


def create_app(assets, *, package=PACKAGE, **kwargs):
    return live_app(assets, package=package, **kwargs)
```

- [ ] **Step 4: Write the live-package tests** in `engine/tests/test_battle_of_wits_live_package.py`:

```python
"""What must stay true of the live package, whatever its questions and times are."""

import json
from datetime import timedelta
from pathlib import Path

import pytest

from engine.arc.registry import load_arc_definition
from engine.mini_games.loader import load_mini_game_package
from engine.mini_games.resolver import resolve_mini_game_package_snapshot
from engine.tests.rounds_support import phased_arc, seat_session
from engine.tests.test_battle_of_wits import START, aware, db, runtime

LIVE = Path(__file__).resolve().parents[2] / "nightcap/mini_games/battle-of-wits"
__all__ = ["db"]


def questions() -> list[dict]:
    definition = load_mini_game_package(LIVE).definition
    path = LIVE / definition.authored_content["server_content_path"]
    return json.loads(path.read_text(encoding="utf-8"))["questions"]


@pytest.mark.asyncio
@pytest.mark.parametrize("players", [1, 2, 4, 8])
async def test_live_package_runs_to_the_end(db, registered, players, no_model_calls):
    arc = phased_arc()
    registered(arc)
    seated = await seat_session(db, arc, players=players, start=False)
    snapshot = await resolve_mini_game_package_snapshot(
        db, session_id=seated.session_id, package_path=LIVE, quality_tier="low"
    )
    game = runtime(db, START)
    run = await game.create_run(seated.session_id, snapshot)
    await game.start_run(run.run_id)
    for _ in range(len(questions()) * 2):
        now = aware(run.deadline) + timedelta(milliseconds=1)
        await runtime(db, now).check_timeout(run.run_id)
    assert run.status == "timed_out"


def test_live_time_limit_covers_every_question():
    definition = load_mini_game_package(LIVE).definition
    needed = sum(
        definition.rules[f"{question['kind']}_seconds"]
        + definition.rules["reveal_seconds"]
        for question in questions()
    )
    assert needed <= definition.duration_seconds


def test_story_phases_are_longer_than_the_live_game():
    definition = load_mini_game_package(LIVE).definition
    arc = load_arc_definition("nightcap-agency-race-1a")
    assert arc is not None
    limits = [
        phase.seconds
        for beat in arc.beats
        if any(b.game_id == definition.game_id for b in beat.mini_games or [])
        for phase in beat.phases or []
        if phase.kind.value == "mini_game"
    ]
    assert limits and min(limits) > definition.duration_seconds
```

- [ ] **Step 5: Point the 1a story test at the copy.** It answers the final race with an option ID from the question bank. In `engine/tests/test_agency_race_1a.py` replace

```python
    arc = agency_arc().model_copy(update={"case_file": str(synthetic_case(tmp_path))})
```

with

```python
    arc = agency_arc().model_copy(
        update={
            "case_file": str(synthetic_case(tmp_path)),
            # The fixed copy: this test submits one of its option IDs.
            "mini_game_root": "engine/tests/fixtures/mini_games",
        }
    )
```

- [ ] **Step 6: Prove it.** Run both trials, restoring after each: set `choice_seconds` to 15; then replace every question's prompt and option IDs. After each run `python -m pytest -q` and `npm test --prefix dashboard`. Expect all pass. Then `git status --short -- nightcap` → no output.

- [ ] **Step 7: Commit**

```bash
git add engine/tests tests/test_play_battle_of_wits.py
git commit -m "test: keep Battle of Wits tests independent of live settings (AW-374)"
```

---

### Task 2: One room for any package (N1, room)

**Goal:** The Wi-Fi room reads everything from the package, and says in one line why a package cannot be played.

**Files:**
- Create: `scripts/mini_game_room.py`
- Rewrite: `scripts/play_battle_of_wits.py`
- Rename and modify: `dashboard/src/standalone-battle-of-wits.ts` to `dashboard/src/standalone-room.ts`
- Rename and modify: `dashboard/tests/standalone-battle-of-wits.test.ts` to `dashboard/tests/standalone-room.test.ts`
- Modify: `dashboard/standalone/index.html`, `dashboard/standalone/vite.config.ts`
- Create: `dashboard/tests/standalone-build.test.ts`
- Create: `tests/test_mini_game_room.py`

**Acceptance Criteria:**
- [ ] The existing room tests pass with only the import changes from Task 1.
- [ ] The room takes title, game ID, player limits and screen from the package.
- [ ] Phones never receive private file content; a broken edit shows a plain message on phones and the reason in the PC terminal.
- [ ] The screen build fails when a screen imports or links a `server/` or `definitions/` file.

**Verify:** `python -m pytest tests -q && npm test --prefix dashboard` → all pass

**Steps:**

- [ ] **Step 1: Write the failing tests** in `tests/test_mini_game_room.py`:

```python
"""The room for any authored package: what it reads and what it refuses."""

import asyncio
import json
from pathlib import Path
from shutil import copytree

import httpx
import pytest

from scripts import mini_game_room as room

FIXTURE = (
    Path(__file__).resolve().parents[1]
    / "engine/tests/fixtures/mini_games/battle-of-wits"
)


def package(tmp_path: Path, name: str = "package") -> Path:
    target = tmp_path / name
    copytree(FIXTURE, target)
    return target


def edit(path: Path, change) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data), encoding="utf-8")


DEFINITION = "definitions/0.1.0.json"
BANK = "server/questions-0.1.0.json"


def hybrid(path):
    edit(path / DEFINITION, lambda d: d.update(content_mode="hybrid", generation_constraints={}))


def unknown_rules(path):
    edit(path / DEFINITION, lambda d: d.update(mechanic_type="replace-me"))


def placeholder_rules(path):
    edit(path / DEFINITION, lambda d: d.update(mechanic_type="evidence-locker-breach"))


def no_screen(path):
    (path / "client/renderer.ts").unlink()


def short_limit(path):
    edit(path / DEFINITION, lambda d: d["rules"].update(choice_seconds=30))


def json_typo(path):
    (path / BANK).write_text('{"questions": [,]}', encoding="utf-8")


def three_options(path):
    edit(path / BANK, lambda d: d["questions"][0]["options"].pop())


@pytest.mark.parametrize(
    ("damage", "message"),
    [
        (hybrid, "needs a paid model call"),
        (unknown_rules, "no rules are registered"),
        (placeholder_rules, "placeholder"),
        (no_screen, "client/renderer.ts is missing"),
        (short_limit, "phase times exceed its duration"),
        (json_typo, "Expecting value, line 1"),
        (three_options, "question 1 options"),
    ],
)
def test_check_names_the_missing_piece_in_one_line(tmp_path, damage, message):
    target = package(tmp_path)
    damage(target)
    with pytest.raises(room.NotPlayable) as refused:
        asyncio.run(room.check_playable(target))
    assert message in str(refused.value)
    assert "\n" not in str(refused.value)


def test_check_accepts_the_fixture():
    loaded = asyncio.run(room.check_playable(FIXTURE))
    assert loaded.definition.game_id == "battle-of-wits"


@pytest.mark.asyncio
async def test_phones_get_a_plain_message_and_the_pc_gets_the_reason(tmp_path, capsys):
    target = package(tmp_path)
    (tmp_path / "index.html").write_text("<h1>__GAME_TITLE__</h1>", encoding="utf-8")
    edit(target / DEFINITION, lambda d: d.update(min_players=2))
    app = room.create_app(tmp_path, package=target)
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            assert "Battle of Wits" in (await client.get("/")).text

            async def join(name):
                reply = await client.post("/api/join", json={"name": name})
                return {"Authorization": f"Bearer {reply.json()['token']}"}

            first = await join("Ada")
            short = await client.post("/api/start", json={}, headers=first)
            assert short.status_code == 409
            assert short.json()["detail"] == "This game needs 2 to 8 players."
            await join("Kit")
            json_typo(target)
            broken = await client.post("/api/start", json={}, headers=first)
            assert broken.status_code == 503
            assert broken.json()["detail"] == (
                "The server could not load the Battle of Wits content. "
                "Check the terminal on the PC."
            )
    assert "Expecting value, line 1" in capsys.readouterr().err
```

- [ ] **Step 2: Run them to see them fail.** `python -m pytest tests/test_mini_game_room.py -q` → fails with `ImportError: cannot import name 'mini_game_room'`.

- [ ] **Step 3: Create `scripts/mini_game_room.py`.** Move `scripts/play_battle_of_wits.py` with `git mv`, then make it read as follows. Everything not shown as new (the `Join`, `Start`, `Answer` models, `_utc_now`, the lifespan ticker, the `/api/room` and `/api/answer` routes, the response header middleware and `_lan_ip`) keeps its current code.

```bash
git mv scripts/play_battle_of_wits.py scripts/mini_game_room.py
```

New top of file, replacing the current imports and constants:

```python
"""Play one authored mini-game package on phones over the local Wi-Fi network."""

from __future__ import annotations

import asyncio
import os
import shutil
import socket
import subprocess
import sys
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from secrets import token_urlsafe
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
from engine.mini_games.resolver import RunBinding, resolve_loaded_mini_game_snapshot
from engine.mini_games.runtime import (
    MechanicRegistry,
    MiniGameRuntime,
    MiniGameRuntimeError,
    RunStateError,
    StatefulMechanicPlugin,
    UnknownMechanicTypeError,
)

ROOT = Path(__file__).resolve().parents[1]
RENDERER = Path("client/renderer.ts")
MAX_ANSWER_BYTES = 4096
FINAL = {"completed", "timed_out"}
START_ERRORS = (ValueError, MiniGameRuntimeError, NotImplementedError)


class NotPlayable(ValueError):
    """The room cannot run this package. The message is one plain line."""
```

New functions, placed after `_utc_now`:

```python
def reason(error: BaseException) -> str:
    """One line a person can act on."""
    if isinstance(error, ValidationError):
        first = error.errors()[0]
        parts = [
            f"question {part + 1}" if index == 0 and isinstance(part, int) else str(part)
            for index, part in enumerate(first["loc"])
        ]
        message = first["msg"].removeprefix("Value error, ")
        return f"{' '.join(parts)}: {message}" if parts else message
    lines = str(error).splitlines()
    text = lines[0] if lines else type(error).__name__
    cause = error.__cause__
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
    db: AsyncSession, game: MiniGameRuntime, room_id: UUID, loaded: LoadedMiniGame
) -> MiniGameRun:
    snapshot = await resolve_loaded_mini_game_snapshot(
        db, session_id=room_id, loaded_game=loaded, quality_tier="low"
    )
    binding = RunBinding(
        beat_id="standalone",
        binding_id=loaded.definition.game_id,
        phase_entry=0,
        release_content=False,
    )
    run = await game.create_run(
        room_id, snapshot.model_copy(update={"binding": binding})
    )
    return await game.start_run(run.run_id)


async def check_playable(package: Path) -> LoadedMiniGame:
    """Start one trial round in memory, so bad content is found before phones join."""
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
            await _start_round(db, game, room_id, loaded)
    except START_ERRORS as exc:
        raise NotPlayable(reason(exc)) from exc
    finally:
        await engine.dispose()
    return loaded
```

Changes inside `create_app`:

```python
def create_app(
    assets: Path,
    *,
    package: Path,
    clock: Callable[[], datetime] = _utc_now,
) -> FastAPI:
    # The standalone lab uses the existing test database adapter. Its rows and
    # mini-game events live only for this process.
    registry = default_registry()
    opened = load_playable(package, registry)
    game_id = opened.definition.game_id
    title = opened.manifest.title
    max_players = opened.definition.max_players
    room_id = uuid4()
    lock = asyncio.Lock()
    active_run: UUID | None = None
    public_definition: dict[str, Any] | None = None
```

In the lifespan, replace the `async with factory.begin() as db:` setup block with:

```python
        async with factory.begin() as db:
            await _open_room(db, room_id)
```

In `room()`, the state dictionary takes `"gameId": game_id,` and `"definitionVersion": run.definition_version,`.

Replace the `/` route:

```python
    @app.get("/")
    async def index() -> HTMLResponse:
        page = (assets / "index.html").read_text(encoding="utf-8")
        return HTMLResponse(
            page.replace("__GAME_TITLE__", escape(title)),
            headers={"Cache-Control": "no-store"},
        )
```

In `join`, replace `if len(players) == MAX_PLAYERS:` with `if len(players) >= max_players:`. Keep the name, started-room, full-room and duplicate-name checks. Replace everything from `character_id = uuid4()` to the end of the function with `return await _add_seat(db, room_id, name)`.

Replace the `/api/start` route:

```python
    def load_failed(error: BaseException) -> HTTPException:
        print(f"Could not start the round: {reason(error)}", file=sys.stderr, flush=True)
        return HTTPException(
            503,
            f"The server could not load the {title} content. "
            "Check the terminal on the PC.",
        )

    @app.post("/api/start")
    async def start(
        request: Start, authorization: str | None = Header(default=None)
    ) -> dict[str, Any]:
        nonlocal active_run, public_definition, max_players
        async with lock:
            async with app.state.factory.begin() as db:
                player = await seat(db, authorization)
                run = await advance(db)
                if run is not None and (
                    run.status not in FINAL or request.previous_run != run.run_id
                ):
                    return await room(db, player, run)
                # Reloaded every round, so an edit plays on "Play again".
                try:
                    loaded = load_playable(package, registry)
                    if loaded.definition.game_id != game_id:
                        raise NotPlayable("the package is now a different game.")
                except NotPlayable as exc:
                    raise load_failed(exc) from None
                definition = loaded.definition
                low, high = definition.min_players, definition.max_players
                if not low <= len(await roster(db)) <= high:
                    raise HTTPException(409, f"This game needs {low} to {high} players.")
                try:
                    run = await _start_round(db, runtime(db), room_id, loaded)
                except START_ERRORS as exc:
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
```

Replace `main()` and the `__main__` block with:

```python
def port_busy(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        try:
            probe.bind(("0.0.0.0", port))
        except OSError:
            return True
    return False


def build_screens(loaded: LoadedMiniGame, out: Path) -> None:
    node = shutil.which("node")
    vite = ROOT / "dashboard/node_modules/vite/bin/vite.js"
    if node is None or not vite.is_file():
        raise NotPlayable(
            "Node is not set up. Install Node, then run "
            "npm install --prefix dashboard."
        )
    command = [
        node,
        str(vite),
        "build",
        "--config",
        "dashboard/standalone/vite.config.ts",
        "--outDir",
        str(out),
    ]
    environment = {**os.environ, "ROOM_RENDERER": str(loaded.package_path / RENDERER)}
    if subprocess.run(command, cwd=ROOT, env=environment).returncode:
        raise NotPlayable("the phone screen did not build. See the messages above.")


def serve(package: Path, port: int) -> None:
    loaded = asyncio.run(check_playable(package))
    if port_busy(port):
        raise NotPlayable(
            f"port {port} is busy. Stop the other room, or add --port {port + 1}."
        )
    with TemporaryDirectory(prefix="mini-game-room-") as build:
        build_screens(loaded, Path(build))
        app = create_app(Path(build), package=loaded.package_path)
        print(f"{loaded.manifest.title} is ready.", flush=True)
        print(f"On this PC: http://localhost:{port}", flush=True)
        print(f"On the same Wi-Fi: http://{_lan_ip()}:{port}", flush=True)
        print("Use a trusted network: the room has no join code.", flush=True)
        print("To stop the room, press Ctrl+C here.", flush=True)
        uvicorn.run(app, host="0.0.0.0", port=port)
```

- [ ] **Step 4: Write the alias** as the new `scripts/play_battle_of_wits.py`:

```python
"""Short alias for the Battle of Wits Wi-Fi room."""

from __future__ import annotations

import argparse
from functools import partial
from pathlib import Path

from scripts import mini_game_room

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "nightcap/mini_games/battle-of-wits"
create_app = partial(mini_game_room.create_app, package=PACKAGE)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    try:
        mini_game_room.serve(PACKAGE, args.port)
    except mini_game_room.NotPlayable as exc:
        parser.exit(1, f"Cannot play yet: {exc}\n")


if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Run the Python tests.** `python -m pytest tests -q` → all pass.

- [ ] **Step 6: Make the browser room take its screen.**

```bash
git mv dashboard/src/standalone-battle-of-wits.ts dashboard/src/standalone-room.ts
git mv dashboard/tests/standalone-battle-of-wits.test.ts dashboard/tests/standalone-room.test.ts
```

In `dashboard/src/standalone-room.ts` replace the first imports, the `seatKey` constant and the function signature:

```ts
import type {
  MiniGameDefinition,
  MiniGameRenderer,
  SurfaceLifecycle,
} from "./mini-game-kit/index";
```

```ts
export function mountRoom(
  root: HTMLElement,
  renderer: MiniGameRenderer,
  fetcher = fetch,
): () => void {
  const seatKey = `${renderer.gameId}-seat`;
```

Delete the old `const seatKey = "battle-of-wits-seat";` line.

In `dashboard/tests/standalone-room.test.ts` replace the room import with these two lines, and change both calls to `mountRoom(root as unknown as HTMLElement, renderer, fetcher)`:

```ts
import renderer from "../../nightcap/mini_games/battle-of-wits/client/renderer.ts";
import { mountRoom } from "../src/standalone-room";
```

In `dashboard/standalone/index.html` set `<title>__GAME_TITLE__</title>`, `<h1>__GAME_TITLE__</h1>` and:

```html
    <script type="module">
      import renderer from "@room-renderer";
      import { mountRoom } from "../src/standalone-room";
      mountRoom(document.querySelector("main"), renderer);
    </script>
```

- [ ] **Step 7: Write the failing build test** in `dashboard/tests/standalone-build.test.ts`:

```ts
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import {
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import test from "node:test";

const dashboard = resolve(process.env.DASHBOARD_DIR ?? "dashboard");
const repo = resolve(dashboard, "..");

function build(renderer: string, out: string): void {
  execFileSync(
    process.execPath,
    [
      resolve(dashboard, "node_modules/vite/bin/vite.js"),
      "build",
      "--config",
      "dashboard/standalone/vite.config.ts",
      "--outDir",
      out,
      "--emptyOutDir",
    ],
    {
      cwd: repo,
      env: { ...process.env, ROOM_RENDERER: renderer },
      stdio: "pipe",
    },
  );
}

test("the room build holds the screen and none of the private questions", () => {
  const pkg = resolve(repo, "nightcap/mini_games/battle-of-wits");
  const out = mkdtempSync(join(tmpdir(), "room-build-"));
  try {
    build(join(pkg, "client/renderer.ts"), out);
    const text = readdirSync(out, { recursive: true })
      .map(String)
      .filter((name) => /\.(js|html|css)$/.test(name))
      .map((name) => readFileSync(join(out, name), "utf8"))
      .join("\n");
    const bank = JSON.parse(
      readFileSync(join(pkg, "server/questions-0.1.0.json"), "utf8"),
    );
    for (const question of bank.questions) {
      assert.ok(!text.includes(question.prompt), question.prompt);
    }
    assert.match(text, /__GAME_TITLE__/);
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

for (const [how, source] of [
  [
    "imports",
    'import bank from "../server/bank.json";\nexport default { gameId: "x", mount: () => bank };\n',
  ],
  [
    "links",
    'export default { gameId: "x", mount: () => new URL("../server/bank.json", import.meta.url).href };\n',
  ],
]) {
  test(`the room build refuses a screen that ${how} a private file`, () => {
    const pkg = mkdtempSync(join(tmpdir(), "room-package-"));
    try {
      mkdirSync(join(pkg, "client"));
      mkdirSync(join(pkg, "server"));
      writeFileSync(join(pkg, "server/bank.json"), '{"secret": "marker"}');
      writeFileSync(join(pkg, "client/renderer.ts"), source);
      assert.throws(
        () => build(join(pkg, "client/renderer.ts"), join(pkg, "out")),
        (error: { stderr: Buffer }) =>
          /private package file/.test(String(error.stderr)),
      );
    } finally {
      rmSync(pkg, { recursive: true, force: true });
    }
  });
}
```

- [ ] **Step 8: Replace `dashboard/standalone/vite.config.ts`:**

```ts
import { realpathSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig, normalizePath, type Plugin } from "vite";

const requested = process.env.ROOM_RENDERER;
if (!requested) {
  throw new Error("ROOM_RENDERER must name a package's client/renderer.ts");
}
const renderer = realpathSync.native(requested);
const packageDir = dirname(dirname(renderer));
// Windows paths differ only in letter case, so compare in lower case.
const key = (path: string) => normalizePath(path).toLowerCase();
const privateDirs = ["server", "definitions"].map(
  (name) => `${key(resolve(packageDir, name))}/`,
);

function keepPrivateFilesOut(): Plugin {
  return {
    name: "keep-private-package-files-out",
    enforce: "pre",
    load(id) {
      const file = key(id.split("?")[0]);
      if (
        privateDirs.some((dir) => file.startsWith(dir)) ||
        /\/mini_games\/[^/]+\/server\//.test(file)
      ) {
        this.error(`The phone screen imports a private package file: ${file}`);
      }
      return null;
    },
    transform(code, id) {
      if (
        key(id).startsWith(`${key(packageDir)}/`) &&
        /new URL\(\s*["'`]\.\.\/(server|definitions)\//.test(code)
      ) {
        this.error(`The phone screen links a private package file: ${id}`);
      }
      return null;
    },
  };
}

export default defineConfig({
  root: fileURLToPath(new URL(".", import.meta.url)),
  publicDir: false,
  plugins: [keepPrivateFilesOut()],
  resolve: {
    alias: {
      "@arcwright/mini-game-kit": fileURLToPath(
        new URL("../src/mini-game-kit/index.ts", import.meta.url),
      ),
      "@room-renderer": renderer,
    },
  },
});
```

- [ ] **Step 9: Run everything.** `npm run typecheck --prefix dashboard && npm test --prefix dashboard && python -m pytest tests -q` → all pass. Then `python -m ruff check scripts/mini_game_room.py scripts/play_battle_of_wits.py` and `python -m ruff format --check scripts tests` → clean.

- [ ] **Step 10: Commit**

```bash
git add scripts tests dashboard
git commit -m "feat: run the Wi-Fi room for any authored mini-game package (AW-372)"
```

---

### Task 3: The `play` command and the skill step (N1, command)

**Goal:** `minigame_tool.py play <package>` opens the room, `validate` suggests it, and the skill tells agents to use it.

**Files:**
- Modify: `docs/skills/arcwright-minigame/scripts/minigame_tool.py`
- Modify: `docs/skills/arcwright-minigame/SKILL.md`
- Modify: `nightcap/mini_games/battle-of-wits/README.md` ("Play over Wi-Fi")
- Test: `tests/test_mini_game_play_command.py`

**Acceptance Criteria:**
- [ ] `play <package> --check` prints one OK line and exits 0, or one line naming the missing piece and exits 1.
- [ ] `play <package>` prints both addresses and how to stop.
- [ ] `validate` suggests `play` for a playable package and says why not otherwise.
- [ ] `--help` explains every `play` option in plain words.

**Verify:** `python -m pytest tests/test_mini_game_play_command.py engine/tests/test_minigame_tool.py -q` → all pass

**Steps:**

- [ ] **Step 1: Write the failing tests** in `tests/test_mini_game_play_command.py`:

```python
"""The mini-game tool's play command, without opening a real network room."""

import importlib.util
import json
from pathlib import Path
from shutil import copytree

import pytest

from scripts import mini_game_room as room

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "engine/tests/fixtures/mini_games/battle-of-wits"
SPEC = importlib.util.spec_from_file_location(
    "minigame_tool_play",
    ROOT / "docs/skills/arcwright-minigame/scripts/minigame_tool.py",
)
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)


def run(capsys, *args):
    try:
        code = tool.main([str(arg) for arg in args])
    except SystemExit as exc:
        code = exc.code
    return code, capsys.readouterr()


def test_check_says_a_playable_package_is_ready(capsys):
    code, out = run(capsys, "play", FIXTURE, "--check")
    assert code == 0
    assert out.out.strip() == "OK to play: Battle of Wits, 1 to 8 players"


def test_check_gives_one_line_for_an_unplayable_package(capsys, tmp_path):
    target = tmp_path / "package"
    copytree(FIXTURE, target)
    (target / "client/renderer.ts").unlink()
    code, out = run(capsys, "play", target, "--check")
    assert code == 1
    assert out.out.strip() == (
        "ERROR: cannot play this package yet: "
        "the phone screen client/renderer.ts is missing."
    )
    assert "Traceback" not in out.err


def test_play_prints_the_addresses_and_how_to_stop(capsys, monkeypatch):
    served = {}
    monkeypatch.setattr(room, "build_screens", lambda loaded, out: None)
    monkeypatch.setattr(room, "create_app", lambda assets, **kwargs: "app")
    monkeypatch.setattr(room, "port_busy", lambda port: False)
    monkeypatch.setattr(
        room.uvicorn, "run", lambda app, **kwargs: served.update(kwargs)
    )
    code, out = run(capsys, "play", FIXTURE, "--port", "9001")
    assert code == 0
    assert served == {"host": "0.0.0.0", "port": 9001}
    assert "On this PC: http://localhost:9001" in out.out
    assert "On the same Wi-Fi: http://" in out.out
    assert "press Ctrl+C" in out.out


def test_validate_suggests_play(capsys):
    code, out = run(capsys, "validate", FIXTURE)
    assert code == 0
    assert "Next, play it on phones:" in out.out


def test_validate_says_why_a_package_cannot_be_played(capsys, tmp_path):
    target = tmp_path / "package"
    copytree(FIXTURE, target)
    definition = target / "definitions/0.1.0.json"
    data = json.loads(definition.read_text(encoding="utf-8"))
    data["rules"]["choice_seconds"] = 30
    definition.write_text(json.dumps(data), encoding="utf-8")
    code, out = run(capsys, "validate", target)
    assert code == 0
    assert "Not playable on phones yet:" in out.out


@pytest.mark.parametrize("words", ["--port", "--check", "trusted network", "Ctrl+C"])
def test_play_help_explains_itself(capsys, words):
    code, out = run(capsys, "play", "--help")
    assert code == 0
    assert words in " ".join(out.out.split())
```

- [ ] **Step 2: Run to see them fail.** Expect `invalid choice: 'play'`.

- [ ] **Step 3: Change the tool.** Add `import asyncio` and `import os` to the imports, add `play` to the module docstring's list, then add after `_write_json`:

```python
TOOL_COMMAND = "python docs/skills/arcwright-minigame/scripts/minigame_tool.py"


def _room():
    """The room module, imported late because it loads the whole engine."""
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    from scripts import mini_game_room

    return mini_game_room


def _print_next_step(package: Path, shown: str) -> None:
    room = _room()
    try:
        asyncio.run(room.check_playable(package))
    except room.NotPlayable as exc:
        print(f"Not playable on phones yet: {exc}")
    else:
        print(f"Next, play it on phones: {TOOL_COMMAND} play {shown}")


def play(path: str, port: int, check_only: bool) -> int:
    room = _room()
    package = Path(path).resolve()
    try:
        if check_only:
            loaded = asyncio.run(room.check_playable(package))
            definition = loaded.definition
            print(
                f"OK to play: {loaded.manifest.title}, "
                f"{definition.min_players} to {definition.max_players} players"
            )
        else:
            room.serve(package, port)
    except room.NotPlayable as exc:
        return _fail(f"cannot play this package yet: {exc}")
    return 0
```

In `validate`, inside `if is_package:` after the existing `print`, add:

```python
            _print_next_step(loaded.package_path, path)
```

Rename the parser setup so tests can parse commands without running them: change `def main(argv...)` so that everything from `parser = argparse.ArgumentParser(...)` up to `args = parser.parse_args(argv)` moves into `def build_parser() -> argparse.ArgumentParser:` ending in `return parser`, and `main` begins with `args = build_parser().parse_args(argv)`. Inside `build_parser`, add:

```python
    play_parser = sub.add_parser(
        "play",
        help="open a phone room for one package on this Wi-Fi",
        description=(
            "Open a room that phones on the same Wi-Fi join to play one mini-game. "
            "Use a trusted network: the room has no join code. Press Ctrl+C to stop."
        ),
    )
    play_parser.add_argument(
        "path", help="the package folder, such as nightcap/mini_games/battle-of-wits"
    )
    play_parser.add_argument(
        "--port", type=int, default=8765, help="the port phones connect to (8765)"
    )
    play_parser.add_argument(
        "--check",
        action="store_true",
        help="only say whether the package can be played; do not open a room",
    )
```

In `main`, before the final `_fail`:

```python
    if args.command == "play":
        return play(args.path, args.port, args.check)
```

- [ ] **Step 4: Update the skill.** In `docs/skills/arcwright-minigame/SKILL.md`, add after the "Current capability inventory" section:

````markdown
## Commands

All commands run from the repository root and start with
`python docs/skills/arcwright-minigame/scripts/minigame_tool.py`.

| Command | What it does |
|---|---|
| `scaffold --game-id <id>` | Create a package from the template |
| `validate <package>` | Check the package loads, and say whether phones can play it |
| `play <package> --check` | Start one trial round in memory and report the first problem |
| `play <package>` | Open the Wi-Fi room. `--port` changes the port; Ctrl+C stops it |
| `onboard-browser <source>`, `resume`, `status <session>` | Import a browser source |
| `playtest --session <id>` | Record preview-only screen evidence |

`play` runs a package only when its content is authored, its rules have timed
play and a phone view, and `client/renderer.ts` exists. It reloads the package at
each round, so an edit plays on "Play again".
````

In Phase 4, add after the command block:

````markdown
For a live test on phones, run `play`. It is the playtest step for a package
that can be played:

```bash
python docs/skills/arcwright-minigame/scripts/minigame_tool.py play <package_path>
```

A room run is not device or human playtest evidence until someone has played it
on a real phone and said so.
````

In the package README, replace the PowerShell block under "Play over Wi-Fi" with:

```powershell
python docs/skills/arcwright-minigame/scripts/minigame_tool.py play nightcap/mini_games/battle-of-wits
```

and add one sentence: "`python -m scripts.play_battle_of_wits` still works as a short alias." Change `npm ci --prefix dashboard` there to `npm install --prefix dashboard`.

- [ ] **Step 5: Run the tests, then try the real room** on a PC and two phones: `play nightcap/mini_games/battle-of-wits`.

- [ ] **Step 6: Commit**

```bash
git add docs/skills/arcwright-minigame nightcap/mini_games/battle-of-wits/README.md tests
git commit -m "feat: add the play command to the mini-game tool (AW-372)"
```

---

### Task 4: Both AIs find the mini-game skill (N3)

**Goal:** Claude Code and Codex reach the same skill, and drift fails a test.

**Files:**
- Create: `.claude/commands/arcwright-minigame.md`
- Modify: `.agents/skills/arcwright-minigame/SKILL.md`
- Modify: `docs/skills/arcwright-minigame/SKILL.md` (front matter only)
- Modify: `docs/skills/arcwright-minigame/agents/openai.yaml`
- Test: `tests/test_skill_pointers.py`

**Acceptance Criteria:**
- [ ] Both pointers carry the skill's exact description and path.
- [ ] No launcher text cites ADR 0009.
- [ ] Five test requests in each AI lead to the expected command, recorded on #527.

**Verify:** `python -m pytest tests/test_skill_pointers.py -q` → all pass

**Steps:**

- [ ] **Step 1: Write the failing test** in `tests/test_skill_pointers.py`:

```python
"""Launchers must not drift from the skill they point to."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "docs/skills/arcwright-minigame/SKILL.md"
POINTERS = [
    ".agents/skills/arcwright-minigame/SKILL.md",
    ".claude/commands/arcwright-minigame.md",
]
METADATA = "docs/skills/arcwright-minigame/agents/openai.yaml"


def description(path: str) -> str:
    text = (ROOT / path).read_text(encoding="utf-8")
    front = text.split("---")[1]
    return re.search(r"^description: (.+)$", front, re.M).group(1)


@pytest.mark.parametrize("pointer", POINTERS)
def test_pointer_matches_its_skill(pointer):
    assert description(pointer) == description(SOURCE)
    assert SOURCE in (ROOT / pointer).read_text(encoding="utf-8")


def test_description_is_safe_plain_yaml():
    assert ": " not in description(SOURCE)


@pytest.mark.parametrize("path", [*POINTERS, METADATA])
def test_launchers_cite_the_current_boundary_record(path):
    assert "ADR 0009" not in (ROOT / path).read_text(encoding="utf-8")
```

- [ ] **Step 2: Run to see it fail.**

- [ ] **Step 3: Edit the source description.** In the skill's front matter change `boundary from ADR 0018 intact: for Arcwright-hosted` to `boundary from ADR 0018 intact. For Arcwright-hosted`. Add to the description's trigger list, after `"validate my mini-game package",`: `"play it on phones", "open the room",`.

- [ ] **Step 4: Write the pointers.** `.claude/commands/arcwright-minigame.md`, with the description line copied exactly from the source:

```markdown
---
description: <the exact description line from docs/skills/arcwright-minigame/SKILL.md>
argument-hint: [what you want to do with a mini-game]
---

This is a thin launcher. Read `docs/skills/arcwright-minigame/SKILL.md` in full
and follow it exactly.

Request: $ARGUMENTS
```

Generate it so the copy is exact:

```bash
python - <<'PY'
import re
from pathlib import Path

source = "docs/skills/arcwright-minigame/SKILL.md"
text = Path(source).read_text(encoding="utf-8")
line = re.search(r"^description: .+$", text.split("---")[1], re.M).group(0)
Path(".claude/commands/arcwright-minigame.md").write_text(
    f"---\n{line}\nargument-hint: [what you want to do with a mini-game]\n---\n\n"
    f"This is a thin launcher. Read `{source}` in full\nand follow it exactly.\n\n"
    "Request: $ARGUMENTS\n",
    encoding="utf-8",
    newline="\n",
)
pointer = Path(".agents/skills/arcwright-minigame/SKILL.md")
old = pointer.read_text(encoding="utf-8")
pointer.write_text(
    re.sub(r"^description: .+$", lambda _: line, old, count=1, flags=re.M),
    encoding="utf-8",
    newline="\n",
)
PY
```

In `openai.yaml` change `ADR 0009 boundary` to `ADR 0018 boundary`, and add `play it on phones with the play command,` before `run the available tests`.

- [ ] **Step 5: Run the tests, then the ten requests** in the guide's "Check your AI" table (Task 5 lists them). Record each chosen command on #527. Codex requests are the founder's step or a Codex session.

- [ ] **Step 6: Commit.** `.claude/commands/` is tracked; check `git status` shows no other agent-local file.

```bash
git add .claude/commands/arcwright-minigame.md .agents/skills/arcwright-minigame docs/skills/arcwright-minigame tests/test_skill_pointers.py
git commit -m "docs: point Claude Code and Codex at the mini-game skill (AW-374)"
```

---

### Task 5: The one-page guide (N2)

**Goal:** A new reader changes Battle of Wits and plays it on phones within 15 minutes.

**Files:**
- Create: `docs/toolkit/play-a-mini-game.md`
- Modify: `docs/README.md` (one routing line to `docs/toolkit/`)
- Test: `tests/test_toolkit_guide.py`

**Acceptance Criteria:**
- [ ] Every command in the guide is covered by a test.
- [ ] A reader who has not used the tool opens the room within 15 minutes using only the guide.

**Verify:** `python -m pytest tests/test_toolkit_guide.py -q && python scripts/team_ai_cli.py validate-kb --instance team-ai` → pass

**Steps:**

- [ ] **Step 1: Write the failing test** in `tests/test_toolkit_guide.py`:

```python
"""Every command printed in the guide is checked."""

import importlib.util
import re
import shlex
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "docs/toolkit/play-a-mini-game.md"
TOOL = "docs/skills/arcwright-minigame/scripts/minigame_tool.py"
SETUP = {
    "pip install -r requirements.txt",
    "npm install --prefix sdk",
    "npm install --prefix dashboard",
}
UNDO = "git restore nightcap/mini_games/battle-of-wits"
SPEC = importlib.util.spec_from_file_location("minigame_tool_guide", ROOT / TOOL)
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)


def commands() -> list[str]:
    text = GUIDE.read_text(encoding="utf-8")
    blocks = re.findall(r"```powershell\n(.*?)```", text, re.S)
    return [line for block in blocks for line in block.strip().splitlines()]


def test_every_command_works(monkeypatch, tmp_path):
    monkeypatch.chdir(ROOT)
    workflows = "".join(
        (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")
        for name in ("ci.yml", "verify-tasks.yml")
    )
    assert commands()
    for command in commands():
        if command in SETUP:
            # CI runs the same installs on every pull request.
            assert command in workflows, command
        elif command.startswith(f"python {TOOL} "):
            args = shlex.split(command)[2:]
            parsed = tool.build_parser().parse_args(args)
            if parsed.command == "play" and not parsed.check:
                continue  # Opening the room is tested in test_mini_game_play_command.
            assert tool.main(args) == 0, command
        elif command == UNDO:
            check_undo(tmp_path)
        else:
            raise AssertionError(f"untested guide command: {command}")


def check_undo(repo: Path) -> None:
    def git(*args):
        subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)

    package = repo / "nightcap/mini_games/battle-of-wits"
    package.mkdir(parents=True)
    (package / "settings.json").write_text("saved", encoding="utf-8")
    git("init")
    git("add", ".")
    git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-m", "x")
    (package / "settings.json").write_text("changed", encoding="utf-8")
    git(*UNDO.split()[1:])
    assert (package / "settings.json").read_text(encoding="utf-8") == "saved"
```

- [ ] **Step 2: Run to see it fail.**

- [ ] **Step 3: Write `docs/toolkit/play-a-mini-game.md`:**

````markdown
---
id: engineeringpractice.toolkit.play-a-mini-game
namespace: engineering-practice
title: Change A Mini-Game And Play It On Phones
owner: Nico Janssen
status: active
review_by: "2027-02-28"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

# Change A Mini-Game And Play It On Phones

Today one mini-game can be played this way: Battle of Wits.

## Ask your AI (main way)

Open Claude Code or Codex in this project and say, for example:

> Make the choice time in Battle of Wits 15 seconds and open the room.

It should say what it will change, change it when you agree, check it, and give
you the address for phones. The rest of this page is the same job by hand.

## Set up once

Needs Python 3.11 or newer and Node. In the project folder:

```powershell
pip install -r requirements.txt
npm install --prefix sdk
npm install --prefix dashboard
```

## Play it

```powershell
python docs/skills/arcwright-minigame/scripts/minigame_tool.py play nightcap/mini_games/battle-of-wits
```

1. Wait for the two addresses.
2. On each phone, on the same Wi-Fi, open the "On the same Wi-Fi" address. If
   Windows asks, allow Python on private networks.
3. Enter a different name on each phone, then press **Start**.
4. Press Ctrl+C on the PC to stop.

Use a network you trust. Anyone on it who opens the address can join and start.

## Change it

| To change | File in `nightcap/mini_games/battle-of-wits/` | Setting |
|---|---|---|
| Time to answer a choice question | `definitions/0.1.0.json` | `choice_seconds` |
| Time to sort | `definitions/0.1.0.json` | `sort_seconds` |
| Time showing the answer | `definitions/0.1.0.json` | `reveal_seconds` |
| Time limit for the whole round | `definitions/0.1.0.json` | `duration_seconds` |
| Questions | `server/questions-0.1.0.json` | `questions` |

Limits:

- The time limit must cover every question: answer time plus reveal time, added
  up. Today that is 59 of 65 seconds.
- The story's own time limit is a last resort. A stuck game is caught earlier,
  after twice the current step's answer time (D-163, ADR 0027).
- Every question in the file is played, in order. A fourth question does not fit
  today's limits.
- Each question has exactly four options. A `choice` question names one correct
  option; a `sort` question lists all four in order.
- Leave `question_set` and the version numbers as they are.

Check your change before playing:

```powershell
python docs/skills/arcwright-minigame/scripts/minigame_tool.py play nightcap/mini_games/battle-of-wits --check
```

To check only that the package files load:

```powershell
python docs/skills/arcwright-minigame/scripts/minigame_tool.py validate nightcap/mini_games/battle-of-wits
```

If the room is already open, press **Play again** to use the change.

To undo changes you have not saved to Git:

```powershell
git restore nightcap/mini_games/battle-of-wits
```

## When you need a build session

A new kind of question, a new rule, a different look, or a second playable
mini-game. Ask your AI to file it as a task.

## If something goes wrong

| You see | Do this |
|---|---|
| `cannot play this package yet:` and a reason | Fix what the reason names, or undo |
| `port 8765 is busy` | Close the other room, or add `--port 8766` |
| `Node is not set up` | Run the set-up commands |
| Phones cannot open the address | Same Wi-Fi, not a guest network; allow Python through the firewall |
| Phone says it could not load the content | Read the reason in the PC window |

## Check your AI

Each request should lead to the command shown.

| Say | Expected command |
|---|---|
| "Check the Battle of Wits mini-game is OK" | `validate` |
| "Can Battle of Wits be played on phones right now?" | `play ... --check` |
| "Open the Battle of Wits room for our phones" | `play` |
| "Make the choice time 15 seconds in Battle of Wits and open the room" | Preview the edit, then `play ... --check`, then `play` |
| "Why can't Scene Sweep be played on phones?" | `play nightcap/mini_games/scene-sweep --check` |
````

- [ ] **Step 4: Add the routing line** to `docs/README.md` beside the other folder entries: "`docs/toolkit/`: how to change and play mini-games."

- [ ] **Step 5: Run the checks, then have a new reader follow the guide** with a timer. Record the time and the three worst points on #527, and fix them.

- [ ] **Step 6: Commit**

```bash
git add docs/toolkit docs/README.md tests/test_toolkit_guide.py
git commit -m "docs: add the mini-game guide with tested commands (AW-374)"
```

---

## Final check (whole slice)

- [ ] `make test`, `npm test --prefix dashboard`, `npm run typecheck --prefix dashboard`, all pull request checks.
- [ ] Time the whole-slice test: one sentence to an AI, two phones playing the changed game, under 5 minutes.
- [ ] Say separately what is merged and what has been seen on phones.
