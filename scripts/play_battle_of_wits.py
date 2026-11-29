"""Short alias for the Battle of Wits Wi-Fi room."""

from __future__ import annotations

import argparse
from functools import partial
from pathlib import Path

from scripts import mini_game_room

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "nightcap/mini_games/battle-of-wits"
create_app = partial(mini_game_room.create_app, package=PACKAGE)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    try:
        mini_game_room.serve(PACKAGE, args.port)
    except mini_game_room.NotPlayable as exc:
        parser.exit(1, f"ERROR: cannot play this package yet: {exc}\n")


if __name__ == "__main__":
    main()
