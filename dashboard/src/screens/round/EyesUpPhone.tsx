// Screen 5, the phone's Eyes up (scene and bridge): a prompt to look at the TV,
// the clock, any readiness prompt, and a pointer to the Brief when there is one,
// which is listed only in the Notebook (AW-406). A finding that
// was on screen when thinking time ended is shown here first, with the time's-up
// words, until the player taps OK. During a staged story the phone instead
// follows the TV's shot, except a story told on the TV alone, such as the
// tutorial: the phone then shows one still line and nothing to tap (D-229).

import { useEffect, useMemo, useState } from "react";
import { usePlayerApi } from "../../api/usePlayerApi";
import { copy } from "../../shell/copy";
import type { SlotProps } from "../../shell/phaseScreens";
import {
  FindingView,
  clearHeldFinding,
  heldFindingMsLeft,
  peekHeldFinding,
} from "./InvestigatePhone";
import PhoneRoundFrame, { ReadyControl } from "./PhoneRoundFrame";
import { readShots, useShot } from "./shots";
import { PhoneShot } from "./ShotStage";
import { nextGameTitle, roundCardNumber } from "./TvParts";

// Shown only when the player started with something, so it never sends them to
// a Brief the Notebook does not have.
function BriefPointer(props: {
  sessionId: string;
  getToken: SlotProps["getToken"];
}) {
  const api = usePlayerApi(props.sessionId, props.getToken);
  const [hasBrief, setHasBrief] = useState(false);

  useEffect(() => {
    let cancelled = false;
    api
      .holdings()
      .then((list) => {
        if (!cancelled) setHasBrief(list.some((h) => h.foundFrom === null));
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [api]);

  if (!hasBrief) return null;
  return <p className="sh-line">{copy.round.briefPointer}</p>;
}

export default function EyesUpPhone(props: SlotProps) {
  const { sessionId, round, seat, getToken } = props;
  const api = usePlayerApi(sessionId, getToken);
  const shots = useMemo(() => readShots(round.lines), [round.lines]);
  const showing = useShot(shots, round);
  const [dismissed, setDismissed] = useState(false);
  const [, renderAgain] = useState(0);

  // The finding and the moment its hold ends are taken once, when this screen
  // opens, so nothing that clears the shared hold afterwards (React StrictMode
  // in the dev server, or an unmount) can lose it. Every render checks the
  // moment again, so the finding goes when its hold is over; a timer renders
  // once more at that moment in case nothing else does.
  const [captured] = useState(() => {
    const finding = peekHeldFinding(sessionId);
    const msLeft = finding ? heldFindingMsLeft(sessionId) : null;
    return finding && msLeft !== null
      ? { finding, endsAt: Date.now() + msLeft }
      : null;
  });
  const pending =
    !dismissed && captured && Date.now() < captured.endsAt
      ? captured.finding
      : null;
  const endsAt = captured?.endsAt ?? null;
  useEffect(() => {
    if (endsAt === null) return;
    const wait = endsAt - Date.now();
    if (wait <= 0) return;
    const timer = setTimeout(() => renderAgain((n) => n + 1), wait + 50);
    return () => clearTimeout(timer);
  }, [endsAt]);

  // Whatever happens, a held finding is shown here once.
  useEffect(() => () => clearHeldFinding(), []);

  if (shots.some((shot) => shot.data.tv_only)) {
    return (
      <div className="rd-tv-only">
        <p className="sh-title">{copy.round.tutorialOnTv}</p>
      </div>
    );
  }

  // A held finding never blocks a ready tap when the room is waiting.
  const waitingForReady =
    round.waitingFor === undefined || round.waitingFor.length > 0;
  const cardNumber = roundCardNumber(round);
  const now = (
    <>
      {pending ? (
        <FindingView
          finding={pending}
          closed
          action={{
            label: copy.round.ok,
            onClick: () => {
              clearHeldFinding();
              setDismissed(true);
            },
          }}
        />
      ) : cardNumber !== null ? (
        <section className="rd-round-card">
          <h2 className="sh-heading">
            {cardNumber === 4 ? "Final sweep" : `Round ${cardNumber}`}
          </h2>
          {round.nextGame && (
            <p>
              Next up: {nextGameTitle(round.nextGame.gameId)} ·{" "}
              {round.nextGame.prize}{" "}
              {round.nextGame.prize === 1 ? "sleuth" : "sleuths"}
            </p>
          )}
          <p className="sh-line">{copy.round.eyesUp}</p>
        </section>
      ) : showing ? (
        <PhoneShot
          showing={showing}
          sessionId={sessionId}
          getToken={getToken}
        />
      ) : (
        <p className="sh-title">{copy.round.eyesUp}</p>
      )}
      {(cardNumber === null || cardNumber === 4) &&
        !showing &&
        waitingForReady && <ReadyControl api={api} round={round} seat={seat} />}
      {cardNumber === null && !pending && !showing && (
        <BriefPointer sessionId={sessionId} getToken={getToken} />
      )}
    </>
  );

  return (
    <PhoneRoundFrame
      sessionId={sessionId}
      getToken={getToken}
      seat={seat}
      round={round}
      left={
        cardNumber === null
          ? null
          : (round.players.find((p) => p.participantId === seat?.participantId)
              ?.budget ?? null)
      }
      now={now}
    />
  );
}
