// Which lamps are still lit in Last Call. Worked out from the seconds left and
// nothing else, so a TV that reloads shows the same rooms dark.

import type { RoundState } from "../../api/round";

type Plan = NonNullable<RoundState["plan"]>;

// One lamp and a large clock from here on.
export const FINAL_SECONDS = 30;
// The longest the room may look at the same map.
const STILL_SECONDS = 30;
// Last Call is four minutes: the lamps spread over all of it but the end.
const SPREAD_SECONDS = 210;

// The lamp that burns to the end is where the most agents are.
export function lastLamp(plan: Plan): Plan["places"][number] {
  const there = (id: string) =>
    (plan.whereabouts ?? []).filter((w) => w.subjectId === id).length;
  return plan.places.reduce((best, place) =>
    there(place.subjectId) > there(best.subjectId) ? place : best,
  );
}

// How brightly each place is lit, from 1 to 0. Empty rooms go first, then the
// rest, in the map's order. With few rooms each lamp sinks in steps, so there is
// still a change every STILL_SECONDS.
export function lampsAt(plan: Plan, left: number | null): Map<string, number> {
  const last = lastLamp(plan).subjectId;
  const here = new Set((plan.whereabouts ?? []).map((w) => w.subjectId));
  const going = plan.places
    .map((place) => place.subjectId)
    .filter((id) => id !== last)
    .sort((a, b) => Number(here.has(a)) - Number(here.has(b)));
  const light = new Map([[last, 1]]);
  if (going.length === 0) return light;
  const steps = Math.ceil(SPREAD_SECONDS / STILL_SECONDS / going.length);
  const changes = steps * going.length;
  const every = SPREAD_SECONDS / changes;
  // The last change comes as FINAL_SECONDS begins.
  const togo =
    left === null
      ? changes
      : Math.min(
          changes,
          Math.max(0, Math.ceil((left - FINAL_SECONDS) / every)),
        );
  const made = changes - togo;
  going.forEach((id, i) => {
    const sunk =
      Math.floor(made / going.length) + (i < made % going.length ? 1 : 0);
    light.set(id, 1 - sunk / steps);
  });
  return light;
}
