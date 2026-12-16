// The frame every TV screen draws in: a title band, the centre stage, Vesper's
// box bottom left and the controls bottom right. All text sits on a solid
// panel in one of these zones.

import { createContext, useContext, useEffect } from "react";
import type { ReactNode } from "react";
import type { RoundState } from "../api/round";
import { copy } from "../shell/copy";
import { hostName, shortNameList, waitingNames } from "../shell/waiting";
import { playTune } from "./sfx";
import type { Tune } from "./sfx";
import TvControls from "./TvControls";
import { zoneStyle } from "./zones";

// Cut from the approved tutorial picture (T-01).
const VESPER_FACE = "/assets/images/vesper-head.jpg";

// Things the whole TV page needs to say, whatever screen is up.
export const TvNotices = createContext<readonly string[]>([]);

interface Props {
  title?: ReactNode;
  // Sits at the right of the title band: the clock.
  aside?: ReactNode;
  // What Vesper tells the room to do. Null where the stage is already
  // narrating: there is one Vesper voice at a time.
  vesper: string | null;
  // Given for a screen of a running game, so it can name who is awaited.
  round?: RoundState;
  tune?: Tune;
  // True for the room before the game starts, where the TV asks about sound.
  lobby?: boolean;
  className?: string;
  children: ReactNode;
}

export default function TvLayout(props: Props) {
  const notices = useContext(TvNotices);
  const tune = props.tune ?? null;
  useEffect(() => playTune(tune), [tune]);

  const round = props.round;
  let waiting: string | null = null;
  if (round && round.status === "running") {
    if (round.hostPaced) waiting = copy.host.waitingNext(hostName(round));
    else {
      const names = shortNameList(waitingNames(round));
      if (names.length > 0) waiting = copy.waitingFor(names);
    }
  }

  return (
    <div className={`tv-frame${props.className ? ` ${props.className}` : ""}`}>
      <div
        className="tv-zone tv-title-band"
        data-zone="title"
        style={zoneStyle("title")}
      >
        <div className="tv-heading">
          {props.title ?? <span className="tv-brand">{copy.brand}</span>}
        </div>
        {props.aside}
      </div>
      <div
        className="tv-zone tv-stage"
        data-zone="stage"
        style={zoneStyle("stage")}
      >
        {props.children}
      </div>
      {props.vesper !== null && (
        <div
          className="tv-zone tv-host"
          data-zone="host"
          style={zoneStyle("host")}
        >
          <div className="tv-host-badge">
            <div className="tv-host-face">
              <img src={VESPER_FACE} alt="" />
            </div>
            <span className="tv-host-name">{copy.vesper.name}</span>
          </div>
          <p className="tv-host-line" aria-live="polite">
            {props.vesper}
          </p>
        </div>
      )}
      <div
        className="tv-zone tv-controls"
        data-zone="controls"
        style={zoneStyle("controls")}
      >
        {notices.map((notice) => (
          <p key={notice} role="status" className="tv-notice">
            {notice}
          </p>
        ))}
        {waiting && notices.length === 0 && (
          <p role="status" className="tv-waiting">
            {waiting}
          </p>
        )}
        <TvControls lobby={props.lobby} />
      </div>
    </div>
  );
}
