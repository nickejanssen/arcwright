// Which first-use pop-ups this player has closed (AW-410). Kept per game and
// per seat, so a new room teaches everything again and two seats on one phone
// do not share. Storage that refuses still works for the visit.

export type HelpTopic = "sleuths" | "map" | "notebook" | "share";

interface Store {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
}

const memory = new Map<string, Set<HelpTopic>>();

function defaultStore(): Store | null {
  try {
    return (globalThis as { localStorage?: Store }).localStorage ?? null;
  } catch {
    return null;
  }
}

export function helpKey(sessionId: string, participantId?: string): string {
  return `arcwright.help.${sessionId}:${participantId ?? ""}`;
}

export function readSeen(
  key: string,
  store: Store | null = defaultStore(),
): Set<HelpTopic> {
  const seen = new Set<HelpTopic>(memory.get(key));
  try {
    const saved = JSON.parse(store?.getItem(key) ?? "[]") as HelpTopic[];
    for (const topic of saved) seen.add(topic);
  } catch {
    // An unreadable record only means a tip is shown again.
  }
  return seen;
}

export function markSeen(
  key: string,
  topic: HelpTopic,
  store: Store | null = defaultStore(),
): Set<HelpTopic> {
  const seen = readSeen(key, store).add(topic);
  memory.set(key, seen);
  try {
    store?.setItem(key, JSON.stringify([...seen]));
  } catch {
    // Kept in memory for this visit.
  }
  return seen;
}
