// Screen 19, the Postmortem: the engine's public recap lines, one at a time, in
// the order it gave, each held for its written pause (never less than the
// story's floor).

import { useEffect, useState } from "react";
import { copy } from "../../shell/copy";
import type { SlotProps } from "../../shell/phaseScreens";
import { playCue } from "../../tv/sfx";
import TvLayout from "../../tv/TvLayout";
import { recapLabel, recapLines } from "../round/pageSplit";
import PagedLines from "../round/PagedLines";
import { splitLong } from "../round/pages";
import { TvTitle } from "../round/TvParts";
import { prefersReducedMotion, useStagedLines } from "../round/staging";
import TurnedLines from "../round/TurnedLines";
import { awardsOf } from "./awards";

// Between one award and the next, so each has its own clap.
const AWARD_MS = 1600;

// How many awards have been handed out.
function useAwards(count: number, entry: number | null): number {
  const [given, setGiven] = useState(1);
  useEffect(() => {
    if (count === 0) return undefined;
    playCue("award", `${entry}:0`);
    if (prefersReducedMotion()) {
      setGiven(count);
      return undefined;
    }
    setGiven(1);
    const timers = Array.from({ length: count - 1 }, (_, i) =>
      setTimeout(
        () => {
          setGiven(i + 2);
          playCue("award", `${entry}:${i + 1}`);
        },
        (i + 1) * AWARD_MS,
      ),
    );
    return () => timers.forEach(clearTimeout);
  }, [count, entry]);
  return given;
}

export default function PostmortemTv({ round }: SlotProps) {
  const lines = recapLines(round);
  const awards = awardsOf(round);
  const given = useAwards(awards.length, round.phaseEntry);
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
      tune="M-15"
    >
      <div className="tv-thinking tv-panel">
        {awards.length > 0 && (
          <div
            className="tv-awards"
            aria-label="Awards"
            data-alone={rows.length === 0 || undefined}
          >
            {awards.map((award, i) => (
              <p
                className="tv-award"
                key={award.kind}
                // Keeps its place, so nothing moves as the awards arrive.
                style={i < given ? undefined : { visibility: "hidden" }}
              >
                <strong>{award.title}:</strong> {award.names.join(", ")}
              </p>
            ))}
          </div>
        )}
        {rows.length === 0 ? null : round.hostPaced ? (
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
