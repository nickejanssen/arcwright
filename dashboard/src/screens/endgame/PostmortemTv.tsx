// Screen 19, the Postmortem: the engine's public recap lines, one at a time, in
// the order it gave, each held for its written pause (never less than the
// story's floor).

import { copy } from "../../shell/copy";
import type { SlotProps } from "../../shell/phaseScreens";
import TvLayout from "../../tv/TvLayout";
import { recapLabel, recapLines } from "../round/pageSplit";
import PagedLines from "../round/PagedLines";
import { splitLong } from "../round/pages";
import { TvTitle } from "../round/TvParts";
import { useStagedLines } from "../round/staging";
import TurnedLines from "../round/TurnedLines";
import { awardsOf } from "./awards";

export default function PostmortemTv({ round }: SlotProps) {
  const lines = recapLines(round);
  const awards = awardsOf(round);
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
              <span className="tv-speaker">{recapLabel(line)}</span>{" "}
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
      // The recap lines are his voice here; his box speaks only without them.
      vesper={
        lines.length > 0
          ? null
          : round.hostPaced
            ? copy.vesper.postmortem
            : copy.vesper.timedPostmortem
      }
      tune="lobby"
    >
      <div className="tv-thinking tv-panel">
        {awards.length > 0 && (
          <div aria-label="Awards">
            {awards.map((award) => (
              <p className="tv-line" key={award.kind}>
                <strong>{award.title}:</strong> {award.names.join(", ")}
              </p>
            ))}
          </div>
        )}
        {round.hostPaced ? (
          <TurnedLines round={round} />
        ) : (
          <PagedLines
            rows={rows}
            shown={parts.slice(0, shown).flat().length}
            contentKey={contentKey}
          />
        )}
      </div>
    </TvLayout>
  );
}
