// How an ending is worded, from what the engine decided: who won and why, and
// each player's score. Nothing here works out a winner.

import type { RoundResult, RoundState } from "../../api/round";
import { copy } from "../../shell/copy";

export interface Score {
  id: string;
  name: string;
  count: number | null;
  won: boolean;
}

// Seat order, which never depends on who was right.
export function scoresOf(
  result: RoundResult,
  players: RoundState["players"],
): Score[] {
  const winners = new Set(result.winners.map((w) => w.participant_id));
  return players.flatMap((player) => {
    const entry = result.players.find(
      (item) => item.participant_id === player.participantId,
    );
    return entry
      ? [
          {
            id: player.participantId,
            name: player.name ?? copy.unnamedPlayer,
            count: result.solution_sealed
              ? null
              : (entry.correct_count ?? null),
            won: winners.has(player.participantId),
          },
        ]
      : [];
  });
}

// The one sentence that says why the evening went the way it did.
export function winReason(result: RoundResult, scores: Score[]): string | null {
  const first = scores.find((score) => score.won);
  switch (result.decided_by) {
    case "only_solver":
      return first
        ? copy.endgame.onlySolver(first.name, result.report_size)
        : null;
    case "mini_game_wins":
      return first ? copy.endgame.wonMore(first.name) : null;
    case "mini_game_placings":
      return first ? copy.endgame.placedHigher(first.name) : null;
    case "shared":
      return copy.endgame.sharedWin;
    case "closest":
      return result.solution_sealed && first
        ? `${first.name} came closest.`
        : first && first.count !== null
          ? copy.endgame.closestWin(first.name, first.count, result.report_size)
          : null;
    case "closest_tie":
      return copy.endgame.tiedOnCards;
    case "duel":
      return first ? copy.endgame.duelWonBy(first.name) : null;
    case "duel_shared":
      return copy.endgame.duelTiedTwice;
    case "duel_unavailable":
      return copy.endgame.duelUnavailable;
    case "no_solver":
      return result.solution_sealed && result.closest_wins
        ? "Nobody came close enough."
        : result.closest_wins
          ? copy.endgame.noneCloseEnough
          : copy.endgame.noOneSolved;
    default:
      return null;
  }
}

// Solved, unsolved, or unsolved with the answer kept back.
export function caseStatus(result: RoundResult): string {
  if (result.solution_sealed) return copy.endgame.gotAway;
  return result.players.some((player) => player.solved)
    ? copy.endgame.caseSolved
    : copy.endgame.caseUnsolved;
}

// The answer may be revealed even though no player solved the whole case.
export function caseStamp(result: RoundResult): string {
  if (result.solution_sealed) return "CASE STILL OPEN";
  return result.players.some((player) => player.solved)
    ? "SOLVED"
    : "CASE UNSOLVED";
}
