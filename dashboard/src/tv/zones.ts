// The TV's four fixed zones (AW-399), as fractions of the screen. Every TV
// screen draws inside them and nothing is placed anywhere else, so nothing can
// sit on top of the host's box or the controls. The tests check that no two
// zones overlap at 1920 by 1080 and 1280 by 720.

export type ZoneName = "title" | "stage" | "host" | "controls";

export interface Zone {
  x: number;
  y: number;
  w: number;
  h: number;
}

export const TV_ZONES: Readonly<Record<ZoneName, Zone>> = {
  // Top band: what part of the evening this is, and the clock.
  title: { x: 0.02, y: 0.025, w: 0.96, h: 0.125 },
  // Centre stage.
  stage: { x: 0.02, y: 0.17, w: 0.96, h: 0.57 },
  // Vesper's box, bottom left.
  host: { x: 0.02, y: 0.76, w: 0.69, h: 0.215 },
  // Who the game is waiting for, and the TV's own buttons, bottom right.
  controls: { x: 0.73, y: 0.76, w: 0.25, h: 0.215 },
};

export function zoneStyle(name: ZoneName) {
  const zone = TV_ZONES[name];
  const percent = (value: number) => `${+(value * 100).toFixed(3)}%`;
  return {
    left: percent(zone.x),
    top: percent(zone.y),
    width: percent(zone.w),
    height: percent(zone.h),
  };
}
