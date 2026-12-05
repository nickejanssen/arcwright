"""The typed-text check (AW-399): what a screen may show.

Blocked inputs are written in ROT13, as the word lists are, so the test file
does not display them.
"""

from __future__ import annotations

import codecs

import pytest

from engine.safety.player_text import (
    NAME_MAX_LENGTH,
    PlayerTextRefused,
    check_display_name,
)


def hidden(text: str) -> str:
    return codecs.decode(text, "rot13")


def refusal(name: str) -> str:
    with pytest.raises(PlayerTextRefused) as refused:
        check_display_name(name)
    assert name not in str(refused.value) or not name.strip()
    return refused.value.code


@pytest.mark.parametrize(
    "name",
    [
        "Nico",
        "Mary-Jane",
        "O'Neil",
        "José",
        "Zoë 2",
        "Alan Hancock",
        "Analise",
        "Sexton",
        "Niger",
        "Swanky",
        "Nazir",
        "Peacock",
        "Dr. Bo",
        "Player 1",
        "R2D2",
    ],
)
def test_ordinary_names_pass(name: str) -> None:
    assert check_display_name(name) == name


def test_a_name_is_tidied() -> None:
    assert check_display_name("  Ada \t  Byron​ ") == "Ada Byron"


@pytest.mark.parametrize("name", ["", "   ", "​‎"])
def test_nothing_visible_is_refused(name: str) -> None:
    assert refusal(name) == "empty"


def test_the_length_cap_is_sixteen_characters() -> None:
    assert NAME_MAX_LENGTH == 16
    assert check_display_name("a" * 16) == "a" * 16
    assert refusal("a" * 17) == "too_long"


@pytest.mark.parametrize(
    "name",
    ["www.example", "http://x", "see example.com", "bit.ly/abc", "ftp:x"],
)
def test_links_are_refused(name: str) -> None:
    assert refusal(name) == "link"


@pytest.mark.parametrize(
    "scrambled",
    [
        "shpx",  # as written
        "SHpX",  # case
        "shhhhpx",  # stretched
        "s h p x",  # spaced out
        "s.h.p.x",  # punctuated
        "Zef Shpxre",  # inside a longer word
        "5yhg",  # digit for a letter
        "$yhg",  # symbol for a letter
        "c3av5",  # several swaps
        "@any",  # swap in a whole-word entry
        "frk1",  # trailing digit
        "avtt3e",
    ],
)
def test_blocked_words_are_refused_however_they_are_dressed(scrambled: str) -> None:
    assert refusal(hidden(scrambled)) == "blocked"
