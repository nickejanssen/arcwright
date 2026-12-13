"""Measure recorded voice lines and record how long each lasts (AW-414).

    python scripts/voice_durations.py --arc ARC.json FOLDER

FOLDER holds one file per narrated line, ``<beat_id>-NN.mp3``, numbered from 1.
For a beat whose lines are written in the arc, each line's ``voice_ms`` is set
from its file and removed when there is none. For a beat whose lines come from
the case file, the ``briefing_voice_ms`` list to paste there is printed; no case
text is read or shown. Run it again whenever a recording is replaced.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from math import ceil
from pathlib import Path

_BITRATES_V1 = (32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320)
_BITRATES_V2 = (8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160)
_SAMPLE_RATES = {3: (44100, 48000, 32000), 2: (22050, 24000, 16000)}
_SAMPLE_RATES[0] = (11025, 12000, 8000)


def mp3_ms(data: bytes) -> int:
    """The playing time of an MPEG layer III file, frame by frame, so a file of
    changing bit rate is measured right."""
    at = 0
    if data[:3] == b"ID3" and len(data) >= 10:
        size = 0
        for byte in data[6:10]:
            size = (size << 7) | (byte & 0x7F)
        at = 10 + size
    seconds = 0.0
    while at + 4 <= len(data):
        head = int.from_bytes(data[at : at + 4], "big")
        version = (head >> 19) & 3
        bitrate = (head >> 12) & 15
        rate = (head >> 10) & 3
        layer_three = (head >> 17) & 3 == 1
        if head >> 21 != 0x7FF or version == 1 or not layer_three:
            at += 1
            continue
        if bitrate in (0, 15) or rate == 3:
            at += 1
            continue
        hertz = _SAMPLE_RATES[version][rate]
        table = _BITRATES_V1 if version == 3 else _BITRATES_V2
        samples = 1152 if version == 3 else 576
        seconds += samples / hertz
        padding = (head >> 9) & 1
        at += samples // 8 * table[bitrate - 1] * 1000 // hertz + padding
    if seconds == 0:
        raise ValueError("not an mp3 file")
    return ceil(seconds * 1000)


def durations(folder: Path, beat_id: str) -> dict[int, int]:
    """Line number to milliseconds, for the files of one beat."""
    name = re.compile(rf"{re.escape(beat_id)}-(\d+)\.mp3")
    found = {}
    for path in sorted(folder.iterdir()):
        match = name.fullmatch(path.name)
        if match:
            found[int(match[1])] = mp3_ms(path.read_bytes())
    return found


def _end_of_object(text: str, opening: int) -> int:
    """Where the JSON object that starts at ``opening`` closes."""
    depth = 0
    for match in re.finditer(r'"(?:\\.|[^"\\])*"|[{}]', text[opening:]):
        if match[0] == "{":
            depth += 1
        elif match[0] == "}":
            depth -= 1
            if depth == 0:
                return opening + match.start()
    raise ValueError("unbalanced JSON")


def set_voice(text: str, beat_id: str, times: dict[int, int]) -> str:
    """The arc's text with the ``voice_ms`` of one beat's lines set. Edited in
    place, so the rest of the file keeps its layout."""
    start = re.search(rf'"beat_id"\s*:\s*{re.escape(json.dumps(beat_id))}', text)
    assert start is not None
    at = start.end()
    arc = json.loads(text)
    (beat,) = [b for b in arc["beats"] if b["beat_id"] == beat_id]
    number = 0
    for phase in beat["phases"]:
        for line in phase.get("lines") or []:
            number += 1
            hints = line.get("hints")
            if hints is None:
                raise ValueError(f"{beat_id} line {number} has no hints")
            found = re.compile(r'"hints"\s*:\s*\{').search(text, at)
            assert found is not None
            opening = found.end() - 1
            closing = _end_of_object(text, opening)
            body = re.sub(
                r'\s*"voice_ms"\s*:\s*\d+\s*,?', "", text[opening + 1 : closing]
            )
            body = re.sub(r",(\s*)$", r"\1", body)
            lead = re.match(r"\s*", body)[0]
            rest = body[len(lead) :]
            multiline = "\n" in lead
            if number in times:
                entry = f'"voice_ms": {times[number]}'
                joint = ("," + (lead if multiline else " ")) if rest else ""
                body = f"{lead if multiline else ''}{entry}{joint}{rest}"
            elif not multiline:
                body = rest
            text = text[: opening + 1] + body + text[closing:]
            at = opening + len(body)
    json.loads(text)
    return text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--arc", type=Path, required=True)
    args = parser.parse_args(argv)
    text = args.arc.read_bytes().decode("utf-8")
    new = text
    for beat in json.loads(text)["beats"]:
        beat_id = beat["beat_id"]
        times = durations(args.folder, beat_id)
        if not times:
            continue
        phases = beat.get("phases") or []
        if any(phase.get("source") == "case_briefing" for phase in phases):
            listed = [times.get(n) for n in range(1, max(times) + 1)]
            print(f'"briefing_voice_ms": {json.dumps(listed)}')
        else:
            new = set_voice(new, beat_id, times)
            print(f"{beat_id}: {len(times)} lines in {args.arc.name}")
    if new != text:
        args.arc.write_bytes(new.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
