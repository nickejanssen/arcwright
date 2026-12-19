"""Local, token-protected browser front end for toolkit question authoring."""

from __future__ import annotations

import argparse
import json
import secrets
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from typing import Any

from scripts import toolkit_authoring as authoring
from scripts import toolkit_command as toolkit


class QuestionEditor:
    def __init__(self, root: Path, package: Path, draft: Path):
        self.root = root
        self.package = package
        self.draft = draft
        self.preview_id = None
        self.undo_id = None
        self.load()

    def load(self) -> dict:
        baseline = authoring.fingerprint(self.package)
        manifest = authoring.read_object(self.package / "manifest.json")
        definition_path = authoring.safe_path(
            self.package / manifest["definition_path"]
        )
        if not definition_path.is_relative_to(self.package):
            raise ValueError("The definition must stay inside the selected package.")
        definition = authoring.read_object(definition_path)
        if definition["mechanic_type"] != "battle-of-wits":
            raise ValueError("The question editor supports Battle of Wits only.")
        if manifest["lifecycle"] != "draft":
            raise ValueError(
                "This version is locked. Use new-version to make an editable draft."
            )
        reference = definition["authored_content"]["server_content_path"]
        content_path = authoring.safe_path(self.package / reference)
        if not content_path.is_relative_to(self.package / "server"):
            raise ValueError("Question content must stay in the package server folder.")
        self.content = authoring.read_object(content_path)
        self.maximum = definition["rules"]["max_questions"]
        if authoring.fingerprint(self.package) != baseline:
            raise ValueError("The package changed while loading. Reopen the editor.")
        self.baseline = baseline
        return self.snapshot()

    def snapshot(self) -> dict:
        return {
            "questions": self.content["questions"],
            "revision": self.baseline,
            "max_questions": self.maximum,
            "can_undo": self.undo_id is not None,
        }

    def check_baseline(self) -> None:
        if authoring.fingerprint(self.package) != self.baseline:
            raise ValueError(
                "The package changed outside this page. Reopen the editor before saving."
            )

    def edit(self, apply: str | None = None) -> dict:
        self.check_baseline()
        options = argparse.Namespace(
            verb="edit",
            version=None,
            to=None,
            set=[],
            content=self.draft,
            title=None,
            source=None,
            licence=None,
            file=None,
            apply=apply,
        )
        result = authoring.change(self.package, options, root=self.root)
        if not apply:
            self.check_baseline()
        return result

    def review(self, questions: list, revision: str) -> dict:
        if revision != self.baseline:
            raise ValueError(
                "Another editor tab saved changes. Reload before saving your edits."
            )
        self.preview_id = None
        self.check_baseline()
        # Keep other authored content, including any future metadata.
        authoring.write_json(self.draft, {**self.content, "questions": questions})
        result = self.edit()
        self.preview_id = result["preview_id"]
        return {"preview_id": self.preview_id}

    def apply(self, preview_id: str) -> dict:
        if not self.preview_id or preview_id != self.preview_id:
            raise ValueError("Review the changes again before applying them.")
        result = self.edit(preview_id)
        if not result["applied"]:
            raise ValueError("The package changed. Reopen the editor before saving.")
        self.preview_id = None
        previous = self.baseline
        self.load()
        self.undo_id = None
        try:
            self.undo_id = self.package_undo_preview(expected_before=previous)
        except (ValueError, OSError):
            # The save succeeded, but another toolkit operation replaced its receipt.
            pass
        return self.snapshot()

    def package_undo_preview(self, expected_before: str | None = None) -> str:
        receipt = toolkit.safe_location(self.root / toolkit.STATE / "undo.json")
        saved = toolkit.load_catalog(receipt)
        if (
            saved.get("kind") != "package"
            or toolkit.package_location(self.root, saved) != self.package
            or (expected_before is not None and saved["before"] != expected_before)
        ):
            raise ValueError("The last toolkit change belongs to another package.")
        return toolkit.undo_package(self.root, receipt.parent, saved, None)[
            "preview_id"
        ]

    def undo(self, revision: str) -> dict:
        if revision != self.baseline:
            raise ValueError("Another editor tab saved changes. Reload before undoing.")
        self.check_baseline()
        if not self.undo_id or self.package_undo_preview() != self.undo_id:
            raise ValueError(
                "The last toolkit change has changed. No undo was applied."
            )
        result = toolkit.undo(self.root, self.undo_id)
        if not result.get("applied"):
            raise ValueError(
                "The last toolkit change has changed. No undo was applied."
            )
        self.undo_id = self.preview_id = None
        return self.load()


class EditorServer(ThreadingHTTPServer):
    daemon_threads = False

    def __init__(self, editor: QuestionEditor):
        super().__init__(("127.0.0.1", 0), EditorHandler)
        self.editor = editor
        self.editor_lock = Lock()
        self.launch_token = secrets.token_urlsafe(32)
        self.session_token = secrets.token_urlsafe(32)
        self.origin = f"http://127.0.0.1:{self.server_port}"


class EditorHandler(BaseHTTPRequestHandler):
    server: EditorServer
    timeout = 5

    def log_message(self, *_args: Any) -> None:
        # Never log tokens or author content.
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
            "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; font-src 'self'; frame-ancestors 'none'; base-uri 'none'",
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
            font = (
                Path(__file__).resolve().parents[1]
                / "dashboard/third_party/fonts/Cinzel.ttf"
            )
            self.send(200, font.read_bytes(), "font/ttf")
            return
        page = Path(__file__).with_name("question_editor.html").read_bytes()
        self.send(200, page, "text/html; charset=utf-8")

    def do_POST(self) -> None:
        # Drain the bounded request before replying, including refused requests.
        # Windows can reset a connection with unread request bytes.
        self.connection.settimeout(5)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 2_000_000:
                raise ValueError("Invalid request size.")
            body = self.rfile.read(length)
        except (ValueError, OSError) as exc:
            self.send(400, {"error": str(exc)})
            return
        if not self.trusted_host() or self.headers.get("Origin") != self.server.origin:
            self.send(403, {"error": "Request refused."})
            return
        # Browser preconnections must not block other requests, but mutations and
        # consuming the launch token must remain serialized.
        with self.server.editor_lock:
            self.handle_editor_request(body)

    def handle_editor_request(self, body: bytes) -> None:
        token = self.headers.get("Authorization", "").removeprefix("Bearer ")
        if not token.isascii():
            self.send(403, {"error": "Request refused."})
            return
        if (
            self.path == "/open"
            and self.server.launch_token
            and secrets.compare_digest(token, self.server.launch_token)
        ):
            self.server.launch_token = ""
            self.send(
                200,
                {"token": self.server.session_token, **self.server.editor.snapshot()},
            )
            return
        if not secrets.compare_digest(token, self.server.session_token):
            self.send(403, {"error": "Open the editor using its launch command."})
            return
        try:
            data = json.loads(body)
            editor = self.server.editor
            if self.path == "/state":
                editor.check_baseline()
                result = editor.snapshot()
            elif self.path == "/review":
                result = editor.review(data["questions"], data["revision"])
            elif self.path == "/apply":
                result = editor.apply(data["preview_id"])
            elif self.path == "/undo":
                result = editor.undo(data["revision"])
            else:
                self.send(404, {"error": "Unknown editor action."})
                return
        except (ValueError, OSError, KeyError, TypeError) as exc:
            self.send(400, {"error": str(exc)})
            return
        self.send(200, result)


def launch(root: Path, package: Path) -> dict:
    with TemporaryDirectory(prefix="arcwright-question-editor-") as temporary:
        editor = QuestionEditor(root, package, Path(temporary) / "questions.json")
        with EditorServer(editor) as server:
            url = f"{server.origin}/#{server.launch_token}"
            print(f"Question editor: {url}", flush=True)
            webbrowser.open(url)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    return {"message": "Question editor stopped."}
