"""Claude Code and Codex must reach the mini-game skill and describe it the same way."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "docs/skills/arcwright-minigame/SKILL.md"
POINTERS = [
    ".agents/skills/arcwright-minigame/SKILL.md",
    ".claude/commands/arcwright-minigame.md",
]
METADATA = "docs/skills/arcwright-minigame/agents/openai.yaml"


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def description(path: str) -> str:
    front = read(path).split("---")[1]
    return re.search(r"^description: (.+)$", front, re.M).group(1)


@pytest.mark.parametrize("pointer", POINTERS)
def test_pointer_matches_its_skill(pointer):
    assert description(pointer) == description(SOURCE)
    assert SOURCE in read(pointer)


def test_description_is_safe_for_both_tools_to_load():
    # ": " ends a plain YAML value, and a longer description is refused.
    assert ": " not in description(SOURCE)
    assert len(description(SOURCE)) <= 1024


@pytest.mark.parametrize("words", ["play it on phones", "open the room"])
def test_asking_to_play_leads_to_the_skill(words):
    assert words in description(SOURCE)


@pytest.mark.parametrize("path", [*POINTERS, METADATA])
def test_launchers_cite_the_current_boundary_record(path):
    assert "ADR 0009" not in read(path)
