// Screen 11: this seat's signed-in package view. If a finding was still open
// when thinking time ended, it gets its one time-up moment before the game.

import { useCallback, useEffect, useState } from "react";

import { copy } from "../../shell/copy";
import type { SlotProps } from "../../shell/phaseScreens";
import { seatsRef } from "./PlayStrip";
import RoundMiniGameStage from "./RoundMiniGameStage";
import type { StageServices } from "./RoundMiniGameStage";
import PhoneRoundFrame from "./PhoneRoundFrame";
import BriefingPhone from "../briefing/BriefingPhone";
import { MiniGameIntroPhone, useIntro } from "./MiniGameIntro";
import type { LoadBriefing } from "../briefing/cards";
import {
  FindingView,
  clearHeldFinding,
  heldFindingMsLeft,
  peekHeldFinding,
} from "./InvestigatePhone";

type Props = SlotProps & {
  stageServices?: StageServices;
  loadBriefing?: LoadBriefing;
};

export default function MiniGamePhone(props: Props) {
  const announcing = useIntro(props.round);
  if (announcing) {
    return <MiniGameIntroPhone {...props} load={props.loadBriefing} />;
  }
  // The rules come first; the game's clock has not started.
  if (props.round.briefing) {
    return <BriefingPhone {...props} load={props.loadBriefing} />;
  }
  return <RunningGame {...props} />;
}

function RunningGame(props: Props) {
  const { getToken, round, seat, sessionId } = props;
  const [dismissed, setDismissed] = useState(false);
  const [, renderAgain] = useState(0);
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
  const [token, setToken] = useState<string | null>(null);
  const [tokenFailed, setTokenFailed] = useState(false);
  const [loading, setLoading] = useState(true);
  const [stageMessage, setStageMessage] = useState<
    "idle" | "unavailable" | "unauthorized" | "failed" | null
  >(null);
  // Before its game is first drawn, an empty stage is one about to start.
  const [drawn, setDrawn] = useState(false);
  const over = drawn || (round.waitingFor?.length ?? 0) > 0;
  const stageStateChanged = useCallback((state: string) => {
    setLoading(false);
    if (state.startsWith("active:")) setDrawn(true);
    setStageMessage(
      state === "idle"
        ? "idle"
        : state === "unavailable" || state === "unauthorized"
          ? state
          : !state.startsWith("active:")
            ? "failed"
            : null,
    );
  }, []);

  useEffect(() => {
    if (endsAt === null) return;
    const wait = endsAt - Date.now();
    if (wait <= 0) return;
    const timer = setTimeout(() => renderAgain((n) => n + 1), wait + 50);
    return () => clearTimeout(timer);
  }, [endsAt]);

  useEffect(() => () => clearHeldFinding(), []);

  useEffect(() => {
    setLoading(true);
    setDrawn(false);
  }, [round.phaseEntry]);

  useEffect(() => {
    if (!getToken) {
      setTokenFailed(true);
      setLoading(false);
      return;
    }
    let cancelled = false;
    let retry: ReturnType<typeof setTimeout> | undefined;
    const acquireToken = async () => {
      try {
        const value = await getToken();
        if (!cancelled) setToken(value);
        if (!cancelled) setTokenFailed(false);
      } catch {
        if (!cancelled) {
          setTokenFailed(true);
          setLoading(false);
          retry = setTimeout(() => void acquireToken(), 1000);
        }
      }
    };
    void acquireToken();
    return () => {
      cancelled = true;
      if (retry !== undefined) clearTimeout(retry);
    };
  }, [getToken, sessionId]);

  const now = (
    <>
      {pending && (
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
      )}
      <section
        className="rd-mini-game"
        aria-busy={loading}
        ref={seatsRef(round.players)}
      >
        {loading && (
          <p className="sh-line" role="status">
            {copy.round.gettingGameReady}
          </p>
        )}
        {tokenFailed && (
          <p className="sh-error" role="alert">
            {copy.round.failed}
          </p>
        )}
        {stageMessage === "idle" && (
          <p className="sh-line" role="status">
            {over
              ? copy.round.noMiniGameInProgress
              : copy.round.gettingGameReady}
          </p>
        )}
        {stageMessage === "failed" && (
          <p className="sh-error" role="alert">
            {copy.round.miniGameCouldNotShow}
          </p>
        )}
        {stageMessage === "unavailable" && (
          <p className="sh-error" role="alert">
            {copy.round.miniGameUnavailable}
          </p>
        )}
        {stageMessage === "unauthorized" && (
          <p className="sh-error" role="alert">
            {copy.round.miniGameUnauthorized}
          </p>
        )}
        {token && seat && (
          <RoundMiniGameStage
            key={round.phaseEntry ?? "mini-game"}
            surface="phone"
            sessionId={sessionId}
            participantId={seat.participantId}
            characterId={seat.characterId ?? ""}
            token={token}
            onStageState={stageStateChanged}
            services={props.stageServices}
          />
        )}
      </section>
    </>
  );

  return (
    <PhoneRoundFrame
      sessionId={sessionId}
      getToken={getToken}
      seat={seat}
      round={round}
      left={null}
      showClock={false}
      now={now}
    />
  );
}
