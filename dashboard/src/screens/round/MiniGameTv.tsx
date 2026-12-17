// Screen 10: a public shared view. The package owns its game UI and clock;
// the shell supplies only the round title and loading state.

import { useCallback, useEffect, useRef, useState } from "react";

import type { SlotProps } from "../../shell/phaseScreens";
import { copy } from "../../shell/copy";
import { TROUBLE_AFTER_MS, useLasted } from "../../shell/useLasted";
import TvLayout from "../../tv/TvLayout";
import { playCue, type Cue } from "../../tv/sfx";
import BriefingTv from "../briefing/BriefingTv";
import type { LoadBriefing } from "../briefing/cards";
import { TvTitle } from "./TvParts";
import { MiniGameIntroTv, useIntro } from "./MiniGameIntro";
import RoundMiniGameStage from "./RoundMiniGameStage";
import type { StageServices } from "./RoundMiniGameStage";

type Props = SlotProps & {
  stageServices?: StageServices;
  loadBriefing?: LoadBriefing;
};

export default function MiniGameTv(props: Props) {
  const announcing = useIntro(props.round);
  if (announcing) {
    return <MiniGameIntroTv round={props.round} load={props.loadBriefing} />;
  }
  // The rules come first; the game's clock has not started.
  if (props.round.briefing) {
    return <BriefingTv round={props.round} load={props.loadBriefing} />;
  }
  return <RunningGame {...props} />;
}

function RunningGame(props: Props) {
  const [loading, setLoading] = useState(true);
  const [idle, setIdle] = useState(false);
  const [failing, setFailing] = useState(false);
  // A blip is not news. The room hears of it once it has lasted.
  const stuck = useLasted(failing, TROUBLE_AFTER_MS);
  const [failed, setFailed] = useState(false);
  const stage = useRef<HTMLDivElement | null>(null);
  // A line a game gives the host to say about what just happened.
  const [said, setSaid] = useState("");
  // A game's screen asks for its sounds; only the TV makes them.
  useEffect(() => {
    const panel = stage.current;
    const sound = (event: Event) => playCue((event as CustomEvent<Cue>).detail);
    const say = (event: Event) =>
      setSaid((event as CustomEvent<string>).detail);
    panel?.addEventListener("mini-game-cue", sound);
    panel?.addEventListener("mini-game-say", say);
    return () => {
      panel?.removeEventListener("mini-game-cue", sound);
      panel?.removeEventListener("mini-game-say", say);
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
  }, []);
  useEffect(() => {
    setLoading(true);
    setIdle(false);
    setFailing(false);
    setFailed(false);
  }, [props.round.phaseEntry]);

  // No game is running while its result is held, so the room is named as
  // awaited only then.
  const over = (props.round.waitingFor?.length ?? 0) > 0;
  return (
    <TvLayout
      round={props.round}
      title={<TvTitle title={props.round.beatName} />}
      vesper={
        stuck && !over
          ? copy.vesper.miniGameUnreachable
          : said || (over ? copy.vesper.miniGameOver : copy.vesper.miniGame)
      }
      tune="quiz"
    >
      <div ref={stage} className="tv-mini-game tv-panel">
        {loading && (
          <p className="tv-mini-game-loading" role="status">
            {copy.round.gettingGameReady}
          </p>
        )}
        {idle && (
          <p className="tv-mini-game-idle" role="status">
            {copy.round.noMiniGameInProgress}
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
