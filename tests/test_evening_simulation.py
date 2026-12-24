"""The robot evening report (AW-449): it finishes, says it is simulated, catches a
planted leak and keeps a private case out of the report."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from engine.events.bus import SessionEventBus
from engine.events.models import AudienceTarget
from engine.mini_games.runtime import MiniGameRuntime
from engine.session import choices, closing, commit_phase, phases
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


def test_a_clue_slipped_into_holdings_fails_the_run(
    one_evening, capsys, monkeypatch: pytest.MonkeyPatch, tmp_path
):
    case = json.loads(driver.invented_case(tmp_path).read_text(encoding="utf-8"))
    real = choices.read_holdings

    async def everything(db, session_id, participant_id):
        held = await real(db, session_id, participant_id)
        have = {item.concept_id for item in held}
        return held + [
            replace(held[0], concept_id=c["concept_id"], text=c["text"])
            for c in case["concepts"]
            if c["concept_id"] not in have
        ]

    monkeypatch.setattr(choices, "read_holdings", everything)
    assert simulation.main(one_evening()) == 1
    assert any("never found in holdings" in what for what in report(capsys)["leaks"])


def _screen_after_filing(monkeypatch: pytest.MonkeyPatch, extra) -> None:
    """Add ``extra(db, session_id, players, entry)`` to the shared screen once
    filing is over, which is where the old check stopped looking."""
    real = driver.room_view

    async def leaky(db, session_id, now):
        view = await real(db, session_id, now)
        players = sorted(await phases.human_player_ids(db, session_id), key=str)
        entry = await commit_phase.latest_entry(db, session_id)
        state = await phases.current_phase(db, session_id)
        after = state is not None and state.beat_id in (
            "resolution",
            "verdict",
            "closing",
        )
        if entry is None or not after:
            return view
        line = await extra(db, session_id, players, entry)
        return replace(view, lines=(*view.lines, line)) if line else view

    monkeypatch.setattr(driver, "room_view", leaky)


def test_a_theory_on_the_screen_after_filing_fails_a_solved_run(
    one_evening, capsys, monkeypatch: pytest.MonkeyPatch
):
    async def theory(db, session_id, players, entry):
        filed = await commit_phase.theory_of(db, session_id, players[0], entry)
        if filed.state != "locked":
            return None
        held = await choices.read_holdings(db, session_id, players[0])
        return {"theory": {"answers": filed.answers}, "text": held[0].text}

    _screen_after_filing(monkeypatch, theory)
    assert simulation.main(one_evening()) == 1
    leaks = report(capsys)["leaks"]
    assert any("'theory' field" in what for what in leaks)
    assert any("private text" in what for what in leaks)


@pytest.mark.parametrize("field", ["correct_count", "right"])
def test_a_sealed_score_sent_only_as_an_event_fails_the_run(
    one_evening, capsys, monkeypatch: pytest.MonkeyPatch, field
):
    real = closing._public_result

    def scored(case, result, sealed):
        return {**real(case, result, sealed), "marks": [{field: 0}]}

    monkeypatch.setattr(closing, "_public_result", scored)
    assert simulation.main(one_evening("unsolved")) == 1
    assert any("sealed score in event" in what for what in report(capsys)["leaks"])


def test_a_clue_in_a_mini_game_event_fails_the_run(
    one_evening, capsys, monkeypatch: pytest.MonkeyPatch
):
    """The runtime publishes on its own bus. A clue only that bus carries, to
    the shared screen, has to be seen."""
    found: list[str] = []
    real_choose, real_publish = choices.choose, MiniGameRuntime._publish

    async def choose(*args, **kwargs):
        result = await real_choose(*args, **kwargs)
        found.append(result.content)
        return result

    async def leaky(self, run, **event):
        # The engine's own tick publishes through a different kind of bus, which
        # the report already recorded. Plant only on the robot's.
        ours = isinstance(self._bus, SessionEventBus)
        public = event["target_audience"] is not AudienceTarget.specific_player
        if ours and public and found:
            event["payload"] = {**event["payload"], "hint": found[0]}
        await real_publish(self, run, **event)

    monkeypatch.setattr(choices, "choose", choose)
    monkeypatch.setattr(MiniGameRuntime, "_publish", leaky)
    assert simulation.main(one_evening()) == 1
    assert any("event mini_game" in what for what in report(capsys)["leaks"])


@pytest.mark.parametrize(
    ("seats", "hidden", "shared", "expected"),
    [
        (8, 7, 8, "No clear difference"),
        (8, 8, 6, "Hiding beat sharing"),
        (100, 90, 88, "No clear difference"),
        (100, 70, 90, "Sharing beat hiding"),
    ],
)
def test_the_hoarding_margin_scales_with_the_seats(seats, hidden, shared, expected):
    verdict = simulation._verdict(
        {"seats": seats, "solved": hidden}, {"seats": seats, "solved": shared}
    )
    assert verdict.startswith(expected)


def test_a_wrong_theory_sent_to_a_phone_by_event_fails_the_run(
    one_evening, capsys, monkeypatch: pytest.MonkeyPatch
):
    """Only public IDs, so no private string gives it away."""
    real = commit_phase._tell_owner

    async def altered(publish, session_id, player, now, event_type, payload):
        if event_type == commit_phase.DRAFT_SAVED_EVENT:
            first = next(iter(payload["answers"]))
            payload = {
                **payload,
                "answers": {**payload["answers"], first: "somebody-elses"},
            }
        await real(publish, session_id, player, now, event_type, payload)

    monkeypatch.setattr(commit_phase, "_tell_owner", altered)
    assert simulation.main(one_evening()) == 1
    assert any(
        "not theirs in event theory_draft_saved" in what
        for what in report(capsys)["leaks"]
    )


def test_a_score_only_in_one_phones_closing_view_fails_the_run(
    one_evening, capsys, monkeypatch: pytest.MonkeyPatch
):
    """The shared closing view stays clean; only the player's own one leaks."""
    real = closing.closing_view

    async def leaky(db, session_id, participant_id=None):
        view = await real(db, session_id, participant_id)
        if participant_id is None or view.private is None:
            return view
        return replace(view, private={**view.private, "right": True})

    monkeypatch.setattr(closing, "closing_view", leaky)
    assert simulation.main(one_evening("unsolved")) == 1
    assert any(
        "sealed score in own closing view" in what for what in report(capsys)["leaks"]
    )
