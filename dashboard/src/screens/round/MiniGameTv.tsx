// Screen 10: a public shared view. The package owns its game UI and clock;
// the shell supplies only the round title and loading state.

import { useCallback, useEffect, useRef, useState } from "react";

import type { SlotProps } from "../../shell/phaseScreens";
import { copy } from "../../shell/copy";
import type { MiniGameState } from "../../mini-game-kit/wire-types";
import { prefersReducedMotion } from "../../mini-game-kit/dom";
import SleuthToken from "../../shell/SleuthToken";
import { TROUBLE_AFTER_MS, useLasted } from "../../shell/useLasted";
import TvLayout from "../../tv/TvLayout";
import { playCue, type Cue } from "../../tv/sfx";
import { EFFECTS } from "../../tv/slots";
import { miniGameMusic } from "../../tv/music";
import BriefingTv from "../briefing/BriefingTv";
import type { LoadBriefing } from "../briefing/cards";
import { PlayClock, PlayStrip, seatsRef, useGameReports } from "./PlayStrip";
import { nextGameTitle, RoundLedger, TvTitle } from "./TvParts";
import { MiniGameIntroTv, useIntro } from "./MiniGameIntro";
import RoundMiniGameStage from "./RoundMiniGameStage";
import type { StageServices } from "./RoundMiniGameStage";

type Props = SlotProps & {
  stageServices?: StageServices;
  loadBriefing?: LoadBriefing;
};

// The prize waits for the fanfare, then flies to the winner.
const FANFARE_MS = 1600;
const FLIGHT_MS = 1100;
const LANDS_AT = 0.85;

// The last game drawn. Drawn again (a connection lost and regained), it asks
// for the sounds of everything already on its board, all at once.
let lastDrawn = "";
const CATCHING_UP_MS = 500;

// The games that send their scores and clock to the player strip. Any other
// game, such as the sudden-death lock, draws its own and keeps the usual screen.
const STRIP_GAMES: ReadonlySet<string> = new Set([
  "search-and-find",
  "alibi-hour",
  "lock-race",
  "battle-of-wits",
]);

export default function MiniGameTv(props: Props) {
  // Rules and active play have different phase entries, but the same music.
  const briefed = useRef<{ sessionId: string; gameId: string } | null>(null);
  if (props.round.briefing?.gameId) {
    briefed.current = {
      sessionId: props.sessionId,
      gameId: props.round.briefing.gameId,
    };
  }
  const announcing = useIntro(props.round);
  if (announcing) {
    return <MiniGameIntroTv round={props.round} load={props.loadBriefing} />;
  }
  // The rules come first; the game's clock has not started.
  if (props.round.briefing) {
    return <BriefingTv round={props.round} load={props.loadBriefing} />;
  }
  return (
    <RunningGame
      key={`${props.sessionId}:${props.round.phaseEntry ?? "mini-game"}`}
      {...props}
      initialGameId={
        briefed.current?.sessionId === props.sessionId
          ? briefed.current.gameId
          : null
      }
    />
  );
}

function RunningGame(props: Props & { initialGameId: string | null }) {
  const [loading, setLoading] = useState(true);
  const [idle, setIdle] = useState(false);
  const [failing, setFailing] = useState(false);
  // A blip is not news. The room hears of it once it has lasted.
  const stuck = useLasted(failing, TROUBLE_AFTER_MS);
  const [failed, setFailed] = useState(false);
  const [gameTitle, setGameTitle] = useState<string | null>(null);
  const [gameId, setGameId] = useState(props.initialGameId);
  const stage = useRef<HTMLDivElement | null>(null);
  const { said, quip, scores, clock } = useGameReports(stage);
  const [result, setResult] = useState<MiniGameState["resultHold"]>();
  const [awardVisible, setAwardVisible] = useState(false);
  // Before its game is first drawn, an empty stage is one about to start.
  const [drawn, setDrawn] = useState(false);
  const resultShown = useRef(false);
  const visit = `${props.sessionId}:${props.round.phaseEntry}`;
  const catchingUp = useRef<boolean | null>(null);
  useEffect(() => {
    catchingUp.current ??= lastDrawn === visit;
    lastDrawn = visit;
  }, [visit]);
  useEffect(() => {
    if (loading) return undefined;
    const timer = setTimeout(
      () => (catchingUp.current = false),
      CATCHING_UP_MS,
    );
    return () => clearTimeout(timer);
  }, [loading]);
  useEffect(() => {
    resultShown.current = Boolean(result);
    if (!result) return;
    // The game's own winner cue says its staged reveal has landed.
    // This timer is the fallback for a game that makes none, and it waits
    // out the slowest staged reveal (900 ms a place, then the headline).
    const places = result.standing.flat().length;
    const timer = setTimeout(
      () => setAwardVisible(true),
      Math.max(1600, places * 900 + 200),
    );
    return () => clearTimeout(timer);
  }, [result]);
  // A game's screen asks for its sounds; only the TV makes them.
  useEffect(() => {
    const panel = stage.current;
    const sound = (event: Event) => {
      const cue = (event as CustomEvent<Cue>).detail;
      if (resultShown.current && cue === "winner") setAwardVisible(true);
      if (catchingUp.current) return;
      playCue(cue, cue === "winner" ? visit : undefined);
    };
    const finish = (event: Event) => {
      const held = (event as CustomEvent<MiniGameState["resultHold"]>).detail;
      setResult((previous) =>
        previous?.phaseEntry === held?.phaseEntry ? previous : held,
      );
    };
    panel?.addEventListener("mini-game-cue", sound);
    panel?.addEventListener("mini-game-result", finish);
    return () => {
      panel?.removeEventListener("mini-game-cue", sound);
      panel?.removeEventListener("mini-game-result", finish);
    };
  }, []);
  const stageStateChanged = useCallback((state: string) => {
    setLoading(false);
    setIdle(state === "idle");
    setFailed(
      state !== "idle" &&
        state !== "unavailable" &&
        !state.startsWith("active:"),
    );
    if (state.startsWith("active:")) {
      setDrawn(true);
      const id = state.slice("active:".length);
      setGameId(id);
      setGameTitle(nextGameTitle(id));
    }
  }, []);
  // No game is running while its result is held, so the room is named as
  // awaited only then.
  const over = (props.round.waitingFor?.length ?? 0) > 0;
  const hasLedger = props.round.players.every(
    (player) => player.budget != null && player.wins != null,
  );
  const winner = props.round.players.find(
    (player) => player.participantId === result?.rewards?.[0]?.participant_id,
  );
  const rewardLine =
    awardVisible && result?.rewards && hasLedger
      ? winner
        ? copy.miniGameIntro.win(winner.name ?? copy.unnamedPlayer)
        : result.standing[0]?.length > 1
          ? copy.miniGameIntro.tie
          : null
      : null;
  // The result, and a game that cannot be drawn, get the usual screen.
  // A finished game stays as it was until its result lands, so the TV changes
  // once and not twice.
  const playing =
    gameId !== null &&
    STRIP_GAMES.has(gameId) &&
    !result &&
    !failed &&
    // Finished, and its result cannot be read: the bar says so.
    !(over && (idle || loading || stuck));
  const unreachable = stuck && !over ? copy.vesper.miniGameUnreachable : null;
  return (
    <TvLayout
      round={props.round}
      celebrating={Boolean(awardVisible && winner)}
      play={playing ? { quip, trouble: unreachable } : undefined}
      title={<TvTitle title={gameTitle ?? props.round.beatName} />}
      aside={
        awardVisible && result?.rewards && hasLedger ? (
          <SleuthAward result={result} round={props.round} />
        ) : result ? undefined : (
          <PlayClock clock={clock} />
        )
      }
      vesper={
        unreachable ??
        (rewardLine || said || (over ? copy.vesper.miniGameOver : null))
      }
      tune={miniGameMusic(gameId)}
      players={
        playing ? (
          <PlayStrip players={props.round.players} scores={scores} />
        ) : hasLedger ? (
          <RoundLedger players={props.round.players} />
        ) : undefined
      }
    >
      <div
        ref={(panel) => {
          stage.current = panel;
          seatsRef(props.round.players)(panel);
        }}
        className="tv-mini-game tv-panel"
      >
        {loading && (
          <p className="tv-mini-game-loading" role="status">
            {copy.round.gettingGameReady}
          </p>
        )}
        {idle && (
          <p className="tv-mini-game-idle" role="status">
            {drawn || over
              ? copy.round.noMiniGameInProgress
              : copy.round.gettingGameReady}
          </p>
        )}
        {failed && (
          <p className="tv-mini-game-loading" role="alert">
            {copy.round.miniGameCouldNotShow}
          </p>
        )}
        <RoundMiniGameStage
          key={props.round.phaseEntry ?? "mini-game"}
          surface="shared_display"
          sessionId={props.sessionId}
          participantId="display"
          characterId=""
          onStageState={stageStateChanged}
          onReadFailing={setFailing}
          services={props.stageServices}
        />
      </div>
    </TvLayout>
  );
}

function SleuthAward({
  result,
  round,
}: {
  result: NonNullable<MiniGameState["resultHold"]>;
  round: Props["round"];
}) {
  const token = useRef<HTMLSpanElement>(null);
  const award = result.rewards?.[0];
  const seat = round.players.findIndex(
    (player) => player.participantId === award?.participant_id,
  );
  const winner = round.players[seat]?.name;
  useEffect(() => {
    if (seat < 0) return undefined;
    // The catch is heard as the token lands.
    const flies = !prefersReducedMotion(window);
    const lands = FANFARE_MS + (flies ? FLIGHT_MS * LANDS_AT : 0);
    const caught = setTimeout(
      () => playCue("prize", `${result.phaseEntry}`),
      lands - (EFFECTS.prize.hitMs ?? 0),
    );
    let land: (() => void) | undefined;
    const leaves = setTimeout(() => {
      if (flies) land = fly();
    }, FANFARE_MS);
    return () => {
      clearTimeout(caught);
      clearTimeout(leaves);
      land?.();
    };
  }, [seat]);
  function fly(): (() => void) | undefined {
    if (!token.current) return undefined;
    const target = token.current
      .closest(".tv-frame")
      ?.querySelector(`[data-seat="${seat + 1}"].cf-ledger-player`);
    if (!target) return undefined;
    const from = token.current.getBoundingClientRect();
    const to = target.getBoundingClientRect();
    const flight = token.current.cloneNode(true) as HTMLElement;
    Object.assign(flight.style, {
      position: "fixed",
      left: `${from.left}px`,
      top: `${from.top}px`,
      zIndex: "1000",
      pointerEvents: "none",
    });
    document.body.append(flight);
    token.current.style.visibility = "hidden";
    const animation = flight.animate?.(
      [
        { transform: "translate(0, 0) scale(1)", opacity: 1 },
        {
          transform: `translate(${to.x + to.width / 2 - from.x - from.width / 2}px, ${to.top + to.height / 2 - from.top - from.height / 2}px) scale(.65)`,
          opacity: 1,
          offset: LANDS_AT,
        },
        { opacity: 0 },
      ],
      { duration: FLIGHT_MS, easing: "ease-in-out", fill: "forwards" },
    );
    if (!animation) {
      flight.remove();
      token.current.style.visibility = "visible";
      return undefined;
    }
    animation.onfinish = () => {
      flight.remove();
      if (token.current) token.current.style.visibility = "visible";
    };
    return () => {
      animation.cancel();
      flight.remove();
      if (token.current) token.current.style.visibility = "visible";
    };
  }
  if (!award)
    return result.standing[0]?.length > 1 ? (
      <p role="status">{copy.miniGameIntro.tie}</p>
    ) : null;
  return (
    <div className="mg-award" role="status">
      <span ref={token} className="mg-award-token">
        <SleuthToken count={award.amount} kind="prize" label="sleuth" />
      </span>
      <strong>{winner ?? copy.unnamedPlayer}</strong>
    </div>
  );
}
