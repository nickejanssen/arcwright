import { useEffect } from "react";
import { copy } from "../../shell/copy";
import type { SlotProps } from "../../shell/phaseScreens";
import { playCue } from "../../tv/sfx";
import TvLayout from "../../tv/TvLayout";
import Stamp from "../../shell/Stamp";
import { TvTitle } from "../round/TvParts";
import { caseStamp, caseStatus, scoresOf, winReason } from "./outcome";

export default function WinnerTv({ round }: SlotProps) {
  const result = round.closing?.result;
  const ready = Boolean(result && !result.winner_deferred);
  useEffect(() => {
    if (ready) playCue("stamp");
  }, [ready]);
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
            <Stamp label={caseStamp(result)} size="l" />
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
            <p className="tv-m4-status">
              {caseStatus(result)}
              {result.solution_sealed && `. ${copy.endgame.rematch}`}
            </p>
          </>
        )}
      </section>
    </TvLayout>
  );
}
