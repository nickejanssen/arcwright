// Screen 16, Last Call on the TV: the clock, the order, and who has locked a
// report. Never what is in one. The rules come first.

import type { SlotProps } from "../../shell/phaseScreens";
import { useNudge } from "../../shell/clock";
import { copy } from "../../shell/copy";
import { Backdrop } from "../../tv/Media";
import TvLayout from "../../tv/TvLayout";
import BriefingTv from "../briefing/BriefingTv";
import { TvClock, TvTitle } from "../round/TvParts";

export default function LastCallTv({ round }: SlotProps) {
  if (round.briefing) return <BriefingTv round={round} />;
  return <Writing round={round} />;
}

function Writing({ round }: Pick<SlotProps, "round">) {
  const nudge = useNudge(round);
  return (
    <TvLayout
      round={round}
      title={<TvTitle title={copy.endgame.lastCall} />}
      aside={
        <TvClock
          seconds={round.secondsLeft}
          running={round.status === "running"}
        />
      }
      vesper={nudge ? copy.vesper.lastCallNudge : copy.vesper.lastCall}
      tune="M-11"
    >
      <div className="tv-thinking tv-panel tv-story">
        <Backdrop code="R-01" spare="B-05" />
        <p className="tv-prompt">{copy.endgame.lastCallPrompt}</p>
        <ul className="tv-reports">
          {round.players.map((player) => (
            <li
              key={player.participantId}
              className="tv-report"
              data-sealed={player.locked || undefined}
            >
              <span className="tv-report-name">
                {player.name ?? copy.unnamedPlayer}
              </span>{" "}
              <span className="tv-report-state">
                <span aria-hidden="true">{player.locked ? "✓" : "○"}</span>{" "}
                {player.locked ? copy.endgame.locked : copy.endgame.notLocked}
              </span>
            </li>
          ))}
        </ul>
      </div>
    </TvLayout>
  );
}
