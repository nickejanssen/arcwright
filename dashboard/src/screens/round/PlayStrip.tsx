// What the TV shows around a mini-game while it is played: the clock and one
// strip of players. The game reports its scores, its clock and Vesper's lines
// as events; it draws none of them itself.

import { useEffect, useRef, useState } from "react";
import type { RefObject } from "react";

import type { RoundPlayer } from "../../api/round";
import { holdSeats } from "../../mini-game-kit/fx";
import type { TvScore } from "../../mini-game-kit/fx";
import { copy } from "../../shell/copy";

// Long enough to read a line across the room; then the band is quiet again.
export const QUIP_MS = 6000;

interface Clock {
  text: string;
  hurry: boolean;
}

// Keeps a game's player colours the same as the strip's: use as the ref of an
// element around the game.
export function seatsRef(players: RoundPlayer[]) {
  return (element: Element | null) =>
    holdSeats(
      element,
      players.map((player) => player.participantId),
    );
}

export function useGameReports(stage: RefObject<HTMLElement | null>) {
  // The last line stays known, for the bigger bar at the result.
  const [said, setSaid] = useState("");
  const [quip, setQuip] = useState<string | null>(null);
  const [scores, setScores] = useState<TvScore[]>([]);
  const [clock, setClock] = useState<Clock | null>(null);
  const last = useRef("");
  useEffect(() => {
    const panel = stage.current;
    if (!panel) return;
    let quiet: ReturnType<typeof setTimeout> | undefined;
    const say = (event: Event) => {
      const line = (event as CustomEvent<string>).detail;
      setSaid(line);
      setQuip(line || null);
      clearTimeout(quiet);
      if (line) quiet = setTimeout(() => setQuip(null), QUIP_MS);
    };
    // Games report on every frame, so only a change redraws the strip.
    const score = (event: Event) => {
      const next = (event as CustomEvent<TvScore[]>).detail;
      const key = JSON.stringify(next);
      if (key === last.current) return;
      last.current = key;
      setScores(next);
    };
    const tick = (event: Event) => {
      const next = (event as CustomEvent<Clock>).detail;
      setClock((now) =>
        now?.text === next.text && now.hurry === next.hurry ? now : next,
      );
    };
    panel.addEventListener("mini-game-say", say);
    panel.addEventListener("mini-game-scores", score);
    panel.addEventListener("mini-game-clock", tick);
    return () => {
      clearTimeout(quiet);
      panel.removeEventListener("mini-game-say", say);
      panel.removeEventListener("mini-game-scores", score);
      panel.removeEventListener("mini-game-clock", tick);
    };
  }, [stage]);
  return { said, quip, scores, clock };
}

export function PlayClock({ clock }: { clock: Clock | null }) {
  if (!clock?.text) return null;
  return (
    <p
      className="tv-play-clock"
      data-hurry={clock.hurry || undefined}
      aria-label={copy.round.timeRemaining}
    >
      {clock.text}
    </p>
  );
}

export function PlayStrip({
  players,
  scores,
}: {
  players: RoundPlayer[];
  scores: TvScore[];
}) {
  return (
    <ul className="tv-play-strip" data-count={players.length}>
      {players.map((player, index) => {
        const entry = scores.find((score) => score.id === player.participantId);
        const name = player.name ?? copy.unnamedPlayer;
        return (
          <li
            key={player.participantId}
            className="tv-play-player"
            data-seat={index + 1}
            data-lead={entry?.lead || undefined}
          >
            <div className="tv-play-who">
              <span
                className="tv-play-name"
                data-long={name.length > 9 || undefined}
              >
                {entry?.lead ? `★ ${name}` : name}
              </span>
              {entry?.note && (
                <span className="tv-play-note">{entry.note}</span>
              )}
            </div>
            <div className="tv-play-tally">
              {entry && (
                // A new score is a new element, so its pop plays again.
                <span key={entry.score} className="tv-play-score">
                  {entry.score}
                  {entry.of !== undefined && <small>/{entry.of}</small>}
                </span>
              )}
              {player.budget != null && (
                <span className="tv-play-sleuths">
                  {copy.round.sleuths(player.budget)}
                </span>
              )}
            </div>
          </li>
        );
      })}
    </ul>
  );
}
