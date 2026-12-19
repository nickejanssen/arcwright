"""Deterministic runtime plugin for the evidence-search-race mechanic.

Scene Sweep is a shared-board hidden-object race. Exactly one authored
object slot is deterministically designated "real" per round; the rest are
decoys. Claims race first-tap-wins. The round never finalizes early just
because the real object was claimed — it always runs to full board
exhaustion or the deadline, whichever comes first.

The real slot is derived purely from the resolved snapshot (never from
mutable `state`), because `score()` is called without `state` or
`participants` and must re-derive everything deterministically — the same
constraint Tell Me Something True's spotlight-order derivation already
satisfies for its own mechanic.

A package whose rules say ``"scoring": "wanted_board"`` plays a second shape
of the same race instead (AW-415): a board of placed objects, a few of them
wanted at a time. The server lays the objects out from the start time, owns
their positions and judges every tap against them, so a phone says only where
it tapped. The first tap on a wanted object takes it; a tap within ``grace_ms``
after that also takes it, so the network never decides a near tie. A tap on
anything else freezes that player for ``freeze_ms``. The last ``double_ms`` of
the clock pay double. A ``lead_ms`` count-in comes first: until ``opens_at``
nothing on the board can be taken. That shape is scored from saved state, so a
tap the game refused never counts.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any
from uuid import UUID

from engine.db.orm import MiniGameSubmission
from engine.events.models import AudienceTarget, EventCategory
from engine.mini_games.audience_view import AudienceRule
from engine.mini_games.resolver import ResolvedMiniGameSnapshot
from engine.mini_games.runtime import MechanicEventDirective, MechanicProgress

MECHANIC_TYPE = "evidence-search-race"

_OBJECT_COUNT_BY_PLAYER_COUNT = {4: 5, 5: 6, 6: 7, 7: 8, 8: 8}

_WANTED_BOARD = "wanted_board"


def _wanted_board(snapshot: ResolvedMiniGameSnapshot) -> bool:
    return snapshot.rules.get("scoring") == _WANTED_BOARD


def _distance(a: tuple[float, float], b: tuple[float, float], aspect: float) -> float:
    """Between two board points, in board heights: the board is wider than tall."""
    return math.hypot((a[0] - b[0]) * aspect, a[1] - b[1])


_ROOT = Path(__file__).resolve().parents[3]


Area = tuple[float, float, float]


def _load_hotspots(
    files: list[str], default_reach: float
) -> tuple[dict[str, list[Area]], list[Area]]:
    """Where each object sits in the picture: the first of ``files`` (paths from
    the repo root) that exists. An area is a centre as 0..1 of the picture and
    how far from it a tap still counts, in picture heights. One object may have
    several areas (the same thing painted twice, or a long thing), and a
    ``decoy`` area marks a look-alike that is not the object: a tap there does
    nothing and costs nothing."""
    for relative in files:
        path = _ROOT / relative
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        spots: dict[str, list[Area]] = {}
        decoys: list[Area] = []
        for entry in data.get("hotspots", []):
            x, y = float(entry["x"]), float(entry["y"])
            reach = float(entry.get("r", default_reach))
            if not (0 <= x <= 1 and 0 <= y <= 1 and reach > 0):
                raise ValueError(f"hotspot {entry.get('id')!r} is off the picture")
            if entry.get("decoy"):
                decoys.append((x, y, reach))
            else:
                spots.setdefault(str(entry["id"]), []).append((x, y, reach))
        return spots, decoys
    raise ValueError("no hotspot file found for the search picture")


def _object_at(
    state: dict[str, Any], x: float, y: float
) -> tuple[str | None, Area | None, bool]:
    """What a tap landed on: the nearest area whose own reach covers it. Returns
    the object id and its area, or ``(None, None, True)`` for a look-alike."""
    aspect = float(state.get("aspect", 16 / 9))
    best: tuple[float, str | None, Area] | None = None
    for item_id, areas in state.get("spots", {}).items():
        for cx, cy, reach in areas:
            gap = _distance((x, y), (cx, cy), aspect)
            if gap <= reach and (best is None or gap < best[0]):
                best = (gap, item_id, (cx, cy, reach))
    for cx, cy, reach in state.get("decoys", []):
        gap = _distance((x, y), (cx, cy), aspect)
        if gap <= reach and (best is None or gap < best[0]):
            best = (gap, None, (cx, cy, reach))
    if best is None:
        return None, None, False
    return best[1], best[2], best[1] is None


class EvidenceSearchRacePlugin:
    mechanic_type: str = MECHANIC_TYPE
    players_only = True
    # The one-real-object shape saves neither key, so it still shows nothing.
    audience_rule = AudienceRule(
        public_state=(
            "items",
            "wanted",
            "claims",
            "points",
            "racers",
            "seats",
            "freeze_ms",
            "opens_at",
            "double_at",
            "misses",
            "found",
        ),
        own_state=("frozen_until",),
    )

    def validate_payload(self, payload: dict[str, Any]) -> None:
        if not isinstance(payload, dict):
            raise ValueError("payload must be a JSON object")
        if payload.get("action") == "tap":
            for axis in ("x", "y"):
                value = payload.get(axis)
                if (
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not 0 <= value <= 1
                ):
                    raise ValueError("a tap needs x and y between 0 and 1")
            return
        if payload.get("action") != "claim":
            raise ValueError("evidence-search-race only accepts action=claim or tap")
        object_id = payload.get("object_id")
        if not isinstance(object_id, str) or not object_id.strip():
            raise ValueError("claim submissions require a non-empty object_id")

    def is_threshold_met(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        submissions: list[MiniGameSubmission],
    ) -> bool:
        # Board exhaustion is decided inside on_submission (which has access
        # to the round's active-object state); this always returns False,
        # the same deferral pattern SocialTruthBluffPlugin uses.
        return False

    def score(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        submissions: list[MiniGameSubmission],
    ) -> dict[str, Any]:
        real_object_id = self._real_object_id(snapshot)
        claims = self._accepted_claims_by_object(submissions)

        completion_time_ms: dict[str, int] = {}
        decoys_claimed: dict[str, int] = {}
        real_object_claimed = False
        finder_character_id: UUID | None = None

        start_time = min((s.submitted_at for s in submissions), default=None)

        # Iterate the deduped, earliest-wins claims (not raw submissions) so
        # a rejected-but-flushed duplicate claim for an object_id someone
        # else already won can never overwrite the true winner's credit or
        # inflate a decoy count. See _accepted_claims_by_object for why raw
        # `submissions` can legitimately contain such rejected duplicates.
        # completion_time_ms is likewise derived only from these winning
        # claims, so a participant's completion time reflects an accepted
        # claim rather than a claim on-submission actually rejected.
        for submission in sorted(claims.values(), key=lambda s: s.submitted_at):
            object_id = submission.payload.get("object_id")
            key = str(submission.character_id)
            if start_time is not None:
                elapsed = submission.submitted_at - start_time
                completion_time_ms[key] = int(elapsed.total_seconds() * 1000)
            if object_id == real_object_id:
                real_object_claimed = True
                finder_character_id = submission.character_id
            else:
                decoys_claimed[key] = decoys_claimed.get(key, 0) + 1

        return {
            "real-object-claimed": real_object_claimed,
            "finder-character-id": str(finder_character_id)
            if finder_character_id is not None
            else None,
            "completion-time-ms": completion_time_ms,
            "decoys-claimed": decoys_claimed,
            "claimed-object-ids": list(claims.keys()),
        }

    def score_saved_state(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        submissions: list[MiniGameSubmission],
        state: dict[str, Any],
    ) -> dict[str, Any]:
        if not _wanted_board(snapshot):
            return self.score(snapshot, submissions)
        # "claim-counts" is each racer's points: a find in the last seconds is
        # worth double, so it is not the number of finds.
        counts = {str(racer): 0 for racer in state.get("racers", [])}
        counts.update({str(who): int(n) for who, n in state.get("points", {}).items()})
        return {
            "claims": {
                item: takers[0] for item, takers in state.get("claims", {}).items()
            },
            "claim-counts": counts,
            "find-counts": dict(state.get("finds", {})),
        }

    def standing(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        submissions: list[MiniGameSubmission],
        outcome: dict[str, Any],
    ) -> list[list[str]]:
        """Most claims: tiers by count, and no places when nobody claimed anything.
        Otherwise: the finder of the real object first. Nobody else is ranked: the
        game's own rule decides one winner and nothing between the rest."""
        counts: dict[str, int] | None = outcome.get("claim-counts")
        if counts is not None:
            # An empty hand still ranks last: without that tier a lone claimer
            # would have beaten nobody and won nothing.
            if not any(counts.values()):
                return []
            tiers = [
                [racer for racer, count in counts.items() if count == score]
                for score in sorted(set(counts.values()), reverse=True)
            ]
            # A tie for the lead pays nobody (D-212 to D-214): with places
            # shared at the top, a trailing racer would still make it "a win".
            return [] if len(tiers[0]) > 1 else tiers
        finder = outcome.get("finder-character-id")
        return [[str(finder)]] if finder else []

    def initialize_state(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        participants: list[tuple[UUID, UUID]],
        now: datetime,
    ) -> MechanicProgress:
        if _wanted_board(snapshot):
            return self._lay_out_board(snapshot, participants, now)
        active_ids = self._select_active_object_ids(snapshot, len(participants))
        slots_by_id = {slot["slot_id"]: slot for slot in self._object_slots(snapshot)}
        board_event = MechanicEventDirective(
            category=EventCategory.state_transition,
            event_type="scene_sweep_board_started",
            target_audience=AudienceTarget.all,
            payload={
                "phase": "active",
                "objects": [
                    {
                        "object_id": object_id,
                        "archetype": slots_by_id[object_id]["archetype"],
                        "position": slots_by_id[object_id]["position"],
                    }
                    for object_id in active_ids
                ],
            },
        )
        return MechanicProgress(
            state={"active_object_ids": active_ids, "claimed_object_ids": []},
            events=(board_event,),
        )

    def on_submission(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        state: dict[str, Any],
        participants: list[tuple[UUID, UUID]],
        submission: MiniGameSubmission,
        accepted_submissions: list[MiniGameSubmission],
        now: datetime,
    ) -> MechanicProgress:
        if _wanted_board(snapshot):
            return self._tap(state, submission, now)
        if submission.payload.get("action") != "claim":
            raise ValueError("this round only accepts claims")
        active_ids: list[str] = list(state.get("active_object_ids", []))
        claimed_ids: list[str] = list(state.get("claimed_object_ids", []))
        object_id = submission.payload.get("object_id")

        if object_id not in active_ids:
            raise ValueError(f"object_id {object_id!r} is not on this round's board")
        if object_id in claimed_ids:
            raise ValueError(f"object_id {object_id!r} has already been claimed")

        claimed_ids.append(object_id)
        next_state = dict(state)
        next_state["claimed_object_ids"] = claimed_ids

        claim_event = MechanicEventDirective(
            category=EventCategory.state_transition,
            event_type="scene_sweep_object_claimed",
            target_audience=AudienceTarget.all,
            payload={"object_id": object_id, "claimed_count": len(claimed_ids)},
        )

        finalize_status = "completed" if len(claimed_ids) >= len(active_ids) else None
        return MechanicProgress(
            state=next_state,
            finalize_status=finalize_status,
            events=(claim_event,),
        )

    def on_resumed(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        state: dict[str, Any],
        paused_at: datetime,
        resumed_at: datetime,
    ) -> dict[str, Any]:
        """A pause stops the count-in, the double-points clock and any freeze
        where they stood: each still running when the run paused ends that much
        later."""
        pause = resumed_at - paused_at

        def moved(stamp: str) -> str:
            moment = datetime.fromisoformat(stamp)
            return (moment + pause).isoformat() if moment > paused_at else stamp

        next_state = dict(state)
        for key in ("opens_at", "double_at"):
            if isinstance(state.get(key), str):
                next_state[key] = moved(state[key])
        if isinstance(state.get("closing"), dict):
            next_state["closing"] = {
                item: moved(until) for item, until in state["closing"].items()
            }
        if isinstance(state.get("frozen_until"), dict):
            next_state["frozen_until"] = {
                who: moved(until) for who, until in state["frozen_until"].items()
            }
        return next_state

    def on_deadline_expired(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        state: dict[str, Any],
        participants: list[tuple[UUID, UUID]],
        accepted_submissions: list[MiniGameSubmission],
        now: datetime,
    ) -> MechanicProgress:
        return MechanicProgress(state=dict(state), finalize_status="timed_out")

    # ------------------------------------------------------------------
    # The wanted board
    # ------------------------------------------------------------------

    @staticmethod
    def _lay_out_board(
        snapshot: ResolvedMiniGameSnapshot,
        participants: list[tuple[UUID, UUID]],
        now: datetime,
    ) -> MechanicProgress:
        """Place every object on the board, and pick the first few wanted.
        The layout is fixed by the start time and saved with the run."""
        rules = snapshot.rules
        authored = [
            item
            for item in snapshot.resolved_content.get("items", [])
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        ]
        wanted_count = int(rules.get("wanted_count", 3))
        if len(authored) <= wanted_count:
            raise ValueError("the board needs more objects than are wanted at once")
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        aspect = float(rules.get("aspect", 16 / 9))
        spots, decoys = _load_hotspots(
            [str(path) for path in rules.get("hotspot_files", [])],
            float(rules.get("hit_radius", 0.04)),
        )
        missing = [item["id"] for item in authored if item["id"] not in spots]
        if missing:
            raise ValueError(f"no hotspot for {missing[0]!r}")
        # The picture has the objects painted in: only names go to the phones.
        items = [
            {"id": item["id"], "label": item.get("label", item["id"])}
            for item in authored
        ]
        order = sorted(
            (item["id"] for item in authored),
            key=lambda item_id: sha256(
                f"{now.isoformat()}:wanted:{item_id}".encode("utf-8")
            ).hexdigest(),
        )
        lead = timedelta(milliseconds=int(rules.get("lead_ms", 0)))
        closes = now + timedelta(seconds=snapshot.duration_seconds)
        double = timedelta(milliseconds=int(rules.get("double_ms", 0)))
        return MechanicProgress(
            state={
                "items": items,
                "wanted": order[:wanted_count],
                "deck": order[wanted_count:],
                "closing": {},
                "claims": {},
                "points": {},
                "finds": {},
                "racers": [str(character) for character, _ in participants],
                # Each seat's racer: the standing names seats, the board racers.
                "seats": {
                    str(participant): str(character)
                    for character, participant in participants
                },
                # Where each object is, kept on the server: a phone is told
                # where a thing was only once somebody has found it.
                "spots": {k: [list(a) for a in v] for k, v in spots.items()},
                "decoys": [list(a) for a in decoys],
                "found": {},
                "aspect": aspect,
                "grace_ms": int(rules.get("grace_ms", 300)),
                "freeze_ms": int(rules.get("freeze_ms", 1500)),
                "frozen_until": {},
                "opens_at": (now + lead).isoformat(),
                # From here on every find is worth double.
                "double_at": (closes - double).isoformat() if double else None,
                # Each racer's wrong taps, so every screen can tease a fumble.
                "misses": {},
            }
        )

    @staticmethod
    def _tap(
        state: dict[str, Any],
        submission: MiniGameSubmission,
        now: datetime,
    ) -> MechanicProgress:
        """Judge one tap against the board. The phone says only where it
        tapped: the engine decides what was there."""
        payload = submission.payload
        if payload.get("action") != "tap":
            raise ValueError("this round only accepts taps")
        character = str(submission.character_id)
        if character not in state.get("racers", []):
            raise ValueError("player is not eligible for this run")
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        opens = state.get("opens_at")
        if opens is not None and now < datetime.fromisoformat(opens):
            raise ValueError("the count-in is still running")
        frozen: dict[str, str] = dict(state.get("frozen_until", {}))
        until = frozen.get(character)
        if until is not None and now < datetime.fromisoformat(until):
            raise ValueError("still frozen from a miss")

        hit, area, look_alike = _object_at(
            state, float(payload["x"]), float(payload["y"])
        )
        if look_alike:
            # A look-alike is not the thing, but it is not a wrong tap either.
            return MechanicProgress(state=state)
        claims: dict[str, list[str]] = {
            item: list(takers) for item, takers in state.get("claims", {}).items()
        }
        wanted: list[str] = list(state.get("wanted", []))
        closing: dict[str, str] = dict(state.get("closing", {}))
        # An object that is taken is never a miss, so a slow tap loses nothing.
        if hit is not None and hit in claims:
            window = closing.get(hit)
            in_dead_heat = (
                window is not None
                and now <= datetime.fromisoformat(window)
                and character not in claims[hit]
            )
            if not in_dead_heat:
                raise ValueError("somebody already has that")
        elif hit is None or hit not in wanted:
            return EvidenceSearchRacePlugin._miss(state, frozen, character, now)

        double = state.get("double_at")
        worths: dict[str, int] = dict(state.get("worths", {}))
        dead_heat = hit in claims
        # Everyone who takes an object in a dead heat gets what the first
        # taker got, even when the double-points mark falls between them.
        if dead_heat and hit in worths:
            worth = int(worths[hit])
        else:
            worth = 2 if double and now >= datetime.fromisoformat(double) else 1
            worths[hit] = worth
        claims.setdefault(hit, []).append(character)
        points = dict(state.get("points", {}))
        points[character] = points.get(character, 0) + worth
        finds = dict(state.get("finds", {}))
        finds[character] = finds.get(character, 0) + 1
        deck = list(state.get("deck", []))
        found = dict(state.get("found", {}))
        found.setdefault(hit, list(area[:2]) if area else [])
        if not dead_heat:
            wanted.remove(hit)
            if deck:
                wanted.append(deck.pop(0))
            closing[hit] = (
                now + timedelta(milliseconds=int(state.get("grace_ms", 300)))
            ).isoformat()
        return MechanicProgress(
            state={
                **state,
                "claims": claims,
                "points": points,
                "finds": finds,
                "wanted": wanted,
                "deck": deck,
                "closing": closing,
                "found": found,
                "worths": worths,
            },
            finalize_status="completed" if not wanted else None,
            events=(
                MechanicEventDirective(
                    category=EventCategory.state_transition,
                    event_type="mini_game_claim",
                    target_audience=AudienceTarget.all,
                    payload={
                        "object_id": hit,
                        "character_id": character,
                        "points": worth,
                        "dead_heat": dead_heat,
                    },
                ),
            ),
        )

    @staticmethod
    def _miss(
        state: dict[str, Any],
        frozen: dict[str, str],
        character: str,
        now: datetime,
    ) -> MechanicProgress:
        frozen[character] = (
            now + timedelta(milliseconds=int(state["freeze_ms"]))
        ).isoformat()
        misses: dict[str, int] = dict(state.get("misses", {}))
        misses[character] = misses.get(character, 0) + 1
        return MechanicProgress(
            state={**state, "frozen_until": frozen, "misses": misses},
            # Every screen refreshes on it, so the TV can tease the miss.
            events=(
                MechanicEventDirective(
                    category=EventCategory.state_transition,
                    event_type="mini_game_miss",
                    target_audience=AudienceTarget.all,
                    payload={"character_id": character},
                ),
            ),
        )

    # ------------------------------------------------------------------
    # Deterministic derivation helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _seed(snapshot: ResolvedMiniGameSnapshot) -> str:
        resolved_seed = snapshot.resolved_content.get("run_seed")
        if isinstance(resolved_seed, str) and resolved_seed:
            return resolved_seed
        return snapshot.game_id

    @staticmethod
    def _object_slots(snapshot: ResolvedMiniGameSnapshot) -> list[dict[str, Any]]:
        slots = snapshot.resolved_content.get("object_slots", [])
        return [slot for slot in slots if isinstance(slot, dict)]

    def _ordered_slot_ids(self, snapshot: ResolvedMiniGameSnapshot) -> list[str]:
        seed = self._seed(snapshot)
        slot_ids = [slot["slot_id"] for slot in self._object_slots(snapshot)]
        return sorted(
            slot_ids,
            key=lambda slot_id: sha256(f"{seed}:{slot_id}".encode("utf-8")).hexdigest(),
        )

    def _real_object_id(self, snapshot: ResolvedMiniGameSnapshot) -> str | None:
        """Return the slot_id designated real for this round.

        Primary path: the content-resolution step (AW-250) is expected to
        write `real_object_id` into resolved_content, chosen from this
        session's actual generated case data — this is what makes "which
        archetype is real" mean something in the story, not just a random
        pick (per the design doc's non-negotiable: the model may dress up
        resolved state, it may never invent it independently, but *which*
        already-resolved case fact this round highlights is exactly the
        kind of session-specific choice the generation step is for).

        Fallback path: if resolved_content carries no `real_object_id`
        (authored-only fixtures, or tests that build a snapshot directly
        from authored_content without running content resolution), fall
        back to a deterministic seeded-hash pick over all authored slots so
        the plugin stays fully testable without a live generation call.
        """
        supplied = snapshot.resolved_content.get("real_object_id")
        valid_ids = {slot["slot_id"] for slot in self._object_slots(snapshot)}
        if isinstance(supplied, str) and supplied in valid_ids:
            return supplied
        ordered = self._ordered_slot_ids(snapshot)
        return ordered[0] if ordered else None

    def _select_active_object_ids(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        participant_count: int,
    ) -> list[str]:
        ordered = self._ordered_slot_ids(snapshot)
        if not ordered:
            return []
        clamped_count = min(8, max(4, participant_count))
        target = self._object_count_for(snapshot, clamped_count, default=len(ordered))
        target = min(target, len(ordered))
        real_id = self._real_object_id(snapshot)
        # The real object (generation-supplied or hash-fallback) must always
        # be on the board; fill the remaining slots from the deterministic
        # hash order, excluding the real one to avoid a duplicate.
        decoys = [slot_id for slot_id in ordered if slot_id != real_id]
        active = ([real_id] if real_id is not None else []) + decoys
        return active[:target]

    @staticmethod
    def _object_count_for(
        snapshot: ResolvedMiniGameSnapshot,
        clamped_count: int,
        *,
        default: int,
    ) -> int:
        """Read the authored object_count_by_player_count table from the
        package's rules first, falling back to the module-level constant
        (then to `default`) only if the content doesn't declare it or the
        value is malformed. Content-only rebalancing (per the package's own
        playtest_calibration.follow_up note) must actually take effect
        without a code change, so this must not silently prefer the
        hardcoded copy over the authored one.
        """
        authored_table = snapshot.rules.get("object_count_by_player_count")
        if isinstance(authored_table, dict):
            authored_value = authored_table.get(str(clamped_count))
            if isinstance(authored_value, int):
                return authored_value
        return _OBJECT_COUNT_BY_PLAYER_COUNT.get(clamped_count, default)

    @staticmethod
    def _accepted_claims_by_object(
        submissions: list[MiniGameSubmission],
    ) -> dict[str, MiniGameSubmission]:
        """Dedupe accepted submissions by object_id, keeping the earliest.

        `submit_action` (engine/mini_games/runtime.py) flushes a submission
        row with is_accepted=True before on_submission's own claim
        arbitration runs; a losing race for an already-claimed object_id
        still lands here with is_accepted=True even though on_submission
        rejected it via a raised ValueError. This dedup is what makes
        score() agree with the mechanic's own authoritative claimed_object_ids
        state instead of crediting whoever happens to sort last.
        """
        result: dict[str, MiniGameSubmission] = {}
        for submission in sorted(submissions, key=lambda s: s.submitted_at):
            object_id = submission.payload.get("object_id")
            if isinstance(object_id, str) and object_id not in result:
                result[object_id] = submission
        return result
