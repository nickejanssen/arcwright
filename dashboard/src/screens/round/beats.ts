// What the TV shows the room during a search, one beat at a time (AW-462 N2):
// who has gone where, a find somebody shows, a person who squirmed. Each beat
// stays up long enough to read, the next waits its turn, and when nothing
// happens the house brings something up by itself, so the screen is never still
// for long. Everything here comes from the public plan.

import { useEffect, useState } from "react";
import type {
  PlanCard,
  PlanPlace,
  PlanSquirm,
  PlanWhereabouts,
  RoundState,
} from "../../api/round";
import { dwellMs } from "./pages";

type Plan = NonNullable<RoundState["plan"]>;

export type Beat =
  | { kind: "moves"; moves: PlanWhereabouts[] }
  | { kind: "squirm"; squirm: PlanSquirm }
  | { kind: "shared"; card: PlanCard }
  // A place nobody has searched, when nothing else is going on.
  | { kind: "quiet"; place: PlanPlace };

// The newest of each that has had its turn.
export interface Played {
  moves: number;
  cards: number;
  squirms: number;
}

// The most agents one beat names: what fits beside the map.
const TOGETHER = 4;
const MOVE_MS = 5000;
// More for each agent after the first, who has to be read too.
const MOVE_EXTRA_MS = 1000;
const SQUIRM_MS = 7000;
const QUIET_MS = 5000;
// With a quiet beat's five seconds, something new about every 20 seconds.
export const REST_MS = 15_000;

const highest = (items: ReadonlyArray<{ seq: number }> | undefined) =>
  Math.max(0, ...(items ?? []).map((item) => item.seq));

export const allPlayed = (plan: Plan): Played => ({
  moves: highest(plan.whereabouts),
  cards: highest(plan.cards),
  squirms: highest(plan.squirms),
});

export function holdMs(beat: Beat): number {
  if (beat.kind === "moves")
    return MOVE_MS + MOVE_EXTRA_MS * (beat.moves.length - 1);
  if (beat.kind === "squirm") return SQUIRM_MS;
  if (beat.kind === "quiet") return QUIET_MS;
  return dwellMs(
    beat.card.found.map((f) => f.name ?? f.label).join("; ").length,
  );
}

// The moves the TV can tell: to a place this round's map marks. An agent's last
// place may be one from an earlier round, which has no name or pin here.
function onTheMap(plan: Plan): PlanWhereabouts[] {
  const places = new Set(plan.places.map((place) => place.subjectId));
  return (plan.whereabouts ?? []).filter((move) => places.has(move.subjectId));
}

// The next thing that has happened, or null, in the order the engine sent it.
// Two of a kind never follow each other while something else waits, so a busy
// table cannot crowd out a find.
export function nextEvent(
  plan: Plan,
  played: Played,
  last: Beat["kind"] | null,
): Beat | null {
  const moves = onTheMap(plan)
    .filter((move) => move.seq > played.moves)
    .slice(0, TOGETHER);
  const card = plan.cards.find((c) => c.seq > played.cards);
  const squirm = (plan.squirms ?? []).find((s) => s.seq > played.squirms);
  const waiting: Beat[] = [];
  if (moves.length > 0) waiting.push({ kind: "moves", moves });
  if (card) waiting.push({ kind: "shared", card });
  if (squirm) waiting.push({ kind: "squirm", squirm });
  return waiting.find((beat) => beat.kind !== last) ?? waiting[0] ?? null;
}

// What the house brings up when nothing is happening: in turn, a place nobody
// has searched, a find already on the table, and where somebody is. `turns`
// counts how often each has been brought up; the least shown goes next.
export type Turns = readonly [number, number, number];

export function houseBeat(
  plan: Plan,
  turns: Turns,
): { beat: Beat; turns: Turns } | null {
  const pick = <T>(items: readonly T[], turn: number): T | undefined =>
    items[turn % items.length];
  const place = pick(
    plan.places.filter((p) => !p.searched && p.visitors.length === 0),
    turns[0],
  );
  const card = pick(plan.cards, turns[1]);
  const move = pick(onTheMap(plan), turns[2]);
  const beats: Array<Beat | null> = [
    place ? { kind: "quiet", place } : null,
    card ? { kind: "shared", card } : null,
    move ? { kind: "moves", moves: [move] } : null,
  ];
  let next = -1;
  beats.forEach((beat, i) => {
    if (beat && (next < 0 || turns[i] < turns[next])) next = i;
  });
  if (next < 0) return null;
  return {
    beat: beats[next]!,
    turns: turns.map((n, i) => (i === next ? n + 1 : n)) as unknown as Turns,
  };
}

export function played(before: Played, beat: Beat): Played {
  if (beat.kind === "moves")
    return { ...before, moves: Math.max(before.moves, highest(beat.moves)) };
  if (beat.kind === "shared")
    return { ...before, cards: Math.max(before.cards, beat.card.seq) };
  if (beat.kind === "squirm")
    return { ...before, squirms: Math.max(before.squirms, beat.squirm.seq) };
  return before;
}

interface Stage {
  beat: Beat | null;
  // True for something that has just happened, not something brought up again.
  fresh: boolean;
  since: number;
  played: Played;
  last: Beat["kind"] | null;
  turns: Turns;
  // Where the map has each agent, and where it had them before this beat.
  stood: Stood;
  before: Stood;
}

type Stood = ReadonlyMap<string, string>;

const whereabouts = (moves: readonly PlanWhereabouts[] | undefined): Stood =>
  new Map((moves ?? []).map((move) => [move.participantId, move.subjectId]));

// A screen that opens or reloads plays nothing that was already there.
export function useBeats(plan: Plan, running: boolean) {
  const [stage, setStage] = useState<Stage>(() => ({
    beat: null,
    fresh: false,
    since: Date.now(),
    played: allPlayed(plan),
    last: null,
    turns: [0, 0, 0],
    stood: whereabouts(plan.whereabouts),
    before: whereabouts(plan.whereabouts),
  }));
  const [look, lookAgain] = useState(0);
  useEffect(() => {
    if (!running) return undefined;
    const now = Date.now();
    const wait = (ms: number) => {
      const timer = setTimeout(() => lookAgain((n) => n + 1), ms);
      return () => clearTimeout(timer);
    };
    const up = stage.beat;
    if (up) {
      const still = stage.since + holdMs(up) - now;
      if (still > 0) return wait(still);
    }
    const event = nextEvent(plan, stage.played, stage.last);
    if (event) {
      setStage({
        beat: event,
        fresh: true,
        since: now,
        played: played(stage.played, event),
        last: event.kind,
        turns: stage.turns,
        stood:
          event.kind === "moves"
            ? new Map([...stage.stood, ...whereabouts(event.moves)])
            : stage.stood,
        before: stage.stood,
      });
      return undefined;
    }
    if (up) {
      setStage({ ...stage, beat: null, fresh: false, since: now });
      return undefined;
    }
    const rest = stage.since + REST_MS - now;
    if (rest > 0) return wait(rest);
    const house = houseBeat(plan, stage.turns);
    setStage({
      ...stage,
      beat: house?.beat ?? null,
      fresh: false,
      since: now,
      turns: house?.turns ?? stage.turns,
    });
    return undefined;
  }, [plan, running, stage, look]);
  return stage;
}
