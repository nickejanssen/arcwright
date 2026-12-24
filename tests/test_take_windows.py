from engine.session.phases import _with_duration, load_arc_definition
from scripts.load_takes import tutorial_windows


def test_windows_match_the_engine():
    """The hold the engine gives a shot, less the flushes before the line."""
    arc = load_arc_definition("nightcap-agency-race-1a")
    beat = next(b for b in arc.beats if b.beat_id == "how_to_play")
    windows = tutorial_windows()
    for number, line in enumerate(beat.phases[0].lines, 1):
        flushes = (line.hints.scene_data or {}).get("flushes", 1)
        hold = _with_duration(line).hints.duration_ms
        assert windows[f"HTP-{number:02}"] == hold - (flushes - 1) * 560
