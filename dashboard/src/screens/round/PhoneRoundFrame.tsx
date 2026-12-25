// The frame every in-game phone screen of a round sits in (spec 0095, the
// phone sketches): a header with the player's name, the round, the clock and,
// on the investigate screen only, the investigations left; the screen for this
// phase ("Now"); and the "Notebook" tab. The number left is the route's number,
// handed in by the screen; the frame never works it out.

import { useState } from "react";
import type { ReactNode } from "react";
import type { PlayerApi } from "../../api/player";
import type { RoundState } from "../../api/round";
import { formatClock, isNudging, useCountdown } from "../../shell/clock";
import { copy } from "../../shell/copy";
import LockedIn from "../../shell/LockedIn";
import type { SlotSeat } from "../../shell/phaseScreens";
import Notebook from "../notebook/Notebook";
import { nextGameTitle } from "./TvParts";

interface FrameProps {
  sessionId: string;
  getToken: (() => Promise<string>) | undefined;
  seat: SlotSeat | undefined;
  round: RoundState;
  // The route's investigations-left number; null where it does not matter.
  left: number | null;
  showClock?: boolean;
  now: ReactNode;
  investigation?: boolean;
  actionPending?: boolean;
  briefContent?: ReactNode;
}

type Tab = "now" | "brief" | "notebook";

export default function PhoneRoundFrame(props: FrameProps) {
  const { round } = props;
  const [tab, setTab] = useState<Tab>("now");
  const clock = useCountdown(round.secondsLeft, round.status === "running");
  const nudging = isNudging(round, clock);
  // The place for the nudge is kept for the whole thinking phase, so its
  // arrival never moves a button from under a finger.
  const nudgeLine =
    round.phase === "choices"
      ? copy.vesper.choicesNudge
      : round.phase === "commit" && !round.briefing
        ? copy.vesper.lastCallNudge
        : null;

  return (
    <div
      className={`rd-frame${props.investigation ? " rd-frame-investigation" : ""}`}
    >
      <header className="rd-header">
        {props.seat?.displayName && (
          <span className="rd-name">{props.seat.displayName}</span>
        )}{" "}
        {round.beatName && <span className="rd-title">{round.beatName}</span>}{" "}
        {/* A step the host paces has no clock to hurry anyone. */}
        {props.showClock !== false && !round.hostPaced && clock !== null && (
          <span className="rd-clock">{formatClock(clock)}</span>
        )}{" "}
        {props.left !== null && (
          <span className="rd-left">{copy.round.left(props.left)}</span>
        )}
        {props.investigation && round.nextGame && (
          <span className="rd-next-event">
            Next up: {nextGameTitle(round.nextGame.gameId)} ·{" "}
            {round.nextGame.prize} sleuth
          </span>
        )}
      </header>

      {nudgeLine && (
        <p className={`rd-nudge${nudging ? " rd-nudge-on" : ""}`} role="status">
          {nudging ? nudgeLine : ""}
        </p>
      )}

      <div className="rd-body">
        {tab === "now" ? (
          props.now
        ) : tab === "brief" ? (
          (props.briefContent ?? (
            // Keyed apart from the Notebook tab's, so that one opens
            // afresh with the stars set here.
            <Notebook
              key="brief"
              sessionId={props.sessionId}
              getToken={props.getToken}
              participantId={props.seat?.participantId}
              briefOnly
            />
          ))
        ) : (
          <Notebook
            key="notebook"
            sessionId={props.sessionId}
            getToken={props.getToken}
            participantId={props.seat?.participantId}
            hideCaseBrief={props.investigation}
          />
        )}
      </div>

      <nav className="rd-tabs" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={tab === "now"}
          disabled={props.actionPending && tab !== "now"}
          className={`sh-button rd-tab${tab === "now" ? " rd-tab-on" : ""}`}
          onClick={() => setTab("now")}
        >
          {props.investigation ? "Map" : copy.round.tabNow}
        </button>
        {props.investigation && (
          <button
            type="button"
            role="tab"
            aria-selected={tab === "brief"}
            className={`sh-button rd-tab${tab === "brief" ? " rd-tab-on" : ""}`}
            disabled={props.actionPending && tab !== "brief"}
            onClick={() => setTab("brief")}
          >
            Brief
          </button>
        )}
        <button
          type="button"
          role="tab"
          aria-selected={tab === "notebook"}
          disabled={props.actionPending && tab !== "notebook"}
          className={`sh-button rd-tab${tab === "notebook" ? " rd-tab-on" : ""}`}
          onClick={() => setTab("notebook")}
        >
          {copy.round.tabNotebook}
        </button>
      </nav>
    </div>
  );
}

// Marks this player ready for the phase they saw. The room view says who is
// ready, so a reload keeps it; the phone also remembers a send the engine
// accepted, so the button is replaced at once. If the round has moved on, the
// engine saves nothing and says which entry it is on; the phone then claims
// nothing.
export function ReadyControl(props: {
  api: PlayerApi;
  round: RoundState;
  seat: SlotSeat | undefined;
  // Another word for the same tap, such as "Got it" on a rules card.
  label?: string;
  done?: string;
  // Drawn as a secondary button while something else is the thing to do.
  quiet?: boolean;
}) {
  const { api, round, seat } = props;
  const [sentFor, setSentFor] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  const mine = round.players.find(
    (p) => p.participantId === seat?.participantId,
  );
  const entry = round.phaseEntry;
  const isReady = Boolean(mine?.ready) || (entry !== null && sentFor === entry);

  // On a step the host paces, ready changes nothing, so it is not offered.
  if (round.hostPaced) return null;
  if (isReady) {
    return <LockedIn detail={props.done ?? copy.round.youAreReady} />;
  }
  if (entry === null) return null;

  async function mark(phaseEntry: number) {
    setBusy(true);
    setFailed(false);
    try {
      const state = await api.ready(phaseEntry);
      if (state.phaseEntry === phaseEntry) setSentFor(phaseEntry);
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <button
        type="button"
        className={`sh-button${props.quiet ? " sh-button-quiet" : ""}`}
        disabled={busy}
        onClick={() => void mark(entry)}
      >
        {props.label ?? copy.round.imReady}
      </button>
      {failed && (
        <p className="sh-error" role="alert">
          {copy.round.failed}
        </p>
      )}
    </>
  );
}
