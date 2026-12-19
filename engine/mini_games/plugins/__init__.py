"""Mechanic plugin stubs and registry factory.

Mechanic-specific scoring implementations are out of scope for AW-251.
This package provides the protocol, the stub shells, and the factory that
wires them into the closed registry consumed by ``MiniGameRuntime``.
"""

from engine.mini_games.plugins._alibi_vote import AlibiVotePlugin
from engine.mini_games.plugins._battle_of_wits import BattleOfWitsPlugin
from engine.mini_games.plugins._evidence_locker_breach import EvidenceLockerBreachPlugin
from engine.mini_games.plugins._evidence_search_race import EvidenceSearchRacePlugin
from engine.mini_games.plugins._lock_race import LockRacePlugin
from engine.mini_games.plugins._match_3_clue_race import Match3ClueRacePlugin
from engine.mini_games.plugins._precision_tap import PrecisionTapPlugin
from engine.mini_games.plugins._social_truth_bluff import SocialTruthBluffPlugin
from engine.mini_games.runtime import MechanicRegistry


def default_registry() -> MechanicRegistry:
    """Return the standard closed registry with all approved mechanic plugins."""
    return MechanicRegistry(
        [
            AlibiVotePlugin(),
            BattleOfWitsPlugin(),
            Match3ClueRacePlugin(),
            PrecisionTapPlugin(),
            EvidenceLockerBreachPlugin(),
            SocialTruthBluffPlugin(),
            EvidenceSearchRacePlugin(),
            LockRacePlugin(),
        ]
    )


__all__ = [
    "AlibiVotePlugin",
    "BattleOfWitsPlugin",
    "EvidenceLockerBreachPlugin",
    "EvidenceSearchRacePlugin",
    "LockRacePlugin",
    "Match3ClueRacePlugin",
    "SocialTruthBluffPlugin",
    "default_registry",
]
