import { useEffect, useState } from "react";
import type { Controls } from "../api/controls";
import { ApiError } from "../api/lobby";
import type { SeatRole } from "../api/seam";
import ConfirmDialog from "./ConfirmDialog";
import { copy } from "./copy";

export interface StartMenuInfo {
  role: SeatRole;
  // The engine's session status ("created", "active", "paused", ...).
  sessionStatus: string;
  // The engine's phase name, or null before there is one.
  phase: string | null;
  // True while a rules card is up, so moving on only starts the timer.
  briefing?: boolean;
  playerCount: number;
  minPlayers: number;
  hasAlternateOpening?: boolean;
  controls: Controls;
  // False until the engine has a hand-over route (AW-331).
  canHandOver: boolean;
  onHandOver?: () => Promise<void>;
}

interface StartMenuProps extends StartMenuInfo {
  onOpenSettings: () => void;
  onClose: () => void;
}

type Confirming = "moveOn" | "end" | null;

export function OpeningChoice({
  firstTime,
  onChange,
  disabled,
}: {
  firstTime: boolean;
  onChange: (firstTime: boolean) => void;
  disabled: boolean;
}) {
  return (
    <fieldset className="sh-opening-choice" disabled={disabled}>
      <legend>First time for anyone?</legend>
      <label>
        <input
          type="radio"
          name="opening"
          checked={firstTime}
          onChange={() => onChange(true)}
        />
        Yes, play the practice case
      </label>
      <label>
        <input
          type="radio"
          name="opening"
          checked={!firstTime}
          onChange={() => onChange(false)}
        />
        No, skip the practice case
      </label>
    </fieldset>
  );
}

// The phase whose move-on locks every saved theory.
const LAST_CALL_PHASE = "commit";
const MINI_GAME_PHASE = "mini_game";

export default function StartMenu(props: StartMenuProps) {
  const [busy, setBusy] = useState(false);
  const [starting, setStarting] = useState(false);
  const [firstTime, setFirstTime] = useState(true);
  const [message, setMessage] = useState<string | null>(null);
  const [confirming, setConfirming] = useState<Confirming>(null);

  const isHost = props.role === "host";
  const notStarted = props.sessionStatus === "created";
  const paused = props.sessionStatus === "paused";
  const ended =
    props.sessionStatus === "completed" || props.sessionStatus === "abandoned";
  const live = !notStarted && !ended;
  const enoughPlayers = props.playerCount >= props.minPlayers;

  // The room can show the game under way before the start call answers.
  useEffect(() => {
    if (starting && !notStarted) props.onClose();
  }, [starting, notStarted]);

  async function run(
    action: () => Promise<void>,
    failed: string = copy.menu.failed,
  ) {
    setBusy(true);
    setMessage(null);
    setConfirming(null);
    try {
      await action();
      props.onClose();
    } catch (error) {
      const denied =
        error instanceof ApiError &&
        (error.status === 401 || error.status === 403);
      setMessage(denied ? copy.menu.notAllowed : failed);
      setStarting(false);
      setBusy(false);
    }
  }

  if (confirming === "moveOn") {
    return (
      <ConfirmDialog
        text={copy.confirm.moveOn.text}
        yesLabel={copy.confirm.moveOn.yes}
        noLabel={copy.confirm.moveOn.no}
        onYes={() => void run(props.controls.moveOn)}
        onNo={() => setConfirming(null)}
      />
    );
  }
  if (confirming === "end") {
    return (
      <ConfirmDialog
        text={copy.confirm.endGame.text}
        yesLabel={copy.confirm.endGame.yes}
        noLabel={copy.confirm.endGame.no}
        onYes={() => void run(props.controls.end)}
        onNo={() => setConfirming(null)}
      />
    );
  }

  function item(label: string, onClick: () => void, disabled = false) {
    return (
      <button
        type="button"
        className="sh-button"
        disabled={busy || disabled}
        onClick={onClick}
      >
        {label}
      </button>
    );
  }

  return (
    <div
      className="sh-start-menu"
      role="dialog"
      aria-modal="true"
      aria-label={copy.menu.title}
    >
      <h2 className="sh-heading">{copy.menu.title}</h2>

      {live &&
        !paused &&
        item(copy.menu.pause, () => void run(props.controls.pause))}
      {live &&
        paused &&
        item(copy.menu.resume, () => void run(props.controls.resume))}

      {isHost && notStarted && (
        <>
          {props.hasAlternateOpening && (
            <OpeningChoice
              firstTime={firstTime}
              onChange={setFirstTime}
              disabled={busy}
            />
          )}
          {item(
            starting ? copy.menu.starting : copy.menu.startGame,
            () => {
              setStarting(true);
              void run(
                () => props.controls.start(!firstTime),
                copy.menu.startFailed,
              );
            },
            !enoughPlayers,
          )}
          {!enoughPlayers && (
            <p className="sh-line">
              {copy.menu.needsPlayers(props.minPlayers)}
            </p>
          )}
        </>
      )}
      {isHost &&
        live &&
        item(copy.menu.moveOn, () =>
          props.phase === LAST_CALL_PHASE && !props.briefing
            ? setConfirming("moveOn")
            : void run(props.controls.moveOn),
        )}
      {isHost &&
        live &&
        props.phase === MINI_GAME_PHASE &&
        item(
          copy.menu.finishMiniGame,
          () => void run(props.controls.resolveMiniGame),
        )}
      {isHost &&
        live &&
        props.phase === MINI_GAME_PHASE &&
        item(
          copy.menu.cancelMiniGame,
          () => void run(props.controls.cancelMiniGame),
        )}
      {isHost && live && item(copy.menu.endGame, () => setConfirming("end"))}
      {isHost &&
        live &&
        props.canHandOver &&
        props.onHandOver &&
        item(copy.menu.handOver, () => void run(props.onHandOver!))}

      {item(copy.menu.settings, props.onOpenSettings)}
      {message && (
        <p role="alert" className="sh-error">
          {message}
        </p>
      )}
      <button
        type="button"
        className="sh-button sh-button-quiet"
        onClick={props.onClose}
      >
        {copy.menu.close}
      </button>
    </div>
  );
}
