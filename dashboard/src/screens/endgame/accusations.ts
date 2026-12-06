import type { RoundState } from "../../api/round";
import { copy } from "../../shell/copy";

export function accusationRows(round: RoundState) {
  const answers = round.closing?.reveal?.players ?? [];
  return round.players.flatMap((player) => {
    const answer = answers.find(
      (item) => item.participant_id === player.participantId,
    )?.answer;
    return answer
      ? [
          {
            id: player.participantId,
            name: player.name ?? copy.unnamedPlayer,
            answer: answer.label,
          },
        ]
      : [];
  });
}
