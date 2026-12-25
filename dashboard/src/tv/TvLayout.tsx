// The frame every TV screen draws in: a title band, the centre stage, the
// players' strip where a screen gives one, Vesper's bar bottom left and the
// controls bottom right. All text sits on a solid panel in one of these zones.

import { createContext, useContext, useEffect } from "react";
import type { ReactNode } from "react";
import type { RoundState } from "../api/round";
import { copy } from "../shell/copy";
import { Face } from "./Media";
import VesperBar from "../shell/VesperBar";
import { hostName, shortNameList, waitingNames } from "../shell/waiting";
import { playTune } from "./sfx";
import { useStageFit } from "./stageFit";
import type { Tune } from "./sfx";
import TvControls from "./TvControls";
import { zoneStyle } from "./zones";
import type { ZoneSet } from "./zones";

// Cut from the approved tutorial picture (T-01). Stands in until his portraits
// from the character sheet arrive (D-209).
const VESPER_FACE = "/assets/images/vesper-head.jpg";

// A longer quip is set smaller, on two lines.
const QUIP_SHORT = 44;

// Things the whole TV page needs to say, whatever screen is up.
export const TvNotices = createContext<readonly string[]>([]);
// Something wrong with the page itself. Vesper says it instead of the screen's
// own line.
export const TvTrouble = createContext<string | null>(null);

interface Props {
  title?: ReactNode;
  // Sits at the right of the title band: the clock.
  aside?: ReactNode;
  // What Vesper tells the room to do. Null where the stage is already
  // narrating: there is one Vesper voice at a time.
  vesper: string | null;
  showHost?: boolean;
  celebrating?: boolean;
  // Given for a screen of a running game, so it can name who is awaited.
  round?: RoundState;
  tune?: Tune;
  // True for the room before the game starts, where the TV asks about sound.
  lobby?: boolean;
  className?: string;
  // The Agency Ledger. Without it the stage takes the strip's space.
  players?: ReactNode;
  // Given while a mini-game is played: Vesper's quip, or null when he has none.
  // The game and the players' strip then take his bar's space. Trouble, the
  // game's own or the page's, or a notice is said in the quip's place and stays:
  // the game keeps its size.
  play?: { quip: string | null; trouble?: string | null };
  children: ReactNode;
}

export default function TvLayout(props: Props) {
  const notices = useContext(TvNotices);
  const trouble = useContext(TvTrouble);
  const vesper = trouble ?? props.vesper;
  const tune = props.tune ?? null;
  useEffect(() => playTune(tune), [tune]);

  // `players={condition && <Ledger />}` hands over a boolean: no strip.
  const withPlayers =
    props.players !== undefined &&
    props.players !== null &&
    typeof props.players !== "boolean";
  const round = props.round;
  let waiting: string | null = null;
  if (round && round.status === "running") {
    if (round.hostPaced) waiting = copy.host.waitingNext(hostName(round));
    else {
      const names = shortNameList(waitingNames(round));
      if (names.length > 0) waiting = copy.waitingFor(names);
    }
  }

  const playing = props.play !== undefined && withPlayers;
  const stage = useStageFit(playing);
  const set: ZoneSet = playing ? "play" : withPlayers ? "players" : "plain";
  const urgent = playing
    ? (trouble ?? props.play?.trouble ?? notices[0] ?? null)
    : null;
  const quip = urgent ?? (playing ? props.play?.quip : null);

  return (
    <div
      className={`tv-frame${playing ? " tv-playing" : ""}${props.className ? ` ${props.className}` : ""}`}
    >
      <div
        className="tv-zone tv-title-band"
        data-zone="title"
        data-urgent={urgent !== null || undefined}
        style={zoneStyle("title", set)}
      >
        <div className="tv-heading">
          {props.title ?? <span className="tv-brand">{copy.brand}</span>}
        </div>
        {playing && (
          <div className="tv-quip" aria-live="polite">
            {quip && (
              <>
                <Face
                  key={quip}
                  className="tv-quip-face"
                  mood={urgent ? "weary" : "impressed"}
                  fallback={VESPER_FACE}
                />
                <p
                  className="tv-quip-line"
                  data-long={quip.length > QUIP_SHORT || undefined}
                >
                  {quip}
                </p>
              </>
            )}
          </div>
        )}
        {props.aside}
      </div>
      <div
        ref={stage}
        className="tv-zone tv-stage"
        data-zone="stage"
        style={zoneStyle("stage", set)}
      >
        {props.children}
      </div>
      {withPlayers && (
        <div
          className="tv-zone tv-players"
          data-zone="players"
          style={zoneStyle("players", set)}
        >
          {props.players}
        </div>
      )}
      {!playing && (vesper !== null || props.showHost) && (
        <div
          className="tv-zone tv-host"
          data-zone="host"
          style={zoneStyle("host")}
        >
          <VesperBar
            name={copy.vesper.name}
            line={vesper}
            portraitSrc={VESPER_FACE}
            mood={
              trouble
                ? "weary"
                : props.lobby
                  ? "smug"
                  : props.celebrating ||
                      round?.closing?.result?.players.some((p) => p.solved)
                    ? "delighted"
                    : round?.closing?.reveal
                      ? "menacing"
                      : round?.secondsLeft != null && round.secondsLeft <= 60
                        ? "countingdown"
                        : round?.phase === "scene"
                          ? "impressed"
                          : "smug"
            }
          />
        </div>
      )}
      <div
        className="tv-zone tv-controls"
        data-zone="controls"
        style={zoneStyle("controls", set)}
      >
        {!playing &&
          notices.map((notice) => (
            <p key={notice} role="status" className="tv-notice">
              {notice}
            </p>
          ))}
        {waiting && !playing && notices.length === 0 && (
          <p role="status" className="tv-waiting">
            {waiting}
          </p>
        )}
        <TvControls lobby={props.lobby} />
      </div>
    </div>
  );
}
