"""Save the game after changes and pick it up again after the PC program restarts.

The file lives in the git-ignored ``runs/`` folder. It holds the game's own
state (seats, scores, who found what), so it holds case text too: it is local
and never committed. The case itself is not in it; it is read again from its
own file on resume, and a snapshot of another case is refused.
"""

from __future__ import annotations

import io
import os
import pickle
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from game.case import LoadedCase

FORMAT = 2
# Exactly the classes a saved game holds, and nothing else.
_ALLOWED = {
    ("builtins", "set"),
    ("builtins", "frozenset"),
    ("random", "Random"),
    ("engine.case.authored.theory", "TheoryCheck"),
    ("game.endgame", "LastCall"),
    ("game.endgame", "Report"),
    ("game.endgame", "Survey"),
    ("game.endgame", "Verdict"),
    ("game.minigames.alibi_hour", "AlibiHour"),
    ("game.minigames.battle_of_wits", "BattleOfWits"),
    ("game.minigames.lock_picking", "LockPicking"),
    ("game.minigames.search_find", "SearchAndFind"),
    ("game.rounds", "Detective"),
    ("game.rounds", "Finding"),
    ("game.rounds", "Investigation"),
}


class _Pickler(pickle.Pickler):
    def persistent_id(self, obj: Any) -> str | None:
        return "loaded-case" if isinstance(obj, LoadedCase) else None


class _Unpickler(pickle.Unpickler):
    def __init__(self, fh: Any, loaded: LoadedCase) -> None:
        super().__init__(fh)
        self.loaded = loaded

    def persistent_load(self, pid: Any) -> Any:
        if pid == "loaded-case":
            return self.loaded
        raise pickle.UnpicklingError("unknown reference")

    def find_class(self, module: str, name: str) -> Any:
        # An exact pair only: a dotted name would let a crafted file walk from an
        # allowed module to anything it imports (protocol 4 resolves "a.b" by attribute).
        if "." in name or (module, name) not in _ALLOWED:
            raise pickle.UnpicklingError(f"{module}.{name} is not allowed")
        return super().find_class(module, name)


@dataclass
class Snapshot:
    saved_now: float  # the game clock when it was saved
    state: dict[str, Any]


def write(path: Path, saved_now: float, case_id: str, state: dict[str, Any]) -> bool:
    """Atomic write. A failure (a locked folder, say) is not a game failure."""
    buffer = io.BytesIO()
    try:
        _Pickler(buffer, protocol=pickle.HIGHEST_PROTOCOL).dump(
            {"format": FORMAT, "case_id": case_id, "now": saved_now, "state": state}
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(buffer.getvalue())
        os.replace(tmp, path)
    except (OSError, pickle.PicklingError):
        return False
    return True


def read(path: Path, loaded: LoadedCase) -> Snapshot | None:
    """The saved game for this case, or None when there is none that fits."""
    try:
        with path.open("rb") as fh:
            body = _Unpickler(fh, loaded).load()
        if (
            body["format"] != FORMAT
            or body["case_id"] != loaded.case.case_id
            or not isinstance(body["state"], dict)
        ):
            return None
        return Snapshot(float(body["now"]), body["state"])
    except Exception:  # noqa: BLE001 - any unreadable file just means "start fresh"
        return None
