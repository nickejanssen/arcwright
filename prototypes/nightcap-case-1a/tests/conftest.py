from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[1]
for path in (str(REPO), str(HERE)):
    if path not in sys.path:
        sys.path.insert(0, path)

from game.case import load_case  # noqa: E402
from game.clock import FakeClock  # noqa: E402
from game.flow import Game  # noqa: E402


@pytest.fixture()
def demo_case(tmp_path: Path):
    return load_case(demo=True, scratch=tmp_path / "demo")


@pytest.fixture()
def clock() -> FakeClock:
    return FakeClock()


def make_game(demo_case, clock, players: int = 2, **kw) -> tuple[Game, list[str]]:
    game = Game(demo_case, clock, seed=7, **kw)
    tokens = []
    for name in ("Ann", "Bo", "Cy", "Di")[:players]:
        token, error = game.join(game.code, name)
        assert token, error
        tokens.append(token)
    return game, tokens
