// Screen 16, Last Call on the TV: the clock, the order, and who has locked a
// report. Never what is in one. The rules come first.

import type { SlotProps } from "../../shell/phaseScreens";
import { useNudge } from "../../shell/clock";
import { copy } from "../../shell/copy";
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
      tune="tension"
    >
      <div className="tv-thinking tv-panel">
        <p className="tv-prompt">{copy.endgame.lastCallPrompt}</p>
        <ul className="tv-ready-list">
          {round.players.map((player) => (
            <li
              key={player.participantId}
              className={`tv-ready-item${player.locked ? " tv-ready-in" : ""}`}
            >
              <span aria-hidden="true" className="tv-mark">
                {player.locked ? "✓" : "○"}
              </span>{" "}
              <span>{player.name ?? copy.unnamedPlayer}</span>{" "}
              <span className="tv-ready-word">
                {player.locked ? copy.endgame.locked : copy.endgame.notLocked}
              </span>
            </li>
          ))}
        </ul>
      </div>
    </TvLayout>
  );
}
