import type { RoundState } from "../../api/round";
import { copy } from "../../shell/copy";

const titles = {
  investigations_used: "The indefatigable investigator",
  subjects_looked_into: "Most ground covered",
  investigations_left: "The careful spender",
} as const;

export function awardsOf(round: RoundState) {
  return (round.closing?.recap?.awards ?? []).map((award) => ({
    kind: award.kind,
    title: titles[award.kind],
    participants: award.participants,
    names: award.participants.map(
      (id) =>
        round.players.find((player) => player.participantId === id)?.name ??
        copy.unnamedPlayer,
    ),
  }));
}
