// Screen 17, the Verdict. Who solved it, who won and which rule decided it are
// all the engine's; this screen only stages them: everyone else one at a time in
// seat order, then the winner last and largest (spec 0095).

import { useEffect } from "react";
import type { ReactNode } from "react";
import type { RoundResult } from "../../api/round";
import { copy } from "../../shell/copy";
import type { SlotProps } from "../../shell/phaseScreens";
import TvLayout from "../../tv/TvLayout";
import { playCue } from "../../tv/sfx";
import { TvTitle } from "../round/TvParts";
import { useStagedLines } from "../round/staging";
import { caseStatus, scoresOf, winReason } from "./outcome";

export default function VerdictTv({ round }: SlotProps) {
  const result = round.closing?.result;
  if (result?.winner_deferred) return <Counts round={round} result={result} />;
  return <LegacyVerdict round={round} />;
}

function Counts({
  round,
  result,
}: {
  round: SlotProps["round"];
  result: RoundResult;
}) {
  const solvers = result.players.filter((player) => player.solved).length;
  const scores = scoresOf(result, round.players);
  const line =
    solvers === 1
      ? "Solved. One detective saw it all."
      : solvers > 1
        ? "Solved by more than one of you. Annoying."
        : result.decided_by === "closest_tie"
          ? "Nobody solved it. We have a tie."
          : result.solution_sealed
            ? "They got away. So, who came closest to catching them?"
            : "Let's see how close you came.";
  return (
    <TvLayout
      round={round}
      title={<TvTitle title={copy.endgame.verdict} />}
      vesper={line}
      tune={result.solution_sealed ? "M-14" : "M-12"}
    >
      <section className="tv-panel tv-verdict tv-m4-verdict">
        <p className="tv-m4-status">{caseStatus(result)}</p>
        {scores.some((score) => score.count !== null) && (
          <ul className="tv-report-counts">
            {scores.flatMap((score) =>
              score.count === null
                ? []
                : [
                    <li key={score.id}>
                      <span>{score.name}</span>
                      <strong>
                        {copy.endgame.cardCount(
                          score.count,
                          result.report_size,
                        )}
                      </strong>
                    </li>,
                  ],
            )}
          </ul>
        )}
        {result.decided_by === "closest_tie" && (
          <>
            <p className="tv-m4-status">{winReason(result, scores)}</p>
            <p className="tv-m4-status">{copy.endgame.duelNext}</p>
          </>
        )}
        {result.decided_by === "solver_tie" && (
          <p className="tv-m4-status">{copy.endgame.duelNext}</p>
        )}
      </section>
    </TvLayout>
  );
}

function LegacyVerdict({ round }: Pick<SlotProps, "round">) {
  const result = round.closing?.result ?? null;
  const steps = result ? stepsOf(result, round.players) : [];
  const shown = useStagedLines(
    steps.map(() => ({ text: "", speaker: null, pauseBeforeMs: 0 })),
    `${round.phaseEntry}:${steps.length}`,
  ).length;
  const done = steps.length > 0 && shown >= steps.length;
  useEffect(() => {
    if (done) playCue("stamp");
  }, [done]);
  return (
    <TvLayout
      round={round}
      title={<TvTitle title={copy.endgame.verdict} />}
      vesper={copy.vesper.verdict}
      tune={result ? (result.solution_sealed ? "M-14" : "M-12") : undefined}
    >
      <div className="tv-verdict tv-panel" aria-live="polite">
        {steps.slice(0, shown)}
      </div>
    </TvLayout>
  );
}

function stepsOf(
  result: RoundResult,
  players: SlotProps["round"]["players"],
): ReactNode[] {
  const seats = players.flatMap((player) => {
    const entry = result.players.find(
      (item) => item.participant_id === player.participantId,
    );
    if (!entry) return [];
    const winner = result.winners.find(
      (item) => item.participant_id === player.participantId,
    );
    return [
      {
        id: player.participantId,
        name: player.name ?? copy.unnamedPlayer,
        solved: entry.solved,
        winner,
      },
    ];
  });
  const others = seats
    .filter((seat) => !seat.winner)
    .map((seat) => (
      <p className="tv-line" key={seat.id}>
        {seat.solved
          ? copy.endgame.solved(seat.name)
          : copy.endgame.notSolved(seat.name)}
      </p>
    ));
  const winners = seats.filter((seat) => seat.winner);
  if (result.winners.length === 0) {
    return [
      ...others,
      <p className="tv-verdict-winner" key="nobody">
        {result.solution_sealed ? copy.endgame.gotAway : copy.endgame.nobody}
      </p>,
    ];
  }
  const reason = winReason(result, scoresOf(result, players));
  // Winners land together, so a shared win never names one of them first.
  return [
    ...others,
    <div className="tv-verdict-winners" key="winners">
      {winners.map((seat) => (
        <div key={seat.id}>
          <p className="tv-verdict-winner">
            {result.decided_by === "closest"
              ? copy.endgame.namesWin([seat.name])
              : copy.endgame.solved(seat.name)}
          </p>
          {seat.winner?.proof && (
            <p className="tv-line">
              {copy.endgame.theirProof(seat.winner.proof.label)}
            </p>
          )}
        </div>
      ))}
      {reason && <p className="tv-line">{reason}</p>}
    </div>,
  ];
}
