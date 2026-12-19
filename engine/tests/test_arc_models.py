"""Tests for arc-definition schema validation."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path

import pytest
from pydantic import ValidationError

from engine.arc.models import ArcDefinition
from engine.mini_games import MiniGameBinding

REPO_ROOT = Path(__file__).resolve().parents[2]


def valid_arc_payload() -> dict:
    return {
        "arc_id": "test_arc",
        "name": "Test Arc",
        "min_players": 4,
        "max_players": 10,
        "character_mode": "generated",
        "aesthetic_config": {
            "selection_model": {
                "era": {"type": "host_select", "allow_random": True},
            },
            "asset_generation": {
                "background_art": "pre_produced_per_theme",
                "narrator_dialogue": "generative_runtime",
            },
        },
        "setting_constraint": "social_gathering",
        "arc_structure": "story_circle",
        "play_mode": "imposter",
        "narrator": {
            "type": "host_persona",
            "surface": "shared_display",
            "persona_mode": "aesthetic_linked",
            "behavior_triggers": [
                "beat_transition",
                "clue_release",
                "tension_threshold",
                "player_inaction",
            ],
            "omniscient": True,
            "player_addressable": True,
        },
        "quality_tier_default": "standard",
        "characters": [],
        "beats": [
            {
                "beat_id": "introduction",
                "beat_name": "The Arrival",
                "beat_type": "introduction",
                "story_circle_step": 1,
                "structural_function": "establish_comfort",
                "dramatic_purpose": "Introduce the gathering.",
                "emotional_target": "curious",
                "information_goal": "Players understand the premise.",
                "tension_target": 0.2,
                "character_emphasis": ["host"],
                "authored_content": {},
                "generative_triggers": ["killer_assignment"],
                "entry_conditions": [],
                "exit_conditions": ["all_players_ready"],
                "pacing_config": {"stall_threshold_seconds": 180},
                "audience_targets": ["all"],
                "mini_games": [],
            },
            {
                "beat_id": "investigation",
                "beat_name": "The Search",
                "beat_type": "investigation",
                "story_circle_step": [2, 3, 4, 5, 6],
                "structural_function": "surface_disruption",
                "dramatic_purpose": "Drive clue exchange.",
                "emotional_target": "tense",
                "information_goal": "Players gather clues.",
                "tension_target": 0.7,
                "character_emphasis": ["suspects"],
                "authored_content": None,
                "generative_triggers": ["clue_content"],
                "entry_conditions": ["all_players_ready"],
                "exit_conditions": ["core_clues_revealed"],
                "pacing_config": {"stall_threshold_seconds": 300},
                "audience_targets": ["all", "specific_player"],
                "mini_games": [],
            },
            {
                "beat_id": "reveal",
                "beat_name": "The Reveal",
                "beat_type": "reveal",
                "story_circle_step": 8,
                "structural_function": "deliver_resolution",
                "dramatic_purpose": "Resolve the case.",
                "emotional_target": "satisfied",
                "information_goal": "Players learn the killer identity.",
                "tension_target": 0.95,
                "character_emphasis": ["killer"],
                "authored_content": None,
                "generative_triggers": ["narrator_dialogue"],
                "entry_conditions": ["core_clues_revealed"],
                "exit_conditions": ["session_complete"],
                "pacing_config": {"stall_threshold_seconds": 120},
                "audience_targets": ["all"],
                "mini_games": [],
            },
        ],
        "beat_graph": {
            "introduction": ["investigation"],
            "investigation": ["reveal"],
            "reveal": [],
        },
        "generative_elements": {
            "killer_assignment": True,
            "character_generation": True,
            "clue_content": True,
            "narrator_dialogue": True,
        },
        "content_rails": {
            "prohibited_categories": ["csam", "graphic_violence"],
            "thematic_warnings": ["murder_mystery"],
            "age_floor": 18,
        },
        "knowledge_rules": {
            "killer_knows_they_did_it": True,
            "narrator_omniscient": True,
            "clues_private_until_shared": True,
        },
        "pacing_config": {
            "stall_threshold": 0.25,
            "misdirection_threshold": 0.80,
            "premium_threshold": 0.85,
            "w_time": 0.3,
            "w_action": 0.3,
            "w_suspicion": 0.2,
            "w_coverage": 0.2,
        },
        "victim_config": {
            "eligibility_mode": "player_count_governed",
        },
        "kill_config": {
            "base_kills": 1,
        },
        "murder_timing_range": [1, 3],
        "session_duration_range": [30, 75],
        "revelation_step_range": [2, 4],
        "tone_config": {
            "voice_directive": "Wit-first ensemble mystery.",
        },
    }


def assert_invalid(payload: dict, message: str) -> None:
    with pytest.raises(ValidationError) as exc_info:
        ArcDefinition.model_validate(payload)
    assert message in str(exc_info.value)


def interaction_payload() -> dict:
    return {
        "interaction_id": "investigation",
        "options": [
            {"option_id": "observe", "prompt_key": "observe"},
            {"option_id": "timeline", "prompt_key": "timeline"},
            {"option_id": "relationship", "prompt_key": "relationship"},
        ],
        "baseline_option_ids": ["observe", "timeline", "relationship"],
        "limit": {"min_players": 2, "max_players": 8},
    }


def test_arc_accepts_generic_interactions_and_beat_references() -> None:
    payload = valid_arc_payload()
    payload["interactions"] = [interaction_payload()]
    payload["beats"][1]["interaction_ids"] = ["investigation"]

    arc = ArcDefinition.model_validate(payload)

    assert arc.interactions[0].interaction_id == "investigation"
    assert arc.beats[1].interaction_ids == ["investigation"]


def test_arc_rejects_unknown_beat_interaction_reference() -> None:
    payload = valid_arc_payload()
    payload["beats"][1]["interaction_ids"] = ["missing"]

    assert_invalid(payload, "unknown interaction ids")


def test_arc_rejects_duplicate_interaction_ids() -> None:
    payload = valid_arc_payload()
    payload["interactions"] = [interaction_payload(), interaction_payload()]

    assert_invalid(payload, "duplicate interaction ids")


def test_valid_arc_payload_validates() -> None:
    arc = ArcDefinition.model_validate(valid_arc_payload())

    assert arc.arc_id == "test_arc"
    assert arc.aesthetic_config.selection_model["era"].type == "host_select"
    assert arc.pacing_config.w_time == 0.3


def test_beat_mini_game_binding_is_typed() -> None:
    payload = valid_arc_payload()
    payload["beats"][0]["mini_games"] = [
        {
            "binding_id": "arrival-opener",
            "game_id": "test-game",
            "version": "0.1.0",
        }
    ]

    arc = ArcDefinition.model_validate(payload)

    assert arc.beats[0].mini_games is not None
    assert isinstance(arc.beats[0].mini_games[0], MiniGameBinding)


def test_duplicate_mini_game_binding_ids_in_beat_are_rejected() -> None:
    payload = valid_arc_payload()
    payload["beats"][0]["mini_games"] = [
        {
            "binding_id": "arrival-opener",
            "game_id": "test-game",
            "version": "0.1.0",
        },
        {
            "binding_id": "arrival-opener",
            "game_id": "other-game",
            "version": "0.2.0",
        },
    ]

    assert_invalid(payload, "duplicate mini-game binding_ids")


def test_missing_required_field_is_rejected() -> None:
    payload = valid_arc_payload()
    del payload["arc_id"]

    assert_invalid(payload, "Field required")


@pytest.mark.parametrize(
    "section",
    [
        "generative_elements",
        "content_rails",
        "knowledge_rules",
    ],
)
def test_missing_required_arc_sections_are_rejected(section: str) -> None:
    payload = valid_arc_payload()
    del payload[section]

    assert_invalid(payload, "Field required")


def test_invalid_beat_graph_reference_is_rejected() -> None:
    payload = valid_arc_payload()
    payload["beat_graph"]["introduction"] = ["missing_beat"]

    assert_invalid(payload, "beat_graph references undefined beat ids")


def test_invalid_player_count_order_is_rejected() -> None:
    payload = valid_arc_payload()
    payload["min_players"] = 11
    payload["max_players"] = 10

    assert_invalid(payload, "min_players cannot exceed max_players")


def test_invalid_pacing_weight_sum_is_rejected() -> None:
    payload = valid_arc_payload()
    payload["pacing_config"]["w_coverage"] = 0.9

    assert_invalid(payload, "pacing weights must sum to 1.0")


def test_invalid_narrator_trigger_is_rejected() -> None:
    payload = valid_arc_payload()
    payload["narrator"]["behavior_triggers"] = ["beat_transition", "bad_trigger"]

    assert_invalid(payload, "invalid narrator behavior triggers")


def test_invalid_generative_element_key_is_rejected() -> None:
    payload = valid_arc_payload()
    payload["generative_elements"]["unsupported_element"] = True

    assert_invalid(payload, "Extra inputs are not permitted")


def test_authored_mode_requires_characters() -> None:
    payload = valid_arc_payload()
    payload["character_mode"] = "authored"
    payload["characters"] = []

    assert_invalid(payload, "authored character mode requires at least one character")


def test_imposter_mode_requires_three_players() -> None:
    payload = valid_arc_payload()
    payload["min_players"] = 2

    assert_invalid(payload, "imposter play mode requires at least 3 players")


def test_legacy_aesthetic_mode_is_migrated_for_minimal_fixtures() -> None:
    payload = deepcopy(valid_arc_payload())
    del payload["aesthetic_config"]
    payload["aesthetic_mode"] = "fixed"

    arc = ArcDefinition.model_validate(payload)

    assert arc.aesthetic_config.asset_generation["legacy_mode"] == "fixed"


def test_nightcap_canonical_arc_json_validates() -> None:
    arc = ArcDefinition.model_validate_json(
        (REPO_ROOT / "nightcap" / "arc.json").read_text(encoding="utf-8")
    )

    assert arc.arc_id == "nightcap"
    assert arc.name == "Nightcap Murder Mystery"


def test_nightcap_canonical_arc_uses_eight_story_circle_beats() -> None:
    arc = ArcDefinition.model_validate_json(
        (REPO_ROOT / "nightcap" / "arc.json").read_text(encoding="utf-8")
    )

    assert [beat.beat_id for beat in arc.beats] == [
        "arrival",
        "body",
        "opening_move",
        "dig",
        "thread",
        "reckoning",
        "close",
        "truth",
    ]
    assert arc.beat_graph == {
        "arrival": ["body"],
        "body": ["opening_move"],
        "opening_move": ["dig"],
        "dig": ["thread"],
        "thread": ["reckoning"],
        "reckoning": ["close"],
        "close": ["truth"],
        "truth": [],
    }
    assert [beat.story_circle_step for beat in arc.beats] == [1, 2, 3, 4, 5, 6, 7, 8]


def test_nightcap_canonical_arc_defines_safety_and_knowledge_rules() -> None:
    arc = ArcDefinition.model_validate_json(
        (REPO_ROOT / "nightcap" / "arc.json").read_text(encoding="utf-8")
    )

    assert arc.content_rails.prohibited_categories == [
        "csam",
        "graphic_violence",
        "real_person_targeting",
    ]
    assert arc.content_rails.thematic_warnings == [
        "murder_mystery",
        "deception",
        "dark_motives",
    ]
    assert arc.content_rails.age_floor == 18
    assert arc.knowledge_rules.killer_knows_they_did_it is True
    assert arc.knowledge_rules.narrator_omniscient is True
    assert arc.knowledge_rules.clues_private_until_shared is True


def test_nightcap_canonical_arc_records_m6_first_proof_range() -> None:
    arc = ArcDefinition.model_validate_json(
        (REPO_ROOT / "nightcap" / "arc.json").read_text(encoding="utf-8")
    )
    canonical_reference = arc.tone_config["canonical_reference"]

    assert arc.min_players == 4
    assert arc.max_players == 10
    assert canonical_reference["supported_player_range"] == [4, 10]
    assert canonical_reference["first_proof_player_range"] == [4, 6]
    assert canonical_reference["top_level_beat_model"] == "eight_beat_story_circle"


def test_nightcap_canonical_arc_matches_reference_runtime_choices() -> None:
    arc = ArcDefinition.model_validate_json(
        (REPO_ROOT / "nightcap" / "arc.json").read_text(encoding="utf-8")
    )

    assert set(arc.aesthetic_config.selection_model) == {"era", "occasion"}
    assert arc.aesthetic_config.ab_test_planned == ("pre_produced_vs_runtime_generated")
    assert arc.arc_structure == "story_circle"
    assert arc.narrator.persona_mode == "aesthetic_linked"
    assert arc.narrator.behavior_triggers == [
        "beat_transition",
        "clue_release",
        "tension_threshold",
        "player_inaction",
    ]
    assert arc.generative_elements.aesthetic_generation is True
    assert arc.generative_elements.plot_twist is True
    assert arc.session_duration_range == [30, 75]
    assert arc.revelation_step_range == [2, 4]


def test_economy_policies_require_their_authored_phases() -> None:
    payload = valid_arc_payload()
    payload["choice_config"] = {"budget": 6, "free_look_beats": ["missing"]}
    assert_invalid(payload, "free_look_beats")
    payload = valid_arc_payload()
    payload["solver_tie_break"] = "sudden_death"
    assert_invalid(payload, "sudden death needs two ordered contest attempts")
