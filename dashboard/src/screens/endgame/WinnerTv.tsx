import { useEffect } from "react";
import { copy } from "../../shell/copy";
import type { SlotProps } from "../../shell/phaseScreens";
import { playCue } from "../../tv/sfx";
import TvLayout from "../../tv/TvLayout";
import { TvTitle } from "../round/TvParts";

export default function WinnerTv({ round }: SlotProps) {
  const result = round.closing?.result;
  const ready = Boolean(result && !result.winner_deferred);
  useEffect(() => {
    if (ready) playCue("stamp");
  }, [ready]);
  const winnerIds = new Set(
    result?.winners.map((player) => player.participant_id),
  );
  const winners = round.players.filter((player) =>
    winnerIds.has(player.participantId),
  );
  const solved = result?.players.some((player) => player.solved);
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
      tune="truth"
    >
      <section className="tv-panel tv-verdict tv-m4-winner" aria-live="polite">
        {ready && (
          <>
            {winners.length > 0 ? (
              winners.map((player) => (
                <p className="tv-m4-winner-name" key={player.participantId}>
                  {player.name ?? copy.unnamedPlayer}
                </p>
              ))
            ) : (
              <p className="tv-m4-winner-name">{copy.endgame.nobodyWins}</p>
            )}
            <p className="tv-m4-status">
              {solved ? copy.endgame.caseSolved : copy.endgame.caseUnsolved}
            </p>
          </>
        )}
      </section>
    </TvLayout>
  );
}
