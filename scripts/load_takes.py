"""Load local Nightcap takes. No case text or original names in public URLs."""

import argparse
import hashlib
import io
import json
import re
import tempfile
import wave
from dataclasses import dataclass
from math import ceil
from pathlib import Path

if __package__:
    from .voice_durations import mp3_ms
else:
    from voice_durations import mp3_ms

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "dashboard/public/assets/local-case/takes"
DESKTOP = Path.home() / "OneDrive/Desktop"
MOMENTS = {
    "L-01": "lobby",
    "T-09": "shot 6",
    "T-10": "shot 2",
    "T-11": "shot 24",
    "V-02": "game titles",
    "V-03": "Truth bookends",
    "E-01": "escape",
    "R-01": "round 4",
    "VID-01": "escape",
    "VID-02": "lobby",
    "VID-03": "game titles",
    "VID-04": "held: cold open",
    "LOB-06": "lobby test",
    "OPEN-01": "held: cold open",
    "SNF-03": "held: floor signal",
    "S-34": "held: phone",
    "S-48": "held: pickup",
    **{f"HTP-{i:02}": f"shot {i}" for i in range(1, 25)},
    **{
        f"V-01-{m}": "Vesper"
        for m in ("smug", "weary", "delighted", "menacing", "impressed", "countingdown")
    },
}
OPTIONAL = {"I-01", "E-02", "E-03", "G-02"}
HELD = {
    "RND-14",
    "LCX-02",
    *(f"BOW-{i:02}" for i in (7, 28, 29, 30, 34)),
    *(f"END-{i}" for i in range(18, 22)),
}
TYPES = {
    "picture": {".jpg", ".jpeg", ".png", ".webp"},
    "video": {".mp4", ".webm"},
    "finished": {".mp3", ".wav"},
    "raw": {".mp3", ".wav"},
    "effect": {".mp3", ".wav"},
}


@dataclass(frozen=True)
class Take:
    path: Path
    letter: str
    pick: bool
    kind: str


def choose(code, takes, override=None):
    best = [t for t in takes if t.kind != "raw"] or takes
    picks = [t for t in best if t.pick]
    if len(picks) > 1:
        raise ValueError(f"{code}: two picks. Leave one _pick.")
    letter = override or max(t.letter for t in best)
    found = (picks if not override else []) or [t for t in best if t.letter == letter]
    if len(found) != 1:
        raise ValueError(f"{code}: missing or ambiguous take {letter}")
    return found[0]


def compact(s):
    return re.sub(r"[\W_]", "", s.casefold())


def identify(path, people):
    match = re.fullmatch(r"([a-z]+-\d\d)[_-](.+)", path.stem, re.I)
    if not match:
        return None
    code, suffix = match.groups()
    code = code.upper()
    parts = re.split("[-_]", suffix.lower())
    letters = [s for s in parts if re.fullmatch("[a-z]", s)]
    if code == "H-01" and len(letters) > 1 and parts[0] in letters:
        letters = [parts[0]]
    if len(letters) != 1:
        return None
    parts.remove(letters[0])
    detail = compact("".join(s for s in parts if s != "pick"))
    if code == "V-01":
        code += "-" + detail
    if code == "H-01":
        mood = "rattled" if "rattled" in detail else "calm"
        person = detail.replace(mood, "")
        ids = {
            p["subject_id"]
            for p in people
            if person
            and any(
                compact(p.get(k) or "") == person
                for k in ("subject_id", "label", "name")
            )
        }
        if len(ids) != 1:
            return None
        code += f"-{ids.pop()}-{mood}"
    return code, letters[0], "pick" in parts


def duration(data, ext):
    if ext == ".mp3":
        return mp3_ms(data)
    with wave.open(io.BytesIO(data)) as f:
        if not f.getframerate():
            raise ValueError("invalid sample rate")
        frames = f.getnframes()
        if len(f.readframes(frames)) != frames * f.getsampwidth() * f.getnchannels():
            raise ValueError("truncated WAV")
        return (frames * 1000 + f.getframerate() - 1) // f.getframerate()


def publish(dest, entries, blobs):
    dest.mkdir(parents=True, exist_ok=True)
    manifest = dest / "index.json"
    old = json.loads(manifest.read_text()) if manifest.exists() else {}
    if manifest.exists() and (
        not isinstance(old, dict) or old.get("owner") != "AW-460"
    ):
        raise ValueError("Unrecognised takes folder")
    owned = {item["file"] for item in old.get("takes", {}).values()}
    for name, data in blobs.items():
        target = dest / name
        if target.exists():
            if name not in owned or target.read_bytes() != data:
                raise ValueError("Unmanaged or modified copy: " + name)
        else:
            with target.open("xb") as f:
                f.write(data)
    with tempfile.NamedTemporaryFile(mode="w", dir=dest, delete=False) as f:
        json.dump({"owner": "AW-460", "takes": entries}, f)
    Path(f.name).replace(manifest)
    for name in owned - blobs.keys():
        if re.fullmatch(r"[0-9a-f]{64}\.[a-z0-9]+", name):
            path = dest / name
            if (
                path.is_file()
                and not path.is_symlink()
                and hashlib.sha256(path.read_bytes()).hexdigest() == path.stem
            ):
                path.unlink()


def tutorial_windows():
    # Mirror the existing speech allowance. The TV checks the actual phase too.
    arc = json.loads(
        (ROOT / "nightcap/agency-race-1a.arc.json").read_text(encoding="utf-8")
    )
    phase = next(b for b in arc["beats"] if b["beat_id"] == "how_to_play")["phases"][0]
    windows = {}
    for i, line in enumerate(phase["lines"], 1):
        hints = line["hints"]
        voice = hints.get("voice_ms", 0)
        hold = max(
            hints["duration_ms"],
            hints.get("pause_before_ms", 0)
            + ceil(voice / hints.get("voice_rate", 1))
            + 600
            if voice
            else 0,
        )
        lead = (hints.get("scene_data", {}).get("flushes", 1) - 1) * 560
        windows[f"HTP-{i:02}"] = hold - lead
    return windows


def load(desktop, dest, people, overrides):
    windows = tutorial_windows()
    moments = dict(MOMENTS)
    for person in people:
        for mood in ("calm", "rattled"):
            moments[f"H-01-{person['subject_id']}-{mood}"] = "interview"
    audio = desktop / "arcwright-audio-inbox"
    groups = {}
    print("Code | File | Where | Status")
    for kind, folder in [
        ("picture", desktop / "arcwright-art-inbox"),
        ("video", audio / "video"),
        ("finished", audio / "voice-finished"),
        ("raw", audio / "voice-original"),
        ("effect", audio / "sound-effects"),
    ]:
        if not folder.is_dir():
            raise ValueError(f"Missing folder {folder}. Previous takes retained.")
        for path in sorted(folder.rglob("*")):
            if not path.is_file():
                continue
            parsed = identify(path, people)
            code = parsed[0] if parsed else "?"
            if kind == "effect" and code not in ("S-34", "S-48"):
                continue
            expected = (
                "video"
                if code.startswith("VID-")
                else "effect"
                if code.startswith("S-")
                else "voice"
                if code.startswith(("HTP-", "LOB-", "OPEN-", "SNF-"))
                else "picture"
            )
            if (
                parsed
                and code in moments
                and path.suffix.lower() in TYPES[kind]
                and expected == ("voice" if kind in ("finished", "raw") else kind)
            ):
                groups.setdefault(code, []).append(Take(path, *parsed[1:], kind))
            else:
                status = (
                    "optional"
                    if code in OPTIONAL
                    else "held"
                    if code in HELD
                    else "unknown or unsupported"
                )
                print(f"{code} | {path.name} | - | skipped: {status}")
    if overrides.keys() - {k.lower() for k in groups}:
        raise ValueError("Unknown or missing override code")
    entries, blobs = {}, {}
    for code, where in moments.items():
        if code not in groups:
            print(f"{code} | - | {where} | missing")
            continue
        take = choose(code, groups[code], overrides.get(code.lower()))
        for item in groups[code]:
            ext = item.path.suffix.lower()
            data = item.path.read_bytes()
            info = {"file": hashlib.sha256(data).hexdigest() + ext}
            if item.kind in ("raw", "finished", "effect"):
                try:
                    info["ms"] = duration(data, ext)
                except (wave.Error, ValueError, EOFError, IndexError):
                    info["ms"] = 0
            valid = bool(data and info.get("ms", 1) > 0)
            status = "skipped" if item != take else "loaded" if valid else "broken"
            if code in windows and info.get("ms", 0) > windows[code]:
                status = f"skipped: exceeds {windows[code]} ms"
                valid = False
            print(
                f"{code} | {item.path.name} | {where} | {status} {item.kind} {info.get('ms', '')}"
            )
            if item == take and valid:
                entries[code] = info
                blobs[info["file"]] = data
    publish(dest, entries, blobs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--take", action="append", default=[], metavar="CODE=LETTER")
    args = parser.parse_args()
    cases = list((ROOT / "nightcap/cases/local").glob("*.json"))
    people = []
    if len(cases) == 1:
        people = [
            p
            for p in json.loads(cases[0].read_text(encoding="utf-8-sig"))["subjects"]
            if p["kind"] == "person"
        ]
    else:
        print("Portraits need exactly one private case.")
    try:
        load(
            DESKTOP,
            DEST,
            people,
            dict(pair.lower().split("=", 1) for pair in args.take),
        )
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
