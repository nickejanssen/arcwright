// Screen 4, the TV story (scene and bridge): the round title, the written lines
// one at a time, a clock, and who is ready. A long timed story turns its own
// pages; the ending, which the host paces, turns only on the host's tap. The lines are written by a person
// and shown as text. The TV holds no sign-in and reads only the room view the
// feed already holds.

import { useMemo } from "react";
import type { SlotProps } from "../../shell/phaseScreens";
import { copy } from "../../shell/copy";
import TvLayout from "../../tv/TvLayout";
import PagedLines from "./PagedLines";
import { splitLong } from "./pages";
import { readLines, useStagedLines } from "./staging";
import TurnedLines from "./TurnedLines";
import { ReadyList, TvClock, TvTitle } from "./TvParts";

export default function StoryTv({ round }: SlotProps) {
  const lines = useMemo(() => readLines(round.lines), [round.lines]);
  const phaseKey = `${round.phaseEntry ?? "none"}:${lines.map((l) => l.text).join("|")}`;
  const shown = useStagedLines(lines, phaseKey).length;
  // A very long line is set as several, which arrive together.
  const parts = lines.map((line) => splitLong(line.text));
  const rows = lines.flatMap((line, i) =>
    parts[i].map((text, n) => ({
      key: `${i}.${n}:${text}`,
      length: text.length,
      content: (
        <>
          {n === 0 && line.speaker && (
            <>
              <span className="tv-speaker">
                {copy.round.speaker(line.speaker)}
              </span>{" "}
            </>
          )}
          {text}
        </>
      ),
    })),
  );
  const arrived = parts.slice(0, shown).flat().length;

  // A story the host moves on by hand is the ending being told.
  const ending = Boolean(round.hostPaced);
  return (
    <TvLayout
      round={round}
      title={<TvTitle title={round.beatName} />}
      aside={
        ending ? null : (
          <TvClock
            seconds={round.secondsLeft}
            running={round.status === "running"}
          />
        )
      }
      vesper={ending ? copy.vesper.truth : copy.vesper.story}
      tune={ending ? "truth" : "lobby"}
    >
      <div className="tv-story tv-panel">
        {ending ? (
          <TurnedLines round={round} />
        ) : (
          <PagedLines rows={rows} shown={arrived} contentKey={phaseKey} />
        )}
        {!ending && <ReadyList players={round.players} />}
      </div>
    </TvLayout>
  );
}
