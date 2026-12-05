// Screen 19, the Postmortem: the engine's public recap lines, one at a time, in
// the order it gave, each held for its written pause (never less than the
// story's floor).

import { copy } from "../../shell/copy";
import type { SlotProps } from "../../shell/phaseScreens";
import TvLayout from "../../tv/TvLayout";
import PagedLines from "../round/PagedLines";
import { splitLong } from "../round/pages";
import { TvTitle } from "../round/TvParts";
import { readLines, useStagedLines } from "../round/staging";

export default function PostmortemTv({ round }: SlotProps) {
  const lines = readLines(
    (round.closing?.recap?.lines ?? []).map((line) => {
      const player = round.players.find(
        (item) => item.participantId === line.participant_id,
      );
      return {
        text: line.text,
        speaker: player?.name ?? copy.unnamedPlayer,
        hints: line.hints,
      };
    }),
  );
  const contentKey = `${round.phaseEntry}:${lines.map((line) => line.text).join("|")}`;
  const shown = useStagedLines(lines, contentKey).length;
  // A very long line is set as several, which arrive together.
  const parts = lines.map((line) => splitLong(line.text));
  const rows = lines.flatMap((line, i) =>
    parts[i].map((text, n) => ({
      key: `${i}.${n}:${text}`,
      length: text.length,
      content: (
        <>
          {n === 0 && (
            <>
              <span className="tv-speaker">
                {copy.endgame.toPlayer(line.speaker ?? copy.unnamedPlayer)}
              </span>{" "}
            </>
          )}
          {text}
        </>
      ),
    })),
  );
  return (
    <TvLayout
      round={round}
      title={<TvTitle title={copy.endgame.postmortem} />}
      vesper={copy.vesper.postmortem}
      tune="lobby"
    >
      <div className="tv-thinking tv-panel">
        <PagedLines
          rows={rows}
          shown={parts.slice(0, shown).flat().length}
          contentKey={contentKey}
        />
      </div>
    </TvLayout>
  );
}
