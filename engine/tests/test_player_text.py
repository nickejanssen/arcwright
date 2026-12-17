"""The typed-text check (AW-399): what a screen may show.

Blocked inputs are written in ROT13, as the word lists are, so the test file
does not display them.
"""

from __future__ import annotations

import codecs
import unicodedata

import pytest

from engine.safety.player_text import (
    NAME_MAX_LENGTH,
    PlayerTextRefused,
    check_display_name,
    check_player_text,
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


def small_capitals(word: str) -> str:
    return "".join(
        unicodedata.lookup(f"LATIN LETTER SMALL CAPITAL {ch.upper()}") for ch in word
    )


@pytest.mark.parametrize(
    "scrambled",
    [
        "avt tre",  # a slur cut into two pieces
        "av tt re",  # three pieces
        "avttr ef",  # cut near the end, plural
        "sh px",
        "shp x",
        "Zef sh px",  # after an ordinary word
    ],
)
def test_a_word_cut_into_pieces_is_refused(scrambled: str) -> None:
    assert refusal(hidden(scrambled)) == "blocked"


@pytest.mark.parametrize(
    "name",
    [
        "Pen Isaac",
        "Mo Lester",
        "Tran Nguyen",
        "Kris Hitchen",
        "Ben Isaacs",
        "Marcus Lutton",
        "Fu Chen",
        "Dick Headley",
    ],
)
def test_two_ordinary_names_that_run_together_pass(name: str) -> None:
    assert check_display_name(name) == name


def test_small_capital_letters_are_read_as_letters() -> None:
    word = hidden("avttre")
    assert refusal(small_capitals(word)) == "blocked"
    assert refusal(small_capitals(word[0]) + word[1:]) == "blocked"


@pytest.mark.parametrize(
    "form",
    [
        "MODIFIER LETTER SMALL CAPITAL I",
        "LATIN SMALL LETTER DOTLESS I",
        "LATIN SMALL LETTER I WITH STROKE",
        "LATIN SUBSCRIPT SMALL LETTER I",
        "MODIFIER LETTER CAPITAL I",
    ],
)
def test_other_letter_forms_are_read_as_letters(form: str) -> None:
    word = hidden("avttre")
    assert refusal(word[0] + unicodedata.lookup(form) + word[2:]) == "blocked"


def test_ordinary_names_with_special_letters_pass() -> None:
    for name in ("S\u00f8ren", "\u0141ukasz", "\u00c6sa", "Stra\u00dfer"):
        assert check_display_name(name) == name


@pytest.mark.parametrize(
    "name",
    [
        "evil.fr",
        "bad.link",
        "my.site",
        "x.de",
        "\u0433\u043e.\u0440\u0444",
        "a\u3002cn",
    ],
)
def test_any_dotted_ending_is_refused_in_a_name(name: str) -> None:
    assert refusal(name) == "link"


@pytest.mark.parametrize("name", ["Dr. Bo", "J.R. Ewing", "A.J.", "Bo Jr."])
def test_initials_and_titles_pass(name: str) -> None:
    assert check_display_name(name) == name


@pytest.mark.parametrize(
    "build",
    [
        lambda w: "\u039d\u0399" + w[2:],  # Greek capital nu and iota
        lambda w: "\u039d\u03b9" + w[2:],  # Greek nu and small iota
        lambda w: w[:2] + "\u13c1" + w[3:],  # a Cherokee letter
        lambda w: "\u0578" + w[1:],  # Armenian vo
        lambda w: "\u041d" + w[1:],  # a Cyrillic capital
    ],
)
def test_a_word_in_two_alphabets_is_refused(build) -> None:
    assert refusal(build(hidden("avttre"))) == "blocked"


@pytest.mark.parametrize("mixed", ["An\u0578a", "B\u043eb", "\u0391lex", "Ze\u13c1"])
def test_even_an_innocent_looking_mixed_word_is_refused(mixed: str) -> None:
    assert refusal(mixed) == "blocked"


def test_lookalike_letters_are_read_across_separate_words() -> None:
    word = hidden("avttre")
    assert refusal("\u039d\u0399 " + word[2:]) == "blocked"


@pytest.mark.parametrize(
    "name",
    [
        "\u039d\u03af\u03ba\u03bf\u03c2",  # Greek
        "\u0395\u03bb\u03ad\u03bd\u03b7",
        "\u041d\u0438\u043a\u043e\u043b\u0430\u0439",  # Cyrillic
        "\u041e\u043b\u044c\u0433\u0430 \u041f\u0435\u0442\u0440",
        "\u0531\u0576\u056b",  # Armenian
        "Zo\u00eb Bront\u00eb",  # accented Latin
        "Fran\u00e7ois",
        "Nguy\u1ec5n",
        "Anna \u0410\u043d\u043d\u0430",  # one alphabet in each word
    ],
)
def test_a_name_in_one_alphabet_is_allowed(name: str) -> None:
    assert check_display_name(name) == name


@pytest.mark.parametrize(
    "name",
    [
        "Mr.Smith",
        "Mrs.Jones",
        "Ms.Patel",
        "Dr.Who",
        "St.Clair",
        "Jr.Ewing",
        "sr.lopez",
        "St.John-Smith",
        "Dr.O'Brien",
        "Mr.Smith.",
    ],
)
def test_a_title_written_against_a_name_passes(name: str) -> None:
    assert check_display_name(name) == name


@pytest.mark.parametrize(
    "name",
    [
        "dr.evil.com",
        "www.st.fr",
        "st.fr",
        "mr.com",
        "Dr.Online",
        "dr.evil/x",
        "x.dr.evil",
        "xdr.evil",
        "Mr.Bean.fr",
        "//st.clair",
        "St.Clair@x",
    ],
)
def test_a_web_address_wearing_a_title_is_refused(name: str) -> None:
    assert refusal(name) in ("link", "too_long")


# AW-403: a few real names contain a listed word. They are written in ROT13 like
# every other refused spelling in this file.
_INNOCENT_NAMES = [
    "Fphagubecr",
    "Cravfgbar",
    "Yvtugjngre",
    "Ngjngre",
    "Cbeapunv",
    "Cbeaguvc",
    "Fyhgfxl",
]


@pytest.mark.parametrize(
    "scrambled",
    [*_INNOCENT_NAMES, "FPHAGUBECR", "Cbeapunv O"],
)
def test_innocent_names_containing_a_listed_word_pass(scrambled: str) -> None:
    name = hidden(scrambled)
    assert check_display_name(name) == name


@pytest.mark.parametrize(
    "scrambled",
    [
        "C0eapunv",  # a digit for a letter
        "C\u043eeapunv",  # a letter from another alphabet
        "Cbbeapunv",  # a stretched letter
        "Cbea punv",  # split into pieces
        "Ngjngre shpx",  # followed by a listed word
        "Fyhgfxl KK",  # followed by more than one letter
        "Fyhgfxl 2",  # followed by a digit
        "Fphagubecrf",  # with a letter stuck on
    ],
)
def test_an_allowed_name_is_no_cover_for_anything_else(scrambled: str) -> None:
    assert refusal(hidden(scrambled)) == "blocked"


@pytest.mark.parametrize("scrambled", _INNOCENT_NAMES)
def test_free_text_does_not_get_the_name_allowance(scrambled: str) -> None:
    with pytest.raises(PlayerTextRefused) as refused:
        check_player_text(hidden(scrambled), max_length=200)
    assert refused.value.code == "blocked"


@pytest.mark.parametrize(
    "scrambled", ["fPhAgUbEcR", "fYhTfXl", "CBEApunv", "nGJNGRE B", "cravfgbaR"]
)
def test_an_allowed_name_in_odd_casing_gets_the_full_check(
    monkeypatch: pytest.MonkeyPatch, scrambled: str
) -> None:
    checked: list[str] = []

    def full_check(text: str, *, max_length: int) -> str:
        checked.append(text)
        return text

    monkeypatch.setattr("engine.safety.player_text.check_player_text", full_check)
    check_display_name(hidden(scrambled))
    assert checked == [hidden(scrambled)]


@pytest.mark.parametrize("scrambled", ["fphagubecr", "FYHGFXL", "cbeapunv O"])
def test_an_allowed_name_in_lower_or_upper_case_passes(scrambled: str) -> None:
    name = hidden(scrambled)
    assert check_display_name(name) == name
