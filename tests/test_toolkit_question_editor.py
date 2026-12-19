import copy
import json
import shutil
import socket
import subprocess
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


def test_idle_socket_does_not_block_page(editor):
    with EditorServer(editor) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with socket.create_connection(server.server_address, timeout=2):
                with urlopen(server.origin, timeout=2) as response:
                    assert response.status == 200
                    assert b"Question editor" in response.read()
        finally:
            server.shutdown()
            thread.join()


def test_browser_serialization_and_selection():
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node is needed to exercise the editor JavaScript")
    page = (
        Path(__file__).resolve().parents[1] / "scripts/question_editor.html"
    ).read_text(encoding="utf-8")
    start = page.index("const conv=q=>")
    end = page.index("async function call", start)
    functions = page[start:end]
    subprocess.run(
        [
            node,
            "-e",
            """
const assert = require("node:assert/strict");
let uid=0, MAX=0, saved=[], cur=[], sel, canUndo, revision, questionError;
const cl=structuredClone, all=()=>{};
"""
            + functions
            + """
const sorting = {kind:"sort", prompt:"Put these in order", options:[
    {id:"z",label:"Last"}, {id:"x",label:"First"},
    {id:"w",label:"Third"}, {id:"y",label:"Second"}
], answer:["x","y","w","z"]};
assert.deepEqual(serial(conv(sorting)),sorting);
const created=serial({k:"sort",p:"New sorting question",a:["One","Two","Three","Four"],r:0});
assert.deepEqual(created.answer,["a","b","c","d"]);
assert.notDeepEqual(created.options.map(o=>o.id),created.answer);
assert.deepEqual(created.answer.map(id=>created.options.find(o=>o.id===id).label),["One","Two","Three","Four"]);
const questions=[sorting,created,{...created,prompt:"Third sorting question"}];
load({questions,max_questions:14,revision:"one"});
sel=cur[2].u;
load({questions,max_questions:14,revision:"two"});
assert.equal(cur.find(q=>q.u===sel).p,"Third sorting question");
""",
        ],
        check=True,
    )
