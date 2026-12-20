from pathlib import Path

import pytest

from scripts.checks.pr_evidence_check import problems

GOOD = """## Choices and evidence
- Lobby music loops at 30 seconds | Decided | Nico on #697
- Rounds load in under a second | Measured | timed five loads on the dev build
- Wax stamp sound | Guess | players notice it in the rehearsal; Nico was told

## Quality bar
- Player or user sees: a stamp when the report is sealed
- Weakest part: the stamp has no sound yet

## Usage
- Chats used: 1
- Avoidable rework: None
"""


def test_a_complete_description_passes():
    assert problems(GOOD) == []
    assert problems(GOOD.replace("\n", "\r\n")) == []


@pytest.mark.parametrize("text", ["No new choices", "No new choices."])
def test_no_new_choices_is_allowed(text):
    start = GOOD.index("- Lobby")
    body = GOOD[:start] + text + "\n\n" + GOOD[GOOD.index("## Quality") :]
    assert problems(body) == []


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("| Nico on #697", "| D-12"),
        (
            "players notice it in the rehearsal;",
            "players notice it\n  in the rehearsal;",
        ),
        ("- Weakest part:", "- **Weakest part:**"),
    ],
)
def test_ordinary_formatting_passes(old, new):
    assert old in GOOD
    assert problems(GOOD.replace(old, new)) == []


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("| Decided | Nico on #697", "| Decided | it felt right"),
        ("| Decided | Nico on #697", ""),
        ("| Measured | timed five loads on the dev build", "| Measured | yes"),
        ("- Weakest part: the stamp has no sound yet", "- Weakest part: none"),
        ("- Weakest part: the stamp has no sound yet", "- **Weakest part:**"),
        ("- Player or user sees: a stamp when the report is sealed", ""),
        ("- Avoidable rework: None", "- Avoidable rework:"),
        ("## Choices and evidence", "## Notes"),
    ],
)
def test_a_missing_or_unsupported_answer_fails(old, new):
    assert old in GOOD
    assert problems(GOOD.replace(old, new)) != []


def test_the_untouched_template_fails():
    template = Path(__file__).parents[3] / ".github" / "pull_request_template.md"
    body = template.read_text(encoding="utf-8")
    assert "## Choices and evidence" in body
    assert len(problems(body)) >= 5
