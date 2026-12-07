// Which page a link opens. The TV page carries the game in its address
// (it is on the TV, not a secret); the phone pages carry no ID at all.

export type Route =
  | { page: "display"; sessionId: string }
  | { page: "join"; code: string }
  | { page: "play"; gameId?: string | null }
  | { page: "home" };

export function parseRoute(
  location: { pathname: string; search: string },
  readHistoryState: () => unknown,
): Route {
  const { pathname, search } = location;
  const display = pathname.match(/^\/display\/([^/]+)/);
  if (display) return { page: "display", sessionId: display[1] };
  // "/waiting" is the old phone address; it goes to the phone page.
  if (pathname.startsWith("/play") || pathname.startsWith("/waiting")) {
    try {
      const state = readHistoryState() as { gameId?: unknown } | null;
      // Only a direct visit has no selected history entry.
      if (state === null) return { page: "play" };
      const gameId = state?.gameId;
      if (typeof gameId === "string" && gameId) return { page: "play", gameId };
    } catch {
      // An unavailable history entry must not send the player to another game.
    }
    return { page: "play", gameId: null };
  }
  if (pathname.startsWith("/join") || pathname === "/") {
    const code = new URLSearchParams(search).get("code") ?? "";
    return { page: "join", code: code.toUpperCase() };
  }
  return { page: "home" };
}
