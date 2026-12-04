"""Start the case 1a prototype: one command, one game, on this PC.

    python prototypes/nightcap-case-1a/play.py            the real case
    python prototypes/nightcap-case-1a/play.py --demo     the invented test case
    python prototypes/nightcap-case-1a/play.py --shape    counts only, no case text
    python prototypes/nightcap-case-1a/play.py --only lock   practise one mini-game
    python prototypes/nightcap-case-1a/play.py --new         ignore a saved game and start fresh

Throwaway: deleted once the real build has taken what it proved.
"""

from __future__ import annotations

import argparse
import sys
import threading
import time
import webbrowser
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
for path in (str(REPO), str(HERE)):
    if path not in sys.path:
        sys.path.insert(0, path)

from game import snapshot  # noqa: E402
from game.case import CaseUnavailable, load_case, shape  # noqa: E402
from game.clock import RealClock, ResumedClock  # noqa: E402
from game.flow import ONLY, PHASES, Game, load_content  # noqa: E402

from scripts import host_net  # noqa: E402


def main() -> int:
    settings, _, _ = load_content()
    parser = argparse.ArgumentParser(description="Play the case 1a prototype.")
    parser.add_argument(
        "--demo", action="store_true", help="play the invented test case"
    )
    parser.add_argument(
        "--shape", action="store_true", help="print counts only and stop"
    )
    parser.add_argument(
        "--start-at", choices=PHASES[1:], default="", help="jump here on Start"
    )
    parser.add_argument(
        "--only",
        choices=sorted(ONLY),
        default="",
        help="practise one mini-game on its own, as often as you like",
    )
    parser.add_argument(
        "--new",
        action="store_true",
        help="ignore the saved game (the one a restart would resume) and start fresh",
    )
    parser.add_argument("--port", type=int, default=int(settings["port"]))
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    try:
        loaded = load_case(demo=args.demo)
    except CaseUnavailable as problem:
        print(f"Cannot start: {problem}")
        return 2

    if args.shape:
        print("\n".join(shape(loaded)))
        return 0 if loaded.check.passed else 1

    if not loaded.check.passed:
        failure = loaded.check.first_failure
        name = failure.name if failure else "unknown"
        print(
            f"Cannot start: the case fails the fairness check on three rounds ({name})."
        )
        print("Run with --shape to see counts. A fourth investigation round is needed.")
        return 3

    if host_net.port_busy(args.port):
        print(
            f"Port {args.port} is already in use. Close the other copy, or use --port."
        )
        return 4

    ip = host_net.lan_ip()
    if ip.startswith("127."):
        print(
            "No home network found. Phones cannot join. Connect this PC to Wi-Fi first."
        )
    stamp = f"{datetime.now():%Y%m%d-%H%M%S}"
    runs = HERE / "runs"
    snap_path = runs / "snapshot.pkl"
    saved = None
    if not (args.new or args.only or args.start_at):
        saved = snapshot.read(snap_path, loaded)
        if saved is not None and saved.state.get("phase") == "thanks":
            saved = None  # that evening is over
    game = Game(
        loaded,
        ResumedClock(saved.saved_now) if saved else RealClock(),
        start_at=args.start_at,
        only=args.only,
        log_path=runs / f"game-{stamp}.jsonl",
        join_url=f"http://{ip}:{args.port}",
        snapshot_path=snap_path,
        survey_path=runs / f"survey-{stamp}.json",
    )
    if saved is not None:
        game.restore(saved)

    from server import create_app

    print(
        f"Case: {'invented test case' if args.demo else 'case 1a (local, git-ignored)'}"
    )
    print(f"TV page:     http://localhost:{args.port}/tv")
    print(f"Phone page:  http://{ip}:{args.port}")
    print(f"Room code:   {game.code}")
    if saved is not None:
        print(
            f"RESUMING the saved game (at: {game.phase}). Phones that were playing "
            "carry on by themselves. Start fresh with --new."
        )
    print("WARNING: the game is reachable by any device on this network, not only your")
    print("phones. Play on your home Wi-Fi, not a public or shared one.")
    print("Stop with Ctrl+C. Press N on the TV page to move a stuck screen on.")
    print("The game is saved as you play: run this command again to carry on.")

    def nudge() -> None:
        time.sleep(60)
        if not game.players:
            print("Nobody has joined yet. Phones must be on the same Wi-Fi as this PC")
            print(
                "(not a guest network), and Windows must allow Python on Private networks."
            )

    threading.Thread(target=nudge, daemon=True).start()
    if not args.no_browser:
        threading.Timer(
            1.2, lambda: webbrowser.open(f"http://localhost:{args.port}/tv")
        ).start()

    import uvicorn

    uvicorn.run(create_app(game), host="0.0.0.0", port=args.port, log_level="warning")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
