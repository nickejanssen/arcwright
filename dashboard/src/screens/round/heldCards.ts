// Which shared finds the TV is showing (AW-410). A card stays up for at least
// the reading time of its words before a newer one may take its place, so three
// quick taps cannot flash a find past the room. The engine lists cards oldest
// first (engine/session/site_plan.py), and that order is kept as given.

import { useEffect, useRef, useState } from "react";
import type { RoundState } from "../../api/round";
import { dwellMs } from "./pages";

export type SharedCard = NonNullable<RoundState["plan"]>["cards"][number];

export interface Held {
  slots: Array<{ seq: number; since: number }>;
  // The highest number ever put up: anything above it is still waiting.
  seen: number;
}

const cardDwell = (card: SharedCard) =>
  dwellMs(card.found.map((f) => f.name ?? f.label).join("; ").length);

// A screen that opens (or reloads) shows the newest at once.
export function startHeld(
  cards: readonly SharedCard[],
  room: number,
  now: number,
): Held {
  const newest = Math.max(0, ...cards.map((c) => c.seq));
  return {
    slots: cards
      .filter((c) => c.seq > newest - room)
      .map((c) => ({ seq: c.seq, since: now })),
    seen: newest,
  };
}

// Puts waiting cards up, oldest first. `waitMs` is when to look again.
export function advanceHeld(
  held: Held,
  cards: readonly SharedCard[],
  room: number,
  now: number,
): { held: Held; waitMs: number | null } {
  const bySeq = new Map(cards.map((c) => [c.seq, c]));
  let slots = held.slots.filter((s) => bySeq.has(s.seq));
  let seen = held.seen;
  let waitMs: number | null = null;
  const waiting = cards.filter((c) => c.seq > seen);
  for (const card of waiting) {
    if (slots.length >= room) {
      const oldest = slots.reduce((a, b) => (b.since < a.since ? b : a));
      const msToGo = oldest.since + cardDwell(bySeq.get(oldest.seq)!) - now;
      if (msToGo > 0) {
        waitMs = msToGo;
        break;
      }
      slots = slots.filter((s) => s !== oldest);
    }
    slots = [...slots, { seq: card.seq, since: now }];
    seen = card.seq;
  }
  const changed = seen !== held.seen || slots.length !== held.slots.length;
  return { held: changed ? { slots, seen } : held, waitMs };
}

// While a reaction has the screen only the newest card stays in view. The
// others keep the reading time they have had and get no more until they are back.
export function resumeHeld(held: Held, pausedAt: number, now: number): Held {
  const inView = Math.max(0, ...held.slots.map((s) => s.seq));
  return {
    ...held,
    slots: held.slots.map((s) =>
      s.seq === inView ? s : { ...s, since: s.since + (now - pausedAt) },
    ),
  };
}

export function useHeldCards(
  cards: readonly SharedCard[],
  room: number,
  paused: boolean,
): { up: SharedCard[]; everUp: number; newestUp: number } {
  const [held, setHeld] = useState(() => startHeld(cards, room, Date.now()));
  const [tick, setTick] = useState(0);
  const pausedAt = useRef<number | null>(null);

  useEffect(() => {
    if (paused) {
      pausedAt.current ??= Date.now();
      return undefined;
    }
    let current = held;
    if (pausedAt.current !== null) {
      current = resumeHeld(held, pausedAt.current, Date.now());
      pausedAt.current = null;
    }
    const next = advanceHeld(current, cards, room, Date.now());
    if (next.held !== held) setHeld(next.held);
    if (next.waitMs === null) return undefined;
    const timer = setTimeout(() => setTick((n) => n + 1), next.waitMs + 20);
    return () => clearTimeout(timer);
  }, [cards, room, paused, held, tick]);

  const onScreen = new Set(held.slots.map((s) => s.seq));
  return {
    up: cards.filter((c) => onScreen.has(c.seq)),
    // Cards that have had their turn, on screen still or not; a waiting card
    // is not one of them.
    everUp: cards.filter((c) => c.seq <= held.seen).length,
    newestUp: held.seen,
  };
}
