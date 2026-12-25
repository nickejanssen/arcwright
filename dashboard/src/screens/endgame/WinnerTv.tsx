import { useEffect, useRef, useState } from "react";
import { copy } from "../../shell/copy";
import type { SlotProps } from "../../shell/phaseScreens";
import { playCue } from "../../tv/sfx";
import TvLayout from "../../tv/TvLayout";
import Stamp from "../../shell/Stamp";
import { prefersReducedMotion } from "../round/staging";
import { TvTitle } from "../round/TvParts";
import { caseStamp, caseStatus, scoresOf, winReason } from "./outcome";

export default function WinnerTv({ round }: SlotProps) {
  const result = round.closing?.result;
  const ready = Boolean(result && !result.winner_deferred);
  // The stamp comes down on the sound's thud: at once when solved, after the
  // door has creaked when they got away, and at once with no sound at all.
  const label = ready && result ? caseStamp(result) : null;
  const thudAt = useRef<number | null>(null);
  const [stamped, setStamped] = useState(false);
  useEffect(() => {
    if (label === null) return undefined;
    thudAt.current ??=
      Date.now() +
      playCue(
        label === "SOLVED" ? "solved" : "unsolved",
        `${round.phaseEntry}`,
      );
    const wait = thudAt.current - Date.now();
    if (wait <= 0 || prefersReducedMotion()) {
      setStamped(true);
      return undefined;
    }
    const timer = setTimeout(() => setStamped(true), wait);
    return () => clearTimeout(timer);
  }, [label, round.phaseEntry]);
  const scores = result ? scoresOf(result, round.players) : [];
  const winners = scores.filter((score) => score.won);
  const others = scores.filter((score) => !score.won && score.count !== null);
  const why = result ? winReason(result, scores) : null;
  const reason = result?.decided_by;
  const line =
    reason === "duel"
      ? copy.endgame.duelWinner
      : reason === "duel_shared"
        ? copy.endgame.duelShared
        : reason === "duel_unavailable"
          ? copy.endgame.duelUnavailable
          : reason === "closest"
            ? "Nobody solved it. But one of you came closest."
            : reason === "no_solver"
              ? "The case would like it known that it isn't gloating. It is, a bit."
              : copy.vesper.verdict;
  const title =
    winners.length > 1
      ? copy.endgame.eveningShared
      : copy.endgame.eveningWinner;
  return (
    <TvLayout
      round={round}
      title={<TvTitle title={title} />}
      vesper={line}
      tune={
        ready && !result?.solution_sealed && winners.length > 0
          ? "M-13"
          : undefined
      }
    >
      <section className="tv-panel tv-verdict tv-m4-winner" aria-live="polite">
        {ready && result && (
          <>
            <div style={stamped ? undefined : { visibility: "hidden" }}>
              <Stamp
                key={String(stamped)}
                label={caseStamp(result)}
                size="l"
                animate={stamped}
              />
            </div>
            {winners.length > 0 ? (
              winners.map((score) => (
                <p className="tv-m4-winner-name" key={score.id}>
                  {score.name}
                  {score.count !== null &&
                    ` · ${copy.endgame.cardCount(score.count, result.report_size)}`}
                </p>
              ))
            ) : (
              <p className="tv-m4-winner-name">{copy.endgame.nobodyWins}</p>
            )}
            {why && <p className="tv-m4-status">{why}</p>}
            {others.length > 0 && (
              <p className="tv-m4-status">
                {others
                  .map(
                    (score) =>
                      `${score.name} ${copy.endgame.cardCount(score.count!, result.report_size)}`,
                  )
                  .join(" · ")}
              </p>
            )}
            {/* The stamp already says whether the case was solved. */}
            {result.solution_sealed && (
              <p className="tv-m4-status">
                {caseStatus(result)}. {copy.endgame.rematch}
              </p>
            )}
          </>
        )}
      </section>
    </TvLayout>
  );
}
