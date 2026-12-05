// Screen 6, the TV in thinking time: the round title, a large clock, the
// order to sleuth, and who is ready. No scene lines, no menu and no count of
// anyone's sleuths; the TV reads no route of its own here. In the last minute
// the host nudges.

import type { SlotProps } from "../../shell/phaseScreens";
import { useNudge } from "../../shell/clock";
import { copy } from "../../shell/copy";
import TvLayout from "../../tv/TvLayout";
import { ReadyList, TvClock, TvTitle } from "./TvParts";

export default function ThinkingTv({ round }: SlotProps) {
  const nudge = useNudge(round);
  return (
    <TvLayout
      round={round}
      title={<TvTitle title={round.beatName} />}
      aside={
        <TvClock
          seconds={round.secondsLeft}
          running={round.status === "running"}
        />
      }
      vesper={nudge ? copy.vesper.choicesNudge : copy.vesper.choices}
      tune="band"
    >
      <div className="tv-thinking tv-panel">
        <p className="tv-prompt">{copy.round.investigateOnPhones}</p>
        <ReadyList players={round.players} />
      </div>
    </TvLayout>
  );
}
