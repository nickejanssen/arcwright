// The TV's fixed zones (AW-399, AW-436), as fractions of the screen. Every TV
// screen draws inside them and nothing is placed anywhere else, so nothing can
// sit on top of the host's box or the controls. A screen that shows the Agency
// Ledger gets a fifth zone for it, taken from the bottom of the stage. The
// tests check that no two zones overlap at 1920 by 1080 and 1280 by 720.

export type ZoneName = "title" | "stage" | "players" | "host" | "controls";

export interface Zone {
  x: number;
  y: number;
  w: number;
  h: number;
}

// Measured on a 1920 by 1080 screen, with 48 at the sides and 30 at the top and
// bottom as the safe margin.
function at(x: number, y: number, w: number, h: number): Zone {
  return { x: x / 1920, y: y / 1080, w: w / 1920, h: h / 1080 };
}

export const TV_ZONES: Readonly<Record<Exclude<ZoneName, "players">, Zone>> = {
  // Top band: what part of the evening this is, and the clock.
  title: at(48, 30, 1824, 90),
  // Centre stage.
  stage: at(48, 135, 1824, 669),
  // Vesper's bar, bottom left.
  host: at(48, 819, 1329, 231),
  // Who the game is waiting for, and the TV's own buttons, bottom right. Sized
  // for the longest notice at the TV's full text size.
  controls: at(1392, 819, 480, 231),
};

export const TV_ZONES_WITH_PLAYERS: Readonly<Record<ZoneName, Zone>> = {
  title: TV_ZONES.title,
  stage: at(48, 135, 1824, 549),
  // The Agency Ledger.
  players: at(48, 699, 1824, 105),
  host: TV_ZONES.host,
  controls: TV_ZONES.controls,
};

export function zoneStyle(name: ZoneName, withPlayers = false) {
  const zone =
    withPlayers || name === "players"
      ? TV_ZONES_WITH_PLAYERS[name]
      : TV_ZONES[name];
  const percent = (value: number) => `${+(value * 100).toFixed(3)}%`;
  return {
    left: percent(zone.x),
    top: percent(zone.y),
    width: percent(zone.w),
    height: percent(zone.h),
  };
}
