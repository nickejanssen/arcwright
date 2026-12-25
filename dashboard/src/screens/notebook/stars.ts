// The finds a player has starred, kept on their own phone so a reload keeps
// them. Keyed by game and player: two seats in one browser never share stars.
// A star is the player's own note and is never sent to the engine. Every screen
// showing stars hears of a change: the report and the notebook are both mounted.

import { useCallback, useEffect, useState } from "react";

const keyFor = (sessionId: string, participantId: string | undefined) =>
  `nightcap:stars:${sessionId}:${participantId ?? ""}`;

// Stars the phone's storage refused: they last as long as the page does.
const unsaved = new Map<string, ReadonlySet<string>>();
const screens = new Set<() => void>();

function read(key: string): ReadonlySet<string> {
  const held = unsaved.get(key);
  if (held) return held;
  try {
    const saved: unknown = JSON.parse(
      window.localStorage.getItem(key) ?? "null",
    );
    return new Set(
      Array.isArray(saved) ? saved.filter((id) => typeof id === "string") : [],
    );
  } catch {
    return new Set();
  }
}

function write(key: string, stars: ReadonlySet<string>) {
  try {
    window.localStorage.setItem(key, JSON.stringify([...stars]));
    unsaved.delete(key);
  } catch {
    // Storage is off or full.
    unsaved.set(key, stars);
  }
  screens.forEach((show) => show());
}

export function useStars(
  sessionId: string,
  participantId: string | undefined,
): [ReadonlySet<string>, (conceptId: string) => void] {
  const key = keyFor(sessionId, participantId);
  const [stars, setStars] = useState(() => read(key));
  useEffect(() => {
    const show = () => setStars(read(key));
    show();
    screens.add(show);
    return () => {
      screens.delete(show);
    };
  }, [key]);
  const toggle = useCallback(
    (conceptId: string) => {
      const next = new Set(read(key));
      if (!next.delete(conceptId)) next.add(conceptId);
      write(key, next);
    },
    [key],
  );
  return [stars, toggle];
}
