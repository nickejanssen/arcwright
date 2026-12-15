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

A package whose rules say ``"scoring": "most_claims"`` plays a second shape of
the same race instead (AW-399 M5): every authored item counts, each goes to
whoever claims it first, a miss freezes that player for ``freeze_ms``, and the
most claims wins. A ``lead_ms`` count-in comes first: until ``opens_at`` the
floor is on every screen but nothing on it can be taken. That shape is scored
from saved state, so a claim the game refused never counts.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
from typing import Any
from uuid import UUID

from engine.db.orm import MiniGameSubmission
from engine.events.models import AudienceTarget, EventCategory
from engine.mini_games.audience_view import AudienceRule
from engine.mini_games.resolver import ResolvedMiniGameSnapshot
from engine.mini_games.runtime import MechanicEventDirective, MechanicProgress

MECHANIC_TYPE = "evidence-search-race"

_OBJECT_COUNT_BY_PLAYER_COUNT = {4: 5, 5: 6, 6: 7, 7: 8, 8: 8}

_MOST_CLAIMS = "most_claims"
# At or below this many players only the items marked for a small table are out.
_SMALL_TABLE = 2


def _most_claims(snapshot: ResolvedMiniGameSnapshot) -> bool:
    return snapshot.rules.get("scoring") == _MOST_CLAIMS


class EvidenceSearchRacePlugin:
    mechanic_type: str = MECHANIC_TYPE
    players_only = True
    # The one-real-object shape saves neither key, so it still shows nothing.
    audience_rule = AudienceRule(
        public_state=(
            "items",
            "floor",
            "claims",
            "racers",
            "seats",
            "freeze_ms",
            "opens_at",
            "misses",
        ),
        own_state=("frozen_until",),
    )

    def validate_payload(self, payload: dict[str, Any]) -> None:
        if not isinstance(payload, dict):
            raise ValueError("payload must be a JSON object")
        if payload.get("action") == "miss":
            return
        if payload.get("action") != "claim":
            raise ValueError("evidence-search-race only accepts action=claim")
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
        if not _most_claims(snapshot):
            return self.score(snapshot, submissions)
        claims: dict[str, str] = dict(state.get("claims", {}))
        counts = {str(racer): 0 for racer in state.get("racers", [])}
        for character in claims.values():
            counts[character] = counts.get(character, 0) + 1
        return {"claims": claims, "claim-counts": counts}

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
            return [
                [racer for racer, count in counts.items() if count == score]
                for score in sorted(set(counts.values()), reverse=True)
            ]
        finder = outcome.get("finder-character-id")
        return [[str(finder)]] if finder else []

    def initialize_state(
        self,
        snapshot: ResolvedMiniGameSnapshot,
        *,
        participants: list[tuple[UUID, UUID]],
        now: datetime,
    ) -> MechanicProgress:
        if _most_claims(snapshot):
            return self._lay_out_floor(snapshot, participants, now)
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
        if _most_claims(snapshot):
            return self._take_or_miss(snapshot, state, submission, now)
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
        """A pause stops the count-in and any freeze where they stood: each
        still running when the run paused ends that much later."""
        pause = resumed_at - paused_at

        def moved(stamp: str) -> str:
            moment = datetime.fromisoformat(stamp)
            return (moment + pause).isoformat() if moment > paused_at else stamp

        next_state = dict(state)
        if isinstance(state.get("opens_at"), str):
            next_state["opens_at"] = moved(state["opens_at"])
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
    # The most-claims race
    # ------------------------------------------------------------------

    @staticmethod
    def _lay_out_floor(
        snapshot: ResolvedMiniGameSnapshot,
        participants: list[tuple[UUID, UUID]],
        now: datetime,
    ) -> MechanicProgress:
        """The things to find, and the floor they lie on among lookalike junk.
        The floor's order is fixed by the start time and saved with the run."""
        content = snapshot.resolved_content
        items = [
            {key: item[key] for key in ("id", "label", "glyph")}
            for item in content.get("items", [])
            if len(participants) > _SMALL_TABLE or item.get("small_table", True)
        ]
        if not items:
            raise ValueError("there is nothing on the floor to find")
        junk = max(0, int(snapshot.rules.get("floor_tiles", 0)) - len(items))
        floor = [
            {"id": tile["id"], "glyph": tile["glyph"]}
            for tile in [*items, *content.get("clutter", [])[:junk]]
        ]
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        lead = timedelta(milliseconds=int(snapshot.rules.get("lead_ms", 0)))
        floor.sort(
            key=lambda tile: sha256(
                f"{now.isoformat()}:{tile['id']}".encode("utf-8")
            ).hexdigest()
        )
        return MechanicProgress(
            state={
                "items": items,
                "floor": floor,
                "claims": {},
                "racers": [str(character) for character, _ in participants],
                # Each seat's racer: the standing names seats, the floor racers.
                "seats": {
                    str(participant): str(character)
                    for character, participant in participants
                },
                "freeze_ms": int(snapshot.rules.get("freeze_ms", 1500)),
                "frozen_until": {},
                "opens_at": (now + lead).isoformat(),
                # Each racer's junk taps, so every screen can tease a fumble.
                "misses": {},
            }
        )

    @staticmethod
    def _take_or_miss(
        snapshot: ResolvedMiniGameSnapshot,
        state: dict[str, Any],
        submission: MiniGameSubmission,
        now: datetime,
    ) -> MechanicProgress:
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

        if submission.payload.get("action") == "miss":
            frozen[character] = (
                now + timedelta(milliseconds=state["freeze_ms"])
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

        object_id = submission.payload.get("object_id")
        claims: dict[str, str] = dict(state.get("claims", {}))
        if object_id not in {item["id"] for item in state.get("items", [])}:
            raise ValueError("that is not on this floor")
        if object_id in claims:
            raise ValueError("somebody already has that")
        claims[str(object_id)] = character
        return MechanicProgress(
            state={**state, "claims": claims},
            finalize_status="completed" if len(claims) == len(state["items"]) else None,
            events=(
                MechanicEventDirective(
                    category=EventCategory.state_transition,
                    event_type="mini_game_claim",
                    target_audience=AudienceTarget.all,
                    payload={"object_id": object_id, "character_id": character},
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
