"""Console entry point. Root help works before loading checkout code."""

import sys

HELP = """Arcwright toolkit
  start [--sample]   Choose a game or open the sample phone room.
  doctor [--phones]  Check this computer and troubleshoot phone links.
  status / resume    Find local work and the next safe step.
  undo / save        Preview a reversal or prepare a review pull request.
  evening            Play whole evenings with pretend players and report.
  minigame           Play, edit, check and manage mini-games.
  playtest           List, new, register, check, archive, build, publish, cancel,
                     take-down and set-current.
Later milestones: standing board, research and new-game authoring.
Example: arcwright playtest list"""


def print_json(data, errors) -> None:
    import json

    print(
        json.dumps(
            {"schema_version": 1, "ok": not errors, "data": data, "errors": errors}
        )
    )


def main() -> int:
    args = sys.argv[1:]
    if [arg for arg in args if arg != "--json"] in (["help"], ["--help"], ["-h"]):
        if "--json" in args:
            print_json({"help": HELP}, [])
        else:
            print(HELP)
        return 0
    from scripts.arcwright import installed_main

    return installed_main()
