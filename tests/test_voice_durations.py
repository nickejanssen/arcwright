"""The durations script measures mp3 files and writes them into an arc (AW-414)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts import voice_durations

# MPEG-1 layer III, 128 kbit/s, 44.1 kHz: 417 bytes and 1152 samples a frame.
FRAME = b"\xff\xfb\x90\x00" + bytes(413)


def mp3(frames: int, tag: int = 0) -> bytes:
    size = bytes((tag >> shift) & 0x7F for shift in (21, 14, 7, 0))
    head = b"ID3\x04\x00\x00" + size + bytes(tag) if tag else b""
    return head + FRAME * frames


def test_the_length_of_a_file_is_the_sum_of_its_frames() -> None:
    assert voice_durations.mp3_ms(mp3(100)) == 2613
    assert voice_durations.mp3_ms(mp3(100, tag=300)) == 2613
    with pytest.raises(ValueError):
        voice_durations.mp3_ms(b"<!doctype html>")


ARC = """{
  "rails": {"age_floor": 18},
  "beats": [
    {
      "beat_id": "intro",
      "phases": [
        {
          "advance": "timed",
          "lines": [
            {"text": "a {", "hints": {"scene_id": "x", "voice_ms": 5}},
            {
              "text": "b",
              "hints": {
                "scene_id": "y"
              }
            },
            {"text": "c", "hints": {"scene_id": "z", "voice_ms": 7}}
          ]
        }
      ]
    },
    {"beat_id": "room", "phases": [{"source": "case_briefing", "lines": []}]}
  ]
}
"""


def test_it_writes_authored_lines_and_prints_case_sourced_ones(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    arc = tmp_path / "arc.json"
    arc.write_text(ARC, encoding="utf-8")
    folder = tmp_path / "voice"
    folder.mkdir()
    (folder / "intro-01.mp3").write_bytes(mp3(100))
    (folder / "intro-02.mp3").write_bytes(mp3(200))
    (folder / "room-02.mp3").write_bytes(mp3(100))

    assert voice_durations.main(["--arc", str(arc), str(folder)]) == 0

    written = arc.read_text(encoding="utf-8")
    lines = json.loads(written)["beats"][0]["phases"][0]["lines"]
    # A line with no file loses its old time.
    assert [line["hints"].get("voice_ms") for line in lines] == [2613, 5225, None]
    # Only the voice lines changed: the file keeps its own layout.
    assert '"rails": {"age_floor": 18},' in written
    assert '"briefing_voice_ms": [null, 2613]' in capsys.readouterr().out
    # Running it again changes nothing.
    voice_durations.main(["--arc", str(arc), str(folder)])
    assert arc.read_text(encoding="utf-8") == written


ROOT = Path(__file__).parents[1]


def test_every_committed_recording_has_its_time_in_the_arc() -> None:
    """Replacing a file without measuring it again could cut the line off."""
    arc = json.loads(
        (ROOT / "nightcap" / "agency-race-1a.arc.json").read_text(encoding="utf-8")
    )
    folder = ROOT / "dashboard" / "public" / "assets" / "voice"
    for beat in arc["beats"]:
        files = voice_durations.durations(folder, beat["beat_id"])
        lines = [
            line
            for phase in beat.get("phases") or []
            for line in phase.get("lines", [])
        ]
        for number, ms in files.items():
            assert lines[number - 1]["hints"].get("voice_ms", 0) >= ms, (
                f"{beat['beat_id']} line {number}: run scripts/voice_durations.py"
            )
