import type { MusicSlot } from "./slots";

// The server supplies the actual game ID; the TV only chooses its soundtrack.
export function miniGameMusic(
  gameId: string | null | undefined,
): MusicSlot | undefined {
  switch (gameId) {
    case "battle-of-wits":
      return "M-06";
    case "search-and-find":
      return "M-07";
    case "alibi-hour":
      return "M-08";
    case "lock-race":
      return "M-09";
    case "pin-precision":
      return "M-10";
    default:
      return undefined;
  }
}
