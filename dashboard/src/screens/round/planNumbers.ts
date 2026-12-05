// Groups the menu's plan items by the place they are about, in the order the
// route gave. The pin's number, like its position, comes from the engine; this
// only gathers what belongs under one pin.

export interface Placed {
  subjectId: string;
  label: string;
  // The place's short name, when the case gives one.
  name: string | null;
  x: number;
  y: number;
  number: number;
}

export interface PlaceGroup<T extends Placed> extends Placed {
  // Every entry given for this place, in the order given.
  items: T[];
}

export function groupPlaces<T extends Placed>(entries: T[]): PlaceGroup<T>[] {
  const byPlace = new Map<string, PlaceGroup<T>>();
  for (const entry of entries) {
    const known = byPlace.get(entry.subjectId);
    if (known) known.items.push(entry);
    else byPlace.set(entry.subjectId, { ...entry, items: [entry] });
  }
  return [...byPlace.values()];
}
