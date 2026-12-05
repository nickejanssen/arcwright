// What every phone is told about who the game is waiting for, and the host's
// own big button. The engine says who. On a host-paced step the button turns the
// TV's pages and, from the last one, moves the game on.

import { useState } from "react";
import type { Controls } from "../api/controls";
import type { RoundState } from "../api/round";
import { currentPage, hostPages } from "../screens/round/pageSplit";
import { copy } from "./copy";
import { hostName, waitingNames } from "./waiting";

interface Props {
  round: RoundState;
  participantId: string;
  isHost: boolean;
  controls: Controls;
}

// The host's button, above the screen: Next on a host-paced step, Start now
// while the rules are up.
export function HostAction({ round, isHost, controls }: Props) {
  const [sentFor, setSentFor] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  const entry = round.phaseEntry;
  const paced = Boolean(round.hostPaced);
  if (!isHost || round.status !== "running" || entry === null) return null;
  if (!paced && !round.briefing) return null;

  const pages = paced ? hostPages(round) : [];
  const page = currentPage(round, pages);
  const more = page < pages.length - 1;
  // The step and page this tap is for, so one tap does one thing.
  const here = `${entry}:${page}`;

  async function tap(seen: number) {
    setSentFor(here);
    setFailed(false);
    try {
      if (more) await controls.nextPage(seen, page);
      else await controls.moveOn(seen);
    } catch {
      setSentFor(null);
      setFailed(true);
    }
  }

  return (
    <div className="rd-host">
      <button
        type="button"
        className={`sh-button ${paced ? "sh-button-big" : "sh-button-quiet"}`}
        disabled={sentFor === here}
        onClick={() => void tap(entry)}
      >
        {paced ? copy.host.next : copy.host.startNow}
      </button>
      {pages.length > 1 && (
        <p className="sh-line" role="status">
          {copy.round.page(page + 1, pages.length)}
        </p>
      )}
      <p className="sh-line">
        {!paced
          ? copy.host.startNowHint
          : more
            ? copy.host.pageHint
            : copy.host.nextHint}
      </p>
      {failed && (
        <p className="sh-error" role="alert">
          {copy.menu.failed}
        </p>
      )}
    </div>
  );
}

// The wait for others, below the screen so that its coming and going never
// moves a button. A player who still has something to do is not told to wait.
export function WaitingLine({ round, participantId, isHost }: Props) {
  if (round.status !== "running") return null;
  let text: string | null = null;
  if (round.hostPaced) {
    if (!isHost) text = copy.host.waitingNext(hostName(round));
  } else if (!(round.waitingFor ?? []).includes(participantId)) {
    const names = waitingNames(round);
    if (names.length > 0) text = copy.waitingFor(names);
  }
  if (text === null) return null;
  return (
    <p className="rd-waiting" role="status">
      {text}
    </p>
  );
}
