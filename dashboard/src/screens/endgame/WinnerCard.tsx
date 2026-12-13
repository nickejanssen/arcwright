// Who won the evening and why, on a phone.

import type { RoundState } from "../../api/round";
import { copy } from "../../shell/copy";
import { caseStatus, scoresOf, winReason } from "./outcome";

export default function WinnerCard({
  round,
  me,
}: {
  round: RoundState;
  me: string | undefined;
}) {
  const result = round.closing?.result;
  if (!result || result.winner_deferred) return null;
  const scores = scoresOf(result, round.players);
  const winners = scores.filter((score) => score.won);
  const mine = scores.find((score) => score.id === me);
  const reason = winReason(result, scores);
  const headline = mine?.won
    ? winners.length > 1
      ? copy.endgame.youShare
      : copy.endgame.youWin
    : winners.length > 0
      ? copy.endgame.namesWin(winners.map((score) => score.name))
      : copy.endgame.nobodyWins;
  return (
    <section className="endgame-winner">
      <h1 className="sh-title">{headline}</h1>
      {reason && <p className="sh-line">{reason}</p>}
      <p className="sh-line">{caseStatus(result)}</p>
      <ul className="endgame-scores">
        {scores.map((score) => (
          <li className="endgame-score" key={score.id}>
            <span>{score.name}</span>{" "}
            {score.count !== null && (
              <span className="endgame-mark">
                {copy.endgame.cardCount(score.count, result.report_size)}
              </span>
            )}{" "}
            {score.won && <strong>{copy.endgame.winnerTag}</strong>}
          </li>
        ))}
      </ul>
    </section>
  );
}
