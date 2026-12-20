"""Fail a pull request that does not say where its choices came from.

Reads the description from PR_BODY. Rules: docs/conventions/ai-contributions.md,
"The decision gate".
"""

from __future__ import annotations

import os
import re
import sys

CHOICE = re.compile(r"^[-*]\s+(.+?)\s*\|\s*(Decided|Measured|Guess)\s*\|\s*(.+)$", re.I)
RECORD = re.compile(r"\bD-[AB]?\d+|#\d+|https?://|\bdocs/|\bADR[- ]?\d+", re.I)
FIELDS = {
    "Quality bar": ("Player or user sees", "Weakest part"),
    "Usage": ("Chats used", "Avoidable rework"),
}
EMPTY = {"", "n/a", "na", "tbd", "todo", "none", "-"}


def sections(body: str) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    name = None
    text = re.sub(r"<!--.*?-->", "", body.replace("\r\n", "\n"), flags=re.S)
    for line in text.split("\n"):
        heading = re.match(r"^##\s+(.+?)\s*$", line)
        if heading:
            name = heading.group(1).lower()
            found.setdefault(name, [])
        elif name and line.strip():
            if line[0] in " \t" and found[name] and not re.match(r"\s*[-*]\s", line):
                found[name][-1] += " " + line.strip()
            else:
                found[name].append(re.sub(r"\*\*|__", "", line).strip())
    return found


def problems(body: str) -> list[str]:
    parts = sections(body)
    bad: list[str] = []
    choices = parts.get("choices and evidence")
    if not choices:
        bad.append(
            'Add "## Choices and evidence". List each choice, or write "No new choices".'
        )
    elif " ".join(choices).lower().rstrip(".") != "no new choices":
        for line in choices:
            match = CHOICE.match(line)
            if not match:
                bad.append(
                    f'Write "- choice | Decided, Measured or Guess | evidence": {line[:80]}'
                )
                continue
            kind, evidence = match.group(2).lower(), match.group(3).strip()
            if kind == "decided" and not RECORD.search(evidence):
                bad.append(
                    f"Decided needs a decision, issue, link or docs path: {line[:80]}"
                )
            elif kind != "decided" and len(evidence) < 12:
                bad.append(
                    f"Say what was measured, or what would prove the guess: {line[:80]}"
                )
    for section, names in FIELDS.items():
        lines = parts.get(section.lower(), [])
        for field in names:
            prefix = f"{field}:".lower()
            answer = next(
                (
                    line.lstrip("-* ")[len(prefix) :].strip()
                    for line in lines
                    if line.lstrip("-* ").lower().startswith(prefix)
                ),
                "",
            )
            # "None" is an honest answer about rework, and about nothing else.
            allowed = EMPTY - {"none"} if field == "Avoidable rework" else EMPTY
            if answer.lower().rstrip(".") in allowed:
                bad.append(f'Fill in "{field}:" under "## {section}".')
    return bad


def main() -> int:
    bad = problems(os.environ.get("PR_BODY", ""))
    for problem in bad:
        print(f"- {problem}")
    if bad:
        print('\nRules: docs/conventions/ai-contributions.md, "The decision gate".')
        return 1
    print("Every choice names its source.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
