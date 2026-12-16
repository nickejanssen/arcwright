export interface LedgerPlayer {
  id: string;
  name: string;
  seat: 1 | 2 | 3 | 4;
  sleuths: number;
  wins: number;
  note?: string;
}

interface AgencyLedgerProps {
  players: LedgerPlayer[];
  // The word for a count, so the caller can say "1 win" and "2 wins".
  labels: {
    sleuths: (count: number) => string;
    wins: (count: number) => string;
  };
}

// One card per player: seat number and name as well as the seat's colour.
export default function AgencyLedger({ players, labels }: AgencyLedgerProps) {
  return (
    <ul className="cf-ledger" data-count={players.length}>
      {players.map((player) => (
        <li
          key={player.id}
          className="cf-ledger-player"
          data-seat={player.seat}
        >
          <span className="cf-ledger-seat">{player.seat}</span>
          <span className="cf-ledger-who">
            <span className="cf-ledger-head">
              <span className="cf-ledger-name">{player.name}</span>
              {player.note && (
                <span className="cf-ledger-note">{player.note}</span>
              )}
            </span>
            <span className="cf-ledger-counts">
              <span>
                <strong>{player.sleuths}</strong>{" "}
                {labels.sleuths(player.sleuths)}
              </span>
              <span>
                <strong>{player.wins}</strong> {labels.wins(player.wins)}
              </span>
            </span>
          </span>
        </li>
      ))}
    </ul>
  );
}
