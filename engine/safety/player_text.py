"""The check on any text a player types that a screen will show (AW-399).

Deterministic, with no model call: tidy the text, cap its length, refuse links,
and refuse slurs and sexual words. Matching ignores case, accents, common letter
swaps (digits and symbols standing in for letters, look-alike letters from other
alphabets, small capitals and other letter forms), stretched letters, letters
spaced out one by one and a word cut into pieces by spaces.

A refusal names its reason with a stable code and never repeats the text.

The word lists are stored in ROT13 so that the source does not display them.
Words in ``_ANYWHERE`` are refused wherever they appear in a word; words in
``_WHOLE`` also occur inside ordinary names, so only a whole word is refused.

Across spaces, an ``_ANYWHERE`` word is refused when it begins where one piece
begins and ends where one ends. Two ordinary names that happen to spell one in
the middle, running on into the second name, pass.
"""

from __future__ import annotations

import codecs
import re
import unicodedata

NAME_MAX_LENGTH = 16

_ANYWHERE = tuple(
    codecs.decode(word, "rot13")
    for word in (
        "avttre avttn snttbg ergneq genaal juber fyhg shpx phag chffl cravf "
        "intvan qvyqb cbea oybjwbo unaqwbo wvmm encvfg gjng zbgures qvpxurnq "
        "jrgonpx ornare furznyr zbyrfg uvgyre"
    ).split()
)
_WHOLE = tuple(
    codecs.decode(word, "rot13")
    for word in (
        "xvxr fcvp puvax pbba tbbx cnxv snt qlxr gvg phz nany frk frkl encr "
        "pbpx jnax nahf obbo crqb cnrqb anmv xxx"
    ).split()
)

_LOOKALIKES = str.maketrans(
    {
        "0": "o",
        "3": "e",
        "4": "a",
        "5": "s",
        "7": "t",
        "8": "b",
        "9": "g",
        "@": "a",
        "$": "s",
        # Cyrillic and Greek letters that read as Latin ones.
        "а": "a",
        "е": "e",
        "о": "o",
        "р": "p",
        "с": "c",
        "у": "y",
        "х": "x",
        "і": "i",
        "α": "a",
        "ι": "i",
        "ο": "o",
    }
)
# "1", "!" and "|" can stand for either of two letters, so both are tried.
_AMBIGUOUS = ("i", "l")

_LINK = re.compile(
    r"(?:https?:|ftp:|://|\bwww\.|"
    r"\b[\w-]+\.(?:com|net|org|io|co|uk|gg|ly|me|app|xyz|dev|tv|info|biz)\b)",
    re.IGNORECASE,
)
# A name has no use for a dot with a word of two letters or more straight after
# it, and any such ending can be a web address.
_DOTTED_NAME = re.compile(r"\w[.\u3002][^\W\d_]{2,}")

# Letter forms with no compatibility decomposition, read by their Unicode name:
# small capitals, modifier letters, and letters with a hook, stroke or tail.
_LETTER_FORM = re.compile(
    r"^(?:LATIN (?:LETTER SMALL CAPITAL|SMALL CAPITAL LETTER|SMALL LETTER|"
    r"CAPITAL LETTER|SUBSCRIPT SMALL LETTER|LETTER SMALL)|"
    r"MODIFIER LETTER(?: SMALL)?(?: CAPITAL)?) "
    r"(?:DOTLESS |SCRIPT |REVERSED |TURNED )?([A-Z])(?: WITH .+| BAR)?$"
)


class PlayerTextRefused(ValueError):
    """``code`` is ``empty``, ``too_long``, ``link`` or ``blocked``."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _stretchable(word: str) -> str:
    """A pattern for ``word`` that also matches it with letters drawn out."""
    runs = re.findall(r"((.)\2*)", word)
    return "".join(f"{re.escape(letter)}{{{len(run)},}}" for run, letter in runs)


_ANYWHERE_PATTERN = re.compile("|".join(_stretchable(w) for w in _ANYWHERE))
_ANYWHERE_EACH = tuple(re.compile(_stretchable(w)) for w in _ANYWHERE)
_WHOLE_PATTERN = re.compile("(?:" + "|".join(_stretchable(w) for w in _WHOLE) + ")s*")


def _tidy(text: str) -> str:
    """Normalised text with invisible characters removed and spaces collapsed."""
    normal = unicodedata.normalize("NFKC", text)
    visible = "".join(
        " " if ch.isspace() else ch
        for ch in normal
        if ch.isspace() or not unicodedata.category(ch).startswith("C")
    )
    return " ".join(visible.split())


def _plain_letter(char: str) -> str:
    """The ordinary letter a special letter form reads as, or ``char``."""
    if char.isascii():
        return char
    form = _LETTER_FORM.match(unicodedata.name(char, ""))
    return form.group(1).lower() if form else char


def _words(text: str, ambiguous: str) -> list[str]:
    """The words to match: letters only, with swaps undone, and any run of
    single letters ("a b c") joined into one word."""
    plain = "".join(
        ch
        for ch in unicodedata.normalize("NFKD", text.casefold())
        if not unicodedata.combining(ch)
    )
    plain = plain.translate(_LOOKALIKES).translate(str.maketrans("1!|", ambiguous * 3))
    plain = "".join(_plain_letter(ch) for ch in plain)
    words: list[str] = []
    spelled = ""
    for chunk in re.split(r"[\s_]+", plain):
        word = "".join(ch for ch in chunk if ch.isalpha())
        if len(word) == 1:
            spelled += word
            continue
        if spelled:
            words.append(spelled)
            spelled = ""
        if word:
            words.append(word)
    if spelled:
        words.append(spelled)
    return words


def _split_across(words: list[str]) -> bool:
    """Whether the pieces, read with nothing between them, spell a refused word
    that starts at the start of a piece and ends at the end of one."""
    joined = "".join(words)
    starts, ends, at = [], set(), 0
    for word in words:
        starts.append(at)
        at += len(word)
        ends.add(at)
        if word.endswith("s"):
            ends.add(at - 1)
    for pattern in _ANYWHERE_EACH:
        for start in starts:
            found = pattern.match(joined, start)
            if found and found.end() in ends:
                return True
    return False


def _is_blocked(text: str) -> bool:
    # Numbers stuck on the end of a word are also tried as plain padding.
    unpadded = re.sub(r"\d+(?!\w)", "", text)
    for variant in (text, unpadded):
        for ambiguous in _AMBIGUOUS:
            words = _words(variant, ambiguous)
            if _split_across(words) or any(
                _ANYWHERE_PATTERN.search(word) or _WHOLE_PATTERN.fullmatch(word)
                for word in words
            ):
                return True
    return False


def check_player_text(text: str, *, max_length: int) -> str:
    """The tidied text, or ``PlayerTextRefused`` if no screen may show it."""
    tidied = _tidy(text)
    if not tidied:
        raise PlayerTextRefused("empty")
    if len(tidied) > max_length:
        raise PlayerTextRefused("too_long")
    if _LINK.search(tidied):
        raise PlayerTextRefused("link")
    if _is_blocked(tidied):
        raise PlayerTextRefused("blocked")
    return tidied


def check_display_name(name: str) -> str:
    """A player's typed name, as every screen will show it."""
    tidied = check_player_text(name, max_length=NAME_MAX_LENGTH)
    if _DOTTED_NAME.search(tidied):
        raise PlayerTextRefused("link")
    return tidied
