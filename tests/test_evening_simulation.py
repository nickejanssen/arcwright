"""The robot evening report (AW-449): it finishes, says it is simulated, catches a
planted leak and keeps a private case out of the report."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from engine.events.models import AudienceTarget
from engine.session import choices, phases
from scripts import evening_driver as driver
from scripts import evening_simulation as simulation


@pytest.fixture()
def one_evening(monkeypatch: pytest.MonkeyPatch):
    """Cut the matrix to one two-player evening, run in this process."""

    def use(mode: str = "solved", table: tuple[str, ...] = ("shares", "hides")):
        monkeypatch.setattr(
            simulation, "plan", lambda _tables, _repeats: [(table, mode, 1)]
        )
        return ["--workers", "1", "--json"]

    return use


def report(capsys: pytest.CaptureFixture[str]) -> dict:
    return json.loads(capsys.readouterr().out)


def test_a_solved_evening_finishes_and_is_marked_simulated(one_evening, capsys):
    assert simulation.main(one_evening()) == 0
    result = report(capsys)
    assert result["simulated"] is True and result["counts_as_playtest"] is False
    assert result["leaks"] == {} and result["failed"] == 0
    (evening,) = result["results"]
    assert evening["ending"] == "solved" and len(evening["winners"]) == 1
    shares, hides = evening["seats"]
    assert shares["looks_shared"] > 0 and hides["looks_shared"] == 0
    assert evening["seconds_fixed_clocks"] < evening["seconds_all_clocks"]


def test_a_private_message_sent_to_the_screen_fails_the_run(
    one_evening, capsys, monkeypatch: pytest.MonkeyPatch
):
    real = choices.content_event

    def misrouted(*args, **kwargs):
        if kwargs.get("audience") is AudienceTarget.specific_player:
            kwargs.pop("target_player_id", None)
            kwargs["audience"] = AudienceTarget.shared_display
        return real(*args, **kwargs)

    monkeypatch.setattr(choices, "content_event", misrouted)
    assert simulation.main(one_evening()) == 1
    assert any(
        what.startswith("the shared screen saw") for what in report(capsys)["leaks"]
    )


def test_a_clue_on_the_shared_screen_fails_the_run(
    one_evening, capsys, monkeypatch: pytest.MonkeyPatch
):
    real = driver.room_view

    async def leaky(db, session_id, now):
        view = await real(db, session_id, now)
        first = (await phases.human_player_ids(db, session_id))[0]
        try:
            held = await choices.read_holdings(db, session_id, first)
        except phases.RoundError:
            return view
        return replace(view, lines=(*view.lines, {"text": held[0].text}))

    monkeypatch.setattr(driver, "room_view", leaky)
    assert simulation.main(one_evening()) == 1
    assert any("room_view" in what for what in report(capsys)["leaks"])


def test_a_private_case_report_holds_no_name_or_clue(one_evening, capsys, tmp_path):
    case_path = driver.invented_case(tmp_path)
    arguments = one_evening("unsolved")[:-1]  # the readable report
    assert simulation.main([*arguments, "--private-case", str(case_path)]) == 0
    text = capsys.readouterr().out
    assert "SIMULATED, NOT A PLAYTEST" in text and "private (seats" in text
    case = json.loads(case_path.read_text(encoding="utf-8"))
    private = [member["display_name"] for member in case["cast"]]
    private += [c[key] for c in case["concepts"] for key in ("label", "text")]
    private += [o[key] for o in case["opportunities"] for key in ("label", "content")]
    private += [s["label"] for s in case["subjects"]]
    private += [case["title"], *case["closing"]]
    assert [value for value in private if value in text] == []


def test_the_longest_wait_adds_fixed_clocks_only():
    segments = [
        driver.Segment("round_1", "scene", 8, True),
        driver.Segment("round_1", "choices", 300, False),
        driver.Segment("round_1", "bridge", 10, True),
        driver.Segment("round_2", "choices", 300, False, {1}),
        driver.Segment("round_2", "bridge", 10, True),
    ]
    assert driver.longest_wait(segments, 1) == (18, "round_1 scene to round_1 bridge")
    assert driver.longest_wait(segments, 2)[0] == 28


def test_the_default_matrix_covers_every_count_type_and_kind():
    jobs = simulation.plan(simulation.TABLES, 1)
    for mode in ("solved", "unsolved"):
        assert {len(table) for table, m, _ in jobs if m == mode} == {2, 3, 4}
    assert {kind for table, _, _ in jobs for kind in table} == set(driver.TYPES)
    assert all(
        set(table) & set(driver.DETECTIVES)
        for table, mode, _ in jobs
        if mode == "solved"
    )
