// Pieces the TV's round screens share: the round title, the clock and the
// ready list. They show what the room view says and nothing from a menu, a
// notebook or a theory.

import type { RoundPlayer, RoundState } from "../../api/round";
import { formatClock, useCountdown } from "../../shell/clock";
import { copy } from "../../shell/copy";
import AgencyLedger from "../../shell/AgencyLedger";
import type { LedgerPlayer } from "../../shell/AgencyLedger";

export function RoundLedger({ players }: { players: RoundPlayer[] }) {
  const seats = [1, 2, 3, 4] as const;
  if (
    players.length === 0 ||
    players.length > seats.length ||
    players.some((p) => p.budget == null || p.wins == null)
  )
    return null;
  const ledger: LedgerPlayer[] = players.map((p, i) => ({
    id: p.participantId,
    name: p.name ?? copy.unnamedPlayer,
    seat: seats[i],
    sleuths: p.budget!,
    wins: p.wins!,
  }));
  return (
    <AgencyLedger
      players={ledger}
      labels={{
        sleuths: (n) => (n === 1 ? "sleuth" : "sleuths"),
        wins: (n) => (n === 1 ? "win" : "wins"),
      }}
    />
  );
}

export function nextGameTitle(gameId: string) {
  if (gameId === "lock-race") return "The Lock Race";
  return gameId
    .split("-")
    .map((word) =>
      ["and", "of", "the"].includes(word)
        ? word
        : word.charAt(0).toUpperCase() + word.slice(1),
    )
    .join(" ");
}

export function roundCardNumber(round: RoundState): number | null {
  const match =
    round.phase === "scene" && /^Round ([1-4])$/.exec(round.beatName ?? "");
  return match ? Number(match[1]) : null;
}

export function TvTitle({ title }: { title: string | null }) {
  if (!title) return null;
  return <h1 className="tv-round-title">{title}</h1>;
}

export function TvClock({
  seconds,
  running,
}: {
  seconds: number | null;
  running: boolean;
}) {
  const shown = useCountdown(seconds, running);
  if (shown === null) return null;
  return <p className="tv-clock">{formatClock(shown)}</p>;
}

// Each player is shown by name, a mark and a word, so ready is never told by
// colour alone. The players come in the order the engine gave.
export function ReadyList({ players }: { players: RoundPlayer[] }) {
  if (players.length === 0) return null;
  return (
    <div className="tv-ready">
      <span className="tv-ready-label">{copy.round.ready}</span>{" "}
      <ul className="tv-ready-list">
        {players.map((p) => (
          <li
            key={p.participantId}
            className={`tv-ready-item${p.ready ? " tv-ready-in" : ""}`}
          >
            <span aria-hidden="true" className="tv-mark">
              {p.ready ? "✓" : "○"}
            </span>{" "}
            <span className="tv-ready-name">
              {p.name ?? copy.unnamedPlayer}
            </span>{" "}
            <span className="tv-ready-word">
              {p.ready ? copy.round.readyWord : copy.round.notReadyWord}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
