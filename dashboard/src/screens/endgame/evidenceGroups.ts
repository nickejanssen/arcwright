// How the evidence at Last Call is laid out. Only facts the player already has:
// what they starred, who or where each find came from, and what everyone was
// told at the start. Never what a find proves: that is the deduction (GDD case
// board, Automatic Organization).

import type { TheoryOption } from "../../api/endgame";
import type { Holding } from "../../api/player";
import { copy } from "../../shell/copy";

export interface FindGroup {
  key: string;
  // Null when there is nothing to group by.
  title: string | null;
  options: TheoryOption[];
}

// Starred first, then people, then places and things, then the start. Inside a
// group the options keep the engine's order (by name). ``finds`` is null until
// the player's notebook has been read, and every option is still offered then.
export function groupFinds(
  options: readonly TheoryOption[],
  finds: readonly Holding[] | null,
  starred: ReadonlySet<string>,
): FindGroup[] {
  const groups: FindGroup[] = [];
  const marked = options.filter((option) => starred.has(option.value));
  if (marked.length > 0)
    groups.push({
      key: "starred",
      title: copy.notebook.starred,
      options: marked,
    });

  const rest = options.filter((option) => !starred.has(option.value));
  const byId = new Map((finds ?? []).map((find) => [find.conceptId, find]));
  const sources = new Map<string, FindGroup & { rank: number }>();
  for (const option of rest) {
    const find = byId.get(option.value);
    const from = find?.foundFrom ?? null;
    const rank = !find
      ? 3
      : from === null
        ? 2
        : find.foundKind === "person"
          ? 0
          : 1;
    const key = `${rank}:${from ?? ""}`;
    const group = sources.get(key);
    if (group) group.options.push(option);
    else
      sources.set(key, {
        key,
        rank,
        title: !find ? null : (from ?? copy.notebook.openingFacts),
        options: [option],
      });
  }
  return groups.concat(
    [...sources.values()].sort(
      (a, b) => a.rank - b.rank || (a.title ?? "").localeCompare(b.title ?? ""),
    ),
  );
}
