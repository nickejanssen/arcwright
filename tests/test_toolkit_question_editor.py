import copy
import json
import shutil
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from scripts import toolkit_authoring as authoring
from scripts.toolkit_question_editor import EditorServer, QuestionEditor


@pytest.fixture
def editor(tmp_path):
    root = tmp_path / "checkout"
    package = root / "example" / "battle-of-wits"
    fixture = (
        Path(__file__).resolve().parents[1]
        / "engine/tests/fixtures/mini_games/battle-of-wits"
    )
    shutil.copytree(fixture, package)
    return QuestionEditor(root, package, tmp_path / "draft.json")


def test_apply_undo_restores_bytes_and_preserves_both_kinds(editor):
    before = {
        p.relative_to(editor.package): p.read_bytes()
        for p in authoring.package_files(editor.package)
    }
    initial = editor.snapshot()
    assert initial["max_questions"] == 15
    questions = copy.deepcopy(initial["questions"])
    questions[0]["prompt"] = "How many cups are on the tables?"
    questions.reverse()
    preview = editor.review(questions, initial["revision"])
    assert editor.snapshot() == initial
    assert editor.apply(preview["preview_id"])["questions"] == questions
    assert (
        editor.undo(editor.snapshot()["revision"])["questions"] == initial["questions"]
    )
    assert {
        p.relative_to(editor.package): p.read_bytes()
        for p in authoring.package_files(editor.package)
    } == before


def test_refused_edit_changes_nothing(editor):
    before = authoring.fingerprint(editor.package)
    questions = copy.deepcopy(editor.snapshot()["questions"])
    questions[0]["answer"] = ["missing"]
    with pytest.raises(ValueError):
        editor.review(questions, editor.snapshot()["revision"])
    assert authoring.fingerprint(editor.package) == before
    assert editor.preview_id is None


def test_stale_file_refused_after_review(editor):
    preview = editor.review(
        editor.snapshot()["questions"], editor.snapshot()["revision"]
    )
    manifest = editor.package / "manifest.json"
    manifest.write_bytes(manifest.read_bytes() + b"\n")
    changed = authoring.fingerprint(editor.package)
    with pytest.raises(ValueError, match="changed outside"):
        editor.apply(preview["preview_id"])
    assert authoring.fingerprint(editor.package) == changed


def test_http_requires_origin_and_one_time_token(editor):
    with EditorServer(editor) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:

            def post(path, token="", origin=server.origin):
                return json.load(
                    urlopen(
                        Request(
                            server.origin + path,
                            data=b"{}",
                            headers={
                                "Origin": origin,
                                "Authorization": "Bearer " + token,
                                "Content-Type": "application/json",
                            },
                        ),
                        timeout=5,
                    )
                )

            with pytest.raises(HTTPError) as error:
                post("/state")
            assert error.value.code == 403
            token = server.launch_token
            with pytest.raises(HTTPError) as error:
                post("/open", token, "http://untrusted.example")
            assert error.value.code == 403
            session = post("/open", token)["token"]
            with pytest.raises(HTTPError) as error:
                post("/open", token)
            assert error.value.code == 403
            assert post("/state", session)["max_questions"] == 15
            with pytest.raises(HTTPError) as error:
                post("/state", session, "http://untrusted.example")
            assert error.value.code == 403
        finally:
            server.shutdown()
            thread.join()


def test_stale_tab_refused(editor):
    initial = editor.snapshot()
    questions = copy.deepcopy(initial["questions"])
    questions[0]["prompt"] = "Which number is four?"
    preview = editor.review(questions, initial["revision"])
    editor.apply(preview["preview_id"])
    with pytest.raises(ValueError, match="Another editor tab"):
        editor.review(initial["questions"], initial["revision"])
    with pytest.raises(ValueError, match="Another editor tab"):
        editor.undo(initial["revision"])


def test_duplicate_answers_refused(editor):
    initial = editor.snapshot()
    questions = copy.deepcopy(initial["questions"])
    questions[0]["options"][1]["label"] = questions[0]["options"][0]["label"]
    with pytest.raises(ValueError, match="two answers are the same"):
        editor.review(questions, initial["revision"])
    assert editor.snapshot() == initial
