import asyncio
import copy
import json
import re
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from engine.arc.registry import load_arc_definition
from engine.case.authored.loader import parse_authored_case
from engine.case.authored.rules import check_case
from scripts import arcwright, story_creator
from scripts.story_creator import Creator, CreatorServer
from scripts.story_notes import notes_for
from scripts.story_template import build_case

ANSWERS = {
    "title": "The Missing Trophy",
    "happened": "The club trophy vanished during the Friday quiz.",
    "people": ["Ada Penn", "Bo Carver", "Cy Mallory", "Dee Frost"],
    "culprit": 1,
    "how": "Slipped it into the laundry bag and walked out with the towels.",
    "lie": "The trophy was taken through the broken window.",
}
ARC = load_arc_definition("nightcap-agency-race-1a")
BEATS = [beat.beat_id for beat in ARC.beats]


def new_case(**changes):
    return build_case(**{**ANSWERS, **changes})


def check(data):
    return check_case(parse_authored_case(data), beat_order=BEATS)


# --- the new case -----------------------------------------------------------


def test_new_case_passes_every_check_and_holds_the_answers():
    case = new_case()
    result = check(case)
    assert result.passed, result.first_failure
    assert not result.warnings
    text = str(case)
    for words in (ANSWERS["title"], ANSWERS["how"], ANSWERS["lie"], "Cy Mallory"):
        assert words in text
    assert case["solution"][0]["accepted"][0]["value"] == case["cast"][1]["cast_id"]


def test_new_case_passes_with_the_fewest_and_most_people():
    assert check(new_case(people=["A", "B", "C"], culprit=2)).passed
    assert check(new_case(people=list("ABCDEF"), culprit=5)).passed


def test_new_case_has_what_the_screens_draw():
    case = parse_authored_case(new_case())
    assert case.four_card_report
    assert [s.label for s in case.solution] == [
        "Suspect",
        "Motive",
        "Method",
        "Evidence",
    ]
    assert all(s.name and s.plan for s in case.subjects)
    assert all(c.name and c.drawing for c in case.concepts)
    with pytest.raises(ValueError, match="three and six"):
        new_case(people=list("ABCDEFG"))


def test_robots_finish_an_evening_on_a_new_case(tmp_path):
    from scripts.evening_driver import play_evening

    path = tmp_path / "case.json"
    path.write_text(json.dumps(new_case()), encoding="utf-8")
    report = asyncio.run(play_evening(path, ("shares", "gamer"), "solved", 1))
    assert report


# --- plain notes ------------------------------------------------------------


def look_of(case, key):
    return next(o for o in case["opportunities"] if o["opportunity_id"] == key)


def clue_of(case, key):
    return next(c for c in case["concepts"] if c["concept_id"] == key)


def _a1(case):
    case["concepts"] = [c for c in case["concepts"] if c["concept_id"] != "c_left"]


def _a2(case):
    case["essential_truths"][0]["routes"] = [{"concepts": ["c_seen"]}]


def _a3(case):
    for look in case["opportunities"]:
        look["beats"] = ["round_4"]
    previous = "c_lie"
    for n in range(8):
        key = f"c_step{n}"
        case["concepts"].append(
            {"concept_id": key, "label": f"Step {n}", "text": "x", "standing": "true"}
        )
        case["opportunities"].append(
            {
                **look_of(case, "o1"),
                "opportunity_id": f"o_step{n}",
                "requires": [previous],
                "gives": [key],
            }
        )
        previous = key
    for look in case["opportunities"]:
        if "c_seen" in look["gives"] or "c_left" in look["gives"]:
            look["requires"] = [previous]


def _a4(case):
    case["deceptions"] = []


def _a5(case):
    case["concepts"].append(
        {"concept_id": "c_never", "label": "Never", "text": "x", "standing": "true"}
    )
    look_of(case, "o6")["requires"] = ["c_never"]


def _a6(case):
    for person in case["cast"][2:]:
        person["nameable"] = False
    case["brief_page"]["people"] = case["brief_page"]["people"][:2]


def _a7(case):
    case["subjects"][1]["plan"] = dict(case["subjects"][0]["plan"])


def _a8(case):
    case["subjects"][0]["confrontation"] = {
        "openers": ["o1"],
        "shrug": "No idea.",
        "catches": [],
    }


def _a9(case):
    case["opening"].append("c_seen")


def _a10(case):
    case["concepts"].append(
        {"concept_id": "c_gate", "label": "A pass", "text": "x", "standing": "true"}
    )
    look_of(case, "o1")["gives"].append("c_gate")
    look_of(case, "o6")["requires"] = ["c_gate"]


BREAKS = dict(A1=_a1, A2=_a2, A3=_a3, A4=_a4, A5=_a5, A6=_a6, A7=_a7, A8=_a8,
              A9=_a9, A10=_a10)  # fmt: skip
FORBIDDEN = re.compile(
    r"\b[a-z]+_[a-z0-9_]+\b|\bA\d\b|\bp\d\b|\bo\d\b|\bs\d\b|concept|opportunity|"
    r"\bslot\b|subject|deception|beat\b|cast\b|route|\bid\b|json",
    re.IGNORECASE,
)


def words_of(note):
    return f"{note['title']} {note['why']}"


@pytest.mark.parametrize("rule", list(BREAKS))
def test_each_check_gives_a_plain_note(rule):
    case = new_case()
    BREAKS[rule](case)
    broken = {o.rule for o in check(case).outcomes if o.status == "fail"}
    assert rule in broken, broken
    report = notes_for(case, BEATS)
    assert not report["fair"]
    fixes = [n for n in report["notes"] if n["level"] == "fix"]
    assert fixes
    for note in report["notes"]:
        assert not FORBIDDEN.search(words_of(note)), words_of(note)
        assert note["title"] and note["why"]
        assert note["go"]["kind"] in {"person", "place", "clue", "truth", "story"}
    assert not any("can't be explained" in n["title"] for n in fixes), fixes


def test_fair_case_has_no_fixes():
    report = notes_for(new_case(), BEATS)
    assert report["fair"]
    assert [n for n in report["notes"] if n["level"] == "fix"] == []


def test_a_clue_nobody_can_find_is_noted_though_the_check_passes():
    case = new_case()
    case["concepts"].append(
        {"concept_id": "c_lost", "label": "A ticket", "text": "x", "standing": "true"}
    )
    assert check(case).passed
    report = notes_for(case, BEATS)
    [note] = report["notes"]
    assert "Nobody can find “A ticket”" == note["title"]
    assert note["go"] == {"kind": "clue", "id": "c_lost"}


def test_a_half_written_case_gets_a_note_not_a_crash():
    case = new_case()
    del case["concepts"][2]["text"]
    report = notes_for(case, BEATS)
    assert not report["fair"]
    assert report["notes"][0]["go"] == {"kind": "clue", "id": "c_left"}
    assert not FORBIDDEN.search(words_of(report["notes"][0]))


def test_the_story_command_opens_the_creator(capsys):
    with pytest.raises(SystemExit) as stopped:
        arcwright.main(["story", "--help"])
    assert stopped.value.code == 0
    assert "Nightcap cases" in capsys.readouterr().out


# --- the local server ---------------------------------------------------------


@pytest.fixture
def creator(tmp_path):
    played = []

    def play(path, round_number=1):
        played.append((path, round_number))
        return {"tv_url": "http://tv", "phone_url": "http://phone"}

    made = Creator(tmp_path / "local", play=play)
    made.played = played
    return made


def test_new_case_is_saved_listed_and_opened(creator):
    made = creator.new(ANSWERS)
    assert made["title"] == ANSWERS["title"] and made["fair"]
    assert list(creator.folder.glob("*.json"))
    listed = creator.cases()
    assert [c["title"] for c in listed[:1]] == [ANSWERS["title"]]
    assert listed[-1]["example"]
    assert creator.load(made["key"])["case"] == made["case"]


def test_save_keeps_the_old_file_byte_for_byte(creator):
    made = creator.new(ANSWERS)
    path = next(creator.folder.glob("*.json"))
    before = path.read_bytes()
    case = made["case"]
    case["title"] = "Changed"
    saved = creator.save(made["key"], made["revision"], case)
    assert saved["fair"] and not saved["draft"]
    [old] = (creator.folder / "versions").glob("*.json")
    assert old.read_bytes() == before
    assert creator.load(made["key"])["case"]["title"] == "Changed"


def test_a_file_changed_outside_the_page_is_not_overwritten(creator):
    made = creator.new(ANSWERS)
    path = next(creator.folder.glob("*.json"))
    path.write_text(path.read_text(encoding="utf-8") + " ", encoding="utf-8")
    outside = path.read_bytes()
    with pytest.raises(ValueError, match="changed"):
        creator.save(made["key"], made["revision"], made["case"])
    assert path.read_bytes() == outside


def test_an_unfair_save_is_a_draft_that_leaves_the_game_alone(creator):
    made = creator.new(ANSWERS)
    path = next(creator.folder.glob("*.json"))
    good = path.read_bytes()
    case = copy.deepcopy(made["case"])
    case["deceptions"] = []
    saved = creator.save(made["key"], made["revision"], case)
    assert saved["draft"] and not saved["fair"]
    assert path.read_bytes() == good
    with pytest.raises(ValueError):
        creator.play(made["key"], saved["revision"], 1)
    opened = creator.load(made["key"])
    assert opened["draft"] and opened["case"]["deceptions"] == []
    better = {**made["case"], "title": "Better"}
    fixed = creator.save(made["key"], opened["revision"], better)
    assert not fixed["draft"]
    assert not creator.load(made["key"])["draft"]
    kept = [p.read_bytes() for p in (creator.folder / "versions").iterdir()]
    assert good in kept and len(kept) == 2  # the old file and the retired draft


def test_play_starts_the_saved_case_from_a_round(creator):
    made = creator.new(ANSWERS)
    links = creator.play(made["key"], made["revision"], 3)
    assert links == {"tv_url": "http://tv", "phone_url": "http://phone"}
    assert creator.played == [(next(creator.folder.glob("*.json")), 3)]


def test_closing_stops_a_game_only_if_one_was_started(tmp_path):
    stopped = []
    made = Creator(
        tmp_path / "local",
        play=lambda path, n=1: {"tv_url": "t", "phone_url": "p"},
        stop=lambda: stopped.append(True),
    )
    case = made.new(ANSWERS)
    made.close()
    assert stopped == []
    made.play(case["key"], case["revision"], 1)
    made.close()
    made.close()
    assert stopped == [True]


def test_saving_the_example_makes_a_copy(creator):
    example = creator.load("example")
    assert example["fair"]
    saved = creator.save("example", example["revision"], example["case"])
    assert saved["key"] != "example"
    assert list(creator.folder.glob("*.json"))


def test_an_unfair_copy_of_the_example_is_saved_as_a_draft(creator):
    example = creator.load("example")
    case = copy.deepcopy(example["case"])
    for lie in case["deceptions"]:
        lie["exposed_by"] = []
    saved = creator.save("example", example["revision"], case)
    assert saved["draft"] and not saved["fair"]
    assert saved["case"]["deceptions"][0]["exposed_by"] == []
    path = creator.folder / f"{saved['key']}.json"
    playable = json.loads(path.read_text(encoding="utf-8"))
    assert notes_for(playable, creator.beats)["fair"]
    assert playable["case_id"] == saved["case"]["case_id"]


def test_unsaved_work_is_offered_back(creator):
    made = creator.new(ANSWERS)
    case = copy.deepcopy(made["case"])
    case["title"] = "Not saved yet"
    creator.check(made["key"], made["revision"], case)
    assert creator.load(made["key"])["unsaved"]["title"] == "Not saved yet"
    creator.save(made["key"], made["revision"], case)
    assert creator.load(made["key"])["unsaved"] is None


def _retitled(made, title):
    case = copy.deepcopy(made["case"])
    case["title"] = title
    return case


def _change_outside(creator, key):
    path = creator.folder / f"{key}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["title"] = "Changed outside"
    path.write_text(json.dumps(data), encoding="utf-8")


def test_a_refused_save_keeps_the_words_and_offers_them_back(creator):
    made = creator.new(ANSWERS)
    _change_outside(creator, made["key"])
    with pytest.raises(ValueError, match="offered back"):
        creator.save(made["key"], made["revision"], _retitled(made, "Mine"))
    loaded = creator.load(made["key"])
    assert loaded["case"]["title"] == "Changed outside"
    assert loaded["unsaved"]["title"] == "Mine" and loaded["outside"]


def test_a_change_made_while_saving_is_not_written_over(creator, monkeypatch):
    made = creator.new(ANSWERS)
    checked = story_creator.notes_for

    def checked_slowly(*args):
        _change_outside(creator, made["key"])
        return checked(*args)

    monkeypatch.setattr(story_creator, "notes_for", checked_slowly)
    with pytest.raises(ValueError, match="offered back"):
        creator.save(made["key"], made["revision"], _retitled(made, "Mine"))
    monkeypatch.undo()
    loaded = creator.load(made["key"])
    assert loaded["case"]["title"] == "Changed outside"
    assert loaded["unsaved"]["title"] == "Mine"


def test_a_case_that_leaves_out_optional_lists_opens_with_them(creator):
    made = creator.new(ANSWERS)
    path = creator.folder / f"{made['key']}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for item in data["opportunities"]:
        item.pop("requires", None), item.pop("excludes", None)
    for member in data["cast"]:
        member.pop("knows", None)
    path.write_text(json.dumps(data), encoding="utf-8")
    loaded = creator.load(made["key"])
    assert loaded["fair"]
    assert all(
        {"requires", "excludes"} <= set(o) for o in loaded["case"]["opportunities"]
    )
    assert all("knows" in member for member in loaded["case"]["cast"])
    creator.check(made["key"], loaded["revision"], loaded["case"])
    assert creator.load(made["key"])["unsaved"] is None


def test_unsaved_words_survive_a_change_from_outside(creator):
    made = creator.new(ANSWERS)
    creator.check(made["key"], made["revision"], _retitled(made, "Mine"))
    _change_outside(creator, made["key"])
    assert creator.load(made["key"])["unsaved"]["title"] == "Mine"


def test_offered_words_are_copied_before_they_can_be_replaced(creator):
    made = creator.new(ANSWERS)
    creator.check(made["key"], made["revision"], _retitled(made, "First words"))
    assert not creator.load(made["key"])["outside"]
    creator.check(made["key"], made["revision"], _retitled(made, "Second words"))
    creator.save(made["key"], made["revision"], _retitled(made, "Second words"))
    copies = (creator.folder / "versions").glob("*.unsaved.*.json")
    titles = [json.loads(p.read_text(encoding="utf-8"))["title"] for p in copies]
    assert "First words" in titles


def test_a_new_case_never_takes_over_leftover_words(creator):
    made = creator.new(ANSWERS)
    creator.check(made["key"], made["revision"], _retitled(made, "Mine"))
    (creator.folder / f"{made['key']}.json").unlink()
    again = creator.new(ANSWERS)
    assert again["key"] != made["key"] and again["unsaved"] is None


@pytest.mark.parametrize("then", ["save", "undo"])
def test_nothing_is_offered_when_nothing_was_unsaved(creator, then):
    made = creator.new(ANSWERS)
    case = _retitled(made, "Mine")
    creator.check(made["key"], made["revision"], case)
    if then == "save":
        creator.save(made["key"], made["revision"], case)
    else:
        creator.check(made["key"], made["revision"], made["case"])
    _change_outside(creator, made["key"])
    assert creator.load(made["key"])["unsaved"] is None


@pytest.fixture
def server(creator):
    with CreatorServer(creator) as running:
        thread = Thread(target=running.serve_forever, daemon=True)
        thread.start()
        yield running
        running.shutdown()


def call(server, path, body, token, host=None, origin=None):
    headers = {
        "Authorization": f"Bearer {token}",
        "Origin": origin or server.origin,
        "Content-Type": "application/json",
    }
    if host:
        headers["Host"] = host
    request = Request(server.origin + path, json.dumps(body).encode(), headers)
    try:
        with urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read())
    except HTTPError as error:
        return error.code, json.loads(error.read())


def test_wrong_token_host_and_origin_are_refused(server):
    assert call(server, "/open", {}, "wrong")[0] == 403
    assert call(server, "/cases", {}, "")[0] == 403
    launch = server.launch_token
    assert call(server, "/open", {}, launch, host="evil.example")[0] == 403
    assert call(server, "/open", {}, launch, origin="http://evil.example")[0] == 403
    status, opened = call(server, "/open", {}, launch)
    assert status == 200 and opened["play"] and len(opened["rounds"]) == 4
    assert call(server, "/open", {}, launch)[0] == 403
    status, listed = call(server, "/cases", {}, opened["token"])
    assert status == 200 and listed["cases"]
    status, made = call(server, "/new", {"answers": ANSWERS}, opened["token"])
    assert status == 200 and made["fair"]
    with pytest.raises(HTTPError) as refused:
        urlopen(Request(server.origin + "/", headers={"Host": "evil"}), timeout=10)
    assert refused.value.code == 403
    with urlopen(server.origin + "/", timeout=10) as page:
        assert b"Story creator" in page.read()
