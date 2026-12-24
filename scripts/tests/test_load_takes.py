import io
import json
import wave
from pathlib import Path

import pytest

from engine.session.phases import _with_duration, load_arc_definition
from scripts.load_takes import Take, choose, identify, load, publish, tutorial_windows


def test_choices():
    a = Take(Path("a"), "a", False, "finished")
    b = Take(Path("b"), "b", False, "finished")
    c = Take(Path("c"), "c", True, "raw")
    pick = Take(Path("p"), "a", True, "finished")
    assert choose("x", [a, b, c]) == b
    assert choose("x", [b, pick]) == pick
    assert choose("x", [b, pick], "b") == b
    with pytest.raises(ValueError, match="two picks"):
        choose("x", [pick, pick])
    assert identify(Path("lOb-06_A_nico_PICK.wav"), []) == ("LOB-06", "a", True)
    assert identify(Path("H-01-abc_rattled_b.png"), [{"subject_id": "abc"}]) == (
        "H-01-abc-rattled",
        "b",
        False,
    )


def test_copy(tmp_path):
    art = tmp_path / "arcwright-art-inbox"
    art.mkdir()
    source = art / "L-01-a.png"
    source.write_bytes(b"fake")
    audio = tmp_path / "arcwright-audio-inbox"
    for folder in ("video", "voice-original", "voice-finished", "sound-effects"):
        (audio / folder).mkdir(parents=True)
    raw = io.BytesIO()
    with wave.open(raw, "wb") as w:
        w.setparams((1, 1, 8000, 0, "NONE", ""))
        w.writeframes(bytes(800))
    (audio / "voice-original/LOB-06_a_nico.wav").write_bytes(raw.getvalue())
    dest = tmp_path / "out"
    load(tmp_path, dest, [], {})
    data = json.loads((dest / "index.json").read_text())["takes"]
    assert data["LOB-06"]["ms"] == 100
    image = dest / data["L-01"]["file"]
    assert image.read_bytes() == source.read_bytes()
    other = dest / "keep"
    other.touch()
    publish(dest, {}, {})
    assert other.exists() and source.exists() and not image.exists()


def test_refuse_unowned_manifest(tmp_path):
    manifest = tmp_path / "index.json"
    manifest.write_text("{}")
    with pytest.raises(ValueError):
        publish(tmp_path, {}, {})
    assert manifest.read_text() == "{}"


def test_bad_audio_and_long_take(tmp_path, capsys):
    (tmp_path / "arcwright-art-inbox").mkdir()
    audio = tmp_path / "arcwright-audio-inbox"
    for folder in ("video", "voice-original", "voice-finished", "sound-effects"):
        (audio / folder).mkdir(parents=True)
    (audio / "voice-original/LOB-06_a_nico.wav").write_bytes(b"broken")
    with wave.open(str(audio / "voice-finished/HTP-02_a.wav"), "wb") as w:
        w.setparams((1, 1, 8000, 0, "NONE", ""))
        w.writeframes(bytes(80000))
    load(tmp_path, tmp_path / "out", [], {})
    report = capsys.readouterr().out
    assert "broken" in report and "exceeds" in report
    assert not json.loads((tmp_path / "out/index.json").read_text())["takes"]


def test_windows_match_the_engine():
    """The hold the engine gives a shot, less the flushes before the line."""
    arc = load_arc_definition("nightcap-agency-race-1a")
    beat = next(b for b in arc.beats if b.beat_id == "how_to_play")
    windows = tutorial_windows()
    for number, line in enumerate(beat.phases[0].lines, 1):
        flushes = (line.hints.scene_data or {}).get("flushes", 1)
        hold = _with_duration(line).hints.duration_ms
        assert windows[f"HTP-{number:02}"] == hold - (flushes - 1) * 560
