// Who the game is waiting for, by the names they typed. The engine decides who;
// this only finds their names.

import type { RoundState } from "../api/round";
import { copy } from "./copy";

export function waitingNames(round: RoundState): string[] {
  return (round.waitingFor ?? []).flatMap((id) => {
    const player = round.players.find((p) => p.participantId === id);
    return player ? [player.name ?? copy.unnamedPlayer] : [];
  });
}

// A long list is shortened, so the line always fits its place on the TV.
export function shortNameList(names: string[]): string[] {
  return names.length <= 2 ? names : [names[0], `${names.length - 1} more`];
}

export function hostName(round: RoundState): string {
  const host = round.players.find((p) => p.isHost);
  return host ? (host.name ?? copy.unnamedPlayer) : copy.host.theHost;
}
