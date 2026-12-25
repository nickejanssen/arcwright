// The finds a player has starred, kept on their own phone so a reload keeps
// them. Keyed by game and player: two seats in one browser never share stars.
// A star is the player's own note and is never sent to the engine.

import { useCallback, useEffect, useState } from "react";

const keyFor = (sessionId: string, participantId: string | undefined) =>
  `nightcap:stars:${sessionId}:${participantId ?? ""}`;

function read(key: string): ReadonlySet<string> {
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

export function useStars(
  sessionId: string,
  participantId: string | undefined,
): [ReadonlySet<string>, (conceptId: string) => void] {
  const key = keyFor(sessionId, participantId);
  const [stars, setStars] = useState(() => read(key));
  useEffect(() => setStars(read(key)), [key]);
  const toggle = useCallback(
    (conceptId: string) => {
      setStars((current) => {
        const next = new Set(current);
        if (!current.has(conceptId)) next.add(conceptId);
        else next.delete(conceptId);
        try {
          window.localStorage.setItem(key, JSON.stringify([...next]));
        } catch {
          // Storage is off or full: the star lasts while this screen does.
        }
        return next;
      });
    },
    [key],
  );
  return [stars, toggle];
}
