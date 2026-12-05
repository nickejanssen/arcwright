// The frame every TV screen draws in: a title band, the centre stage, Vesper's
// box bottom left and the controls bottom right. All text sits on a solid
// panel in one of these zones.

import { createContext, useContext, useEffect } from "react";
import type { ReactNode } from "react";
import Art from "../art/Art";
import { VESPER_BADGE_SVG } from "../art/vesper";
import type { RoundState } from "../api/round";
import { copy } from "../shell/copy";
import { hostName, shortNameList, waitingNames } from "../shell/waiting";
import { playTune } from "./sfx";
import type { Tune } from "./sfx";
import TvControls from "./TvControls";
import { zoneStyle } from "./zones";

// Things the whole TV page needs to say, whatever screen is up.
export const TvNotices = createContext<readonly string[]>([]);

interface Props {
  title?: ReactNode;
  // Sits at the right of the title band: the clock.
  aside?: ReactNode;
  // What Vesper tells the room to do.
  vesper: string;
  // Given for a screen of a running game, so it can name who is awaited.
  round?: RoundState;
  tune?: Tune;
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
      <div
        className="tv-zone tv-host"
        data-zone="host"
        style={zoneStyle("host")}
      >
        <div className="tv-host-badge">
          <Art svg={VESPER_BADGE_SVG} className="tv-host-face" />
          <span className="tv-host-name">{copy.vesper.name}</span>
        </div>
        <p className="tv-host-line" aria-live="polite">
          {props.vesper}
        </p>
      </div>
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
        <TvControls />
      </div>
    </div>
  );
}
