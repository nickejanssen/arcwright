"""The story creator: a local, token-protected page for making Nightcap cases.

Follows the safety pattern of ``toolkit_question_editor.py``: the server listens
on this PC only, checks a one-time token, the host and the origin, and never
writes over a file that changed since the page read it. Nothing is deleted.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.util
import json
import re
import secrets
import webbrowser
from collections.abc import Callable
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from typing import Any

from engine.arc.registry import load_arc_definition
from scripts.story_notes import notes_for
from scripts.story_template import build_case

ROOT = Path(__file__).resolve().parents[1]
ARC_ID = "nightcap-agency-race-1a"
EXAMPLE = "example"
MAX_REQUEST = 4_000_000


def find_play() -> tuple[Callable[..., dict] | None, Callable[[], Any] | None]:
    """``start`` and ``stop`` from ``story_play.py``; Nones while it is missing."""
    if importlib.util.find_spec("scripts.story_play") is None:
        return None, None
    module = importlib.import_module("scripts.story_play")
    return module.start, getattr(module, "stop", None)


def _dump(case: dict) -> bytes:
    return (json.dumps(case, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _filled(case: dict) -> dict:
    """Add the lists a valid case may leave out (engine/case/authored/models.py),
    because the page reads every one of them."""
    case.setdefault("briefing", [])
    for member in case.get("cast", []):
        member.setdefault("knows", [])
    for subject in case.get("subjects", []):
        if subject.get("confrontation"):
            subject["confrontation"].setdefault("catches", [])
    for opportunity in case.get("opportunities", []):
        opportunity.setdefault("requires", [])
        opportunity.setdefault("excludes", [])
    for slot in case.get("solution", []):
        for answer in slot.get("accepted", []):
            answer.setdefault("needs", [])
    return case


class Creator:
    def __init__(
        self,
        folder: Path,
        play: Callable[..., dict] | None = None,
        stop: Callable[[], Any] | None = None,
    ):
        self.folder = Path(folder).resolve()
        self.play_case = play
        self.stop_game = stop
        self.playing = False
        arc = load_arc_definition(ARC_ID)
        if arc is None:
            raise ValueError("The Nightcap game settings are missing.")
        self.beats = [beat.beat_id for beat in arc.beats]
        self.rounds = [
            {"id": beat, "label": f"Round {beat.removeprefix('round_')}"}
            for beat in self.beats
            if beat.startswith("round_")
        ]

    # --- files ----------------------------------------------------------------

    def _path(self, key: str) -> Path:
        for path in self._files():
            if path.stem == key:
                return path
        raise ValueError("That case is no longer there.")

    def _files(self) -> list[Path]:
        return sorted(
            (
                p
                for p in self.folder.glob("*.json")
                if not p.name.endswith(".draft.json") and p.stem != EXAMPLE
            ),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )

    @staticmethod
    def _draft(path: Path) -> Path:
        return path.with_name(f"{path.stem}.draft.json")

    def _scratch(self, path: Path) -> Path:
        """Where unsaved work is kept, so closing the page loses nothing."""
        return self.folder / "versions" / f"{path.stem}.unsaved"

    def _revision(self, path: Path) -> str:
        draft = self._draft(path)
        data = path.read_bytes() + b"\0"
        data += draft.read_bytes() if draft.exists() else b""
        return hashlib.sha256(data).hexdigest()

    def _new_version_path(self, path: Path, kind: str = "") -> Path:
        versions = self.folder / "versions"
        versions.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S_%f")
        return versions / f"{path.stem}{kind}.{stamp}.json"

    def _keep(self, path: Path) -> None:
        """Copy a file into versions before it is written over."""
        with self._new_version_path(path).open("xb") as copy:
            copy.write(path.read_bytes())

    @staticmethod
    def _write(path: Path, data: bytes) -> None:
        temporary = path.with_name(path.name + ".writing")
        temporary.write_bytes(data)
        temporary.replace(path)

    def _example(self) -> dict:
        """The invented test case, spread over the four rounds."""
        fixture = ROOT / "engine/tests/fixtures/authored_case/valid_case.json"
        case = json.loads(fixture.read_text(encoding="utf-8"))
        names = dict(
            zip(("beat_one", "beat_two", "beat_three"), self.beats_of(), strict=False)
        )
        for look in case["opportunities"]:
            beats = [names[beat] for beat in look["beats"]]
            if "round_3" in beats:
                beats.append("round_4")
            look["beats"] = beats
        case["title"] = "The Quiet Lantern"
        return case

    def beats_of(self) -> list[str]:
        return [r["id"] for r in self.rounds]

    # --- what the page asks for -------------------------------------------------

    def cases(self) -> list[dict]:
        found = []
        for path in self._files():
            draft = self._draft(path)
            try:
                text = (draft if draft.exists() else path).read_text(encoding="utf-8")
                data = json.loads(text)
                if "format_version" not in data:
                    continue
                title = str(data.get("title") or "A case with no name")
            except (OSError, ValueError, TypeError):
                title = "A case that can't be read"
            found.append(
                {
                    "key": path.stem,
                    "title": title,
                    "draft": draft.exists(),
                    "example": False,
                }
            )
        found.append(
            {
                "key": EXAMPLE,
                "title": self._example()["title"],
                "draft": False,
                "example": True,
            }
        )
        return found

    def check(self, key: str, revision: str, case: dict) -> dict:
        result = notes_for(case, self.beats)
        if key != EXAMPLE:
            self._remember(self._path(key), revision, case)
        return result

    def _remember(self, path: Path, revision: str, case: dict) -> None:
        """Keep words that are not in the case file. Nothing is kept when they
        are, so a later outside change is never mistaken for the writer's words."""
        scratch, draft = self._scratch(path), self._draft(path)
        source = draft if draft.exists() else path
        if revision == self._revision(path):
            if case == _filled(json.loads(source.read_text(encoding="utf-8"))):
                scratch.unlink(missing_ok=True)
                return
        scratch.parent.mkdir(parents=True, exist_ok=True)
        self._write(scratch, _dump({"base": revision, "case": case}))

    def load(self, key: str) -> dict:
        unsaved, outside = None, False
        if key == EXAMPLE:
            case, revision, draft = self._example(), EXAMPLE, False
        else:
            path = self._path(key)
            draft = self._draft(path).exists()
            source = self._draft(path) if draft else path
            try:
                case = _filled(json.loads(source.read_text(encoding="utf-8")))
            except ValueError as exc:
                raise ValueError(
                    "This case is damaged and can't be opened. Earlier copies are "
                    "in the versions folder beside it."
                ) from exc
            revision = self._revision(path)
            scratch = self._scratch(path)
            if scratch.exists():
                kept = json.loads(scratch.read_text(encoding="utf-8"))
                if kept["case"] != case:
                    unsaved, outside = kept["case"], kept["base"] != revision
                    # Whatever is typed next, the offered words have a copy.
                    spare = self._new_version_path(path, ".unsaved")
                    spare.write_bytes(_dump(unsaved))
        return {
            "key": key,
            "title": str(case.get("title", "")),
            "case": case,
            "revision": revision,
            "draft": draft,
            "example": key == EXAMPLE,
            "unsaved": unsaved,
            "outside": outside,
            **notes_for(case, self.beats),
        }

    def _unused_path(self, title: str) -> Path:
        self.folder.mkdir(parents=True, exist_ok=True)
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40] or "case"
        path, number = self.folder / f"{slug}.json", 2
        while path.exists() or path.stem == EXAMPLE or self._scratch(path).exists():
            path, number = self.folder / f"{slug}-{number}.json", number + 1
        return path

    def new(self, answers: dict) -> dict:
        case = build_case(
            title=str(answers["title"]),
            happened=str(answers["happened"]),
            people=[str(p) for p in answers["people"]],
            culprit=int(answers["culprit"]),
            how=str(answers["how"]),
            lie=str(answers["lie"]),
        )
        path = self._unused_path(case["title"])
        with path.open("xb") as made:
            made.write(_dump(case))
        return self.load(path.stem)

    def save(self, key: str, revision: str, case: dict) -> dict:
        """A fair case replaces the file the game reads. An unfair one is kept
        beside it as a draft, so the game still has a case it can play."""
        if not isinstance(case, dict):
            raise ValueError("There is nothing to save.")
        if key == EXAMPLE:
            path = self._unused_path(f"{case.get('title') or 'case'} copy")
            own = f"story-{secrets.token_hex(4)}"
            case = {**case, "case_id": own}
            fair = notes_for(case, self.beats)["fair"]
            # An unfair copy is a draft over the untouched example, which plays.
            with path.open("xb") as made:
                made.write(_dump(case if fair else {**self._example(), "case_id": own}))
            if not fair:
                self._write(self._draft(path), _dump(case))
            return self.load(path.stem)
        path = self._path(key)
        # Checking takes a moment: look for an outside change after it, not before.
        fair = notes_for(case, self.beats)["fair"]
        if revision != self._revision(path):
            self._remember(path, revision, case)
            raise ValueError(
                "This case changed somewhere else, so it was not saved over. Open it "
                "again to see the newer words. Yours are kept and offered back."
            )
        draft, data = self._draft(path), _dump(case)
        if fair:
            if path.read_bytes() != data:
                self._keep(path)
                self._write(path, data)
            if draft.exists():
                draft.replace(self._new_version_path(path, ".draft"))
        else:
            if draft.exists():
                self._keep(draft)
            self._write(draft, data)
        self._scratch(path).unlink(missing_ok=True)  # the words are saved now
        return self.load(key)

    def play(self, key: str, revision: str, round_number: int) -> dict:
        if self.play_case is None:
            raise ValueError("Play is not set up on this computer yet.")
        if key == EXAMPLE:
            raise ValueError("Save your own copy first, then play it.")
        path = self._path(key)
        if revision != self._revision(path) or self._draft(path).exists():
            raise ValueError("Save the case with nothing left to fix, then play.")
        if not 1 <= round_number <= len(self.rounds):
            raise ValueError("Choose a round to start from.")
        links = self.play_case(path, round_number)
        self.playing = True
        return links

    def close(self) -> None:
        """Stop the game this creator started, if it started one."""
        if self.playing and self.stop_game is not None:
            self.stop_game()
        self.playing = False


class CreatorServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, creator: Creator, port: int = 0):
        super().__init__(("127.0.0.1", port), CreatorHandler)
        self.creator = creator
        self.creator_lock = Lock()
        self.launch_token = secrets.token_urlsafe(32)
        self.session_token = secrets.token_urlsafe(32)
        self.origin = f"http://127.0.0.1:{self.server_port}"


class CreatorHandler(BaseHTTPRequestHandler):
    server: CreatorServer
    timeout = 10

    def log_message(self, *_args: Any) -> None:
        # Never log tokens or story words.
        pass

    def send(
        self, status: int, data: Any, content_type: str = "application/json"
    ) -> None:
        body = json.dumps(data).encode() if content_type == "application/json" else data
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'unsafe-inline'; "
            "style-src 'unsafe-inline'; connect-src 'self'; font-src 'self'; "
            "img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def trusted_host(self) -> bool:
        return self.headers.get("Host") == self.server.origin.removeprefix("http://")

    def do_GET(self) -> None:
        if not self.trusted_host() or self.path not in {"/", "/cinzel.ttf"}:
            self.send(403, {"error": "Request refused."})
            return
        if self.path == "/cinzel.ttf":
            font = ROOT / "dashboard/third_party/fonts/Cinzel.ttf"
            self.send(200, font.read_bytes(), "font/ttf")
            return
        page = Path(__file__).with_name("story_creator.html").read_bytes()
        self.send(200, page, "text/html; charset=utf-8")

    def do_POST(self) -> None:
        # Drain the bounded request before replying, including refused requests.
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_REQUEST:
                raise ValueError("That is too big to take in one go.")
            body = self.rfile.read(length)
        except (ValueError, OSError) as exc:
            self.send(400, {"error": str(exc)})
            return
        if not self.trusted_host() or self.headers.get("Origin") != self.server.origin:
            self.send(403, {"error": "Request refused."})
            return
        with self.server.creator_lock:
            self.answer(body)

    def answer(self, body: bytes) -> None:
        server, creator = self.server, self.server.creator
        token = self.headers.get("Authorization", "").removeprefix("Bearer ")
        if not token.isascii():
            self.send(403, {"error": "Request refused."})
            return
        opening = (
            self.path == "/open"
            and server.launch_token
            and secrets.compare_digest(token, server.launch_token)
        )
        if not opening and not secrets.compare_digest(token, server.session_token):
            self.send(403, {"error": "Start the story creator again to open it."})
            return
        try:
            data = json.loads(body)
            if opening:
                server.launch_token = ""
                result = {
                    "token": server.session_token,
                    "cases": creator.cases(),
                    "rounds": creator.rounds,
                    "play": creator.play_case is not None,
                }
            elif self.path == "/cases":
                result = {
                    "cases": creator.cases(),
                    "rounds": creator.rounds,
                    "play": creator.play_case is not None,
                }
            elif self.path == "/load":
                result = creator.load(data["key"])
            elif self.path == "/check":
                result = creator.check(data["key"], data["revision"], data["case"])
            elif self.path == "/new":
                result = creator.new(data["answers"])
            elif self.path == "/save":
                result = creator.save(data["key"], data["revision"], data["case"])
            elif self.path == "/play":
                result = creator.play(data["key"], data["revision"], int(data["round"]))
            else:
                self.send(404, {"error": "That isn't something the creator does."})
                return
        except (ValueError, OSError) as exc:
            self.send(400, {"error": str(exc)})
            return
        except (KeyError, TypeError, AttributeError, RuntimeError):
            self.send(400, {"error": "That didn't work. Undo, then try again."})
            return
        self.send(200, result)


def launch(folder: Path, port: int = 0, browser: bool = True) -> None:
    creator = Creator(folder, *find_play())
    # A token kept in the address after "#" never leaves the browser.
    with CreatorServer(creator, port) as server:
        url = f"{server.origin}/#{server.launch_token}"
        print(f"Story creator: {url}", flush=True)
        print("Keep this window open while you write. Ctrl+C closes it.", flush=True)
        if browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            creator.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Make and change Nightcap cases.")
    parser.add_argument(
        "--cases",
        type=Path,
        default=ROOT / "nightcap/cases/local",
        help="The folder your cases are kept in",
    )
    parser.add_argument("--port", type=int, default=0, help="Use a set port")
    parser.add_argument(
        "--no-browser", action="store_true", help="Print the address only"
    )
    args = parser.parse_args(argv)
    launch(args.cases, args.port, not args.no_browser)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
