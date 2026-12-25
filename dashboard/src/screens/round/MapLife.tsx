// What moves on the TV's map (AW-462 N2), laid over the picture and never
// changing it: a veil of dark with a pool of light at each lit place, the way
// each agent walked, and the agents, who wear the seat number and colour of
// their card in the ledger. Positions are the manifest's.

import { useId } from "react";
import type { MapManifest } from "../../art/sitePlan";

export interface MapAgent {
  id: string;
  // From 1, in the ledger's order.
  seat: number;
  // The subject they stand at; null for one not on the map yet.
  at: string | null;
  // Where they have just come from, while the walk is being shown. Null when
  // they have just arrived on the map.
  from?: string | null;
}

export interface MapLife {
  // How brightly each place is lit, from 0 to 1. A place left out is dark.
  light: ReadonlyMap<string, number>;
  // How dark it is away from the light, from 0 to 1.
  dark: number;
  agents: readonly MapAgent[];
  // The places the screen is talking about.
  calling?: readonly string[];
}

// How far a lamp reaches, as a share of the map's height.
const REACH = 22;

// Sizes below are shares of the map's height, like REACH: an agent's token, a
// pin's number, and how near the edge a token may stand.
const TOKEN = 11.4;
const PIN = 7.5;
const EDGE = TOKEN / 2 + 0.8;

interface Spot {
  x: number;
  y: number;
}

// Where every agent stands. Each has a corner of their own round the pin, then
// all of them shuffle apart until no token covers another or a pin's number, so
// two busy places side by side can still be read. The same people at the same
// places always stand the same way.
export function standing(
  agents: ReadonlyArray<{ seat: number; at: Spot | null }>,
  pins: readonly Spot[],
  wide: number,
): Array<Spot | null> {
  const inside = (v: number, most: number) =>
    Math.min(most - EDGE, Math.max(EDGE, v));
  const near = (TOKEN + PIN) / 2;
  const spots = agents.map(({ seat, at }) => {
    if (!at) return null;
    const turn =
      agents.length <= 4
        ? [-0.75, -0.25, 0.75, 0.25][(seat - 1) % 4] * Math.PI
        : ((seat - 1) / agents.length) * 2 * Math.PI;
    return {
      x: inside(at.x + Math.sin(turn) * near, wide),
      y: inside(at.y - Math.cos(turn) * near, 100),
    };
  });
  const part = (a: Spot, b: Spot, least: number, share: number) => {
    const gap = Math.hypot(a.x - b.x, a.y - b.y);
    if (gap >= least || gap === 0) return;
    const push = ((least - gap) / gap) * share;
    a.x = inside(a.x + (a.x - b.x) * push, wide);
    a.y = inside(a.y + (a.y - b.y) * push, 100);
  };
  for (let round = 0; round < 60; round += 1) {
    spots.forEach((spot, i) => {
      if (!spot) return;
      for (const other of spots.slice(i + 1)) {
        if (!other) continue;
        const before = { ...spot };
        part(spot, other, TOKEN, 0.5);
        part(other, before, TOKEN, 0.5);
      }
      for (const pin of pins) part(spot, pin, near, 1);
    });
  }
  return spots;
}

// Where an agent waits before their first walk: under the bottom edge.
const doorstep = (seat: number, seats: number) => ({
  x: seat / (seats + 1),
  y: 1.12,
});

export default function MapLifeLayer({
  life,
  manifest,
}: {
  life: MapLife;
  manifest: MapManifest;
}) {
  const id = `life${useId().replace(/\W/g, "")}`;
  const wide = (100 * manifest.image.width) / manifest.image.height;
  const pins = new Map(manifest.pins.map((pin) => [pin.subject, pin]));
  const seats = life.agents.length;
  const lamps = manifest.pins.map((pin) => ({
    pin,
    level: life.light.get(pin.subject) ?? 0,
  }));
  const placed = life.agents.map((agent) => {
    const at = agent.at === null ? undefined : pins.get(agent.at);
    const from =
      agent.from === undefined
        ? undefined
        : ((agent.from === null ? undefined : pins.get(agent.from)) ??
          doorstep(agent.seat, seats));
    return { agent, at, from };
  });
  const spots = standing(
    placed.map(({ agent, at }) => ({
      seat: agent.seat,
      at: at ? { x: at.x * wide, y: at.y * 100 } : null,
    })),
    lamps
      .filter(({ pin }) => life.light.has(pin.subject))
      .map(({ pin }) => ({ x: pin.x * wide, y: pin.y * 100 })),
    wide,
  );
  const calling = (life.calling ?? []).flatMap((subject) => {
    const pin = pins.get(subject);
    return pin ? [pin] : [];
  });
  return (
    <>
      <svg
        className="sp-life"
        viewBox={`0 0 ${wide} 100`}
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        <defs>
          <radialGradient id={`${id}pool`}>
            <stop offset="0.45" stopColor="black" />
            <stop offset="1" stopColor="black" stopOpacity="0" />
          </radialGradient>
          <radialGradient id={`${id}glow`}>
            <stop offset="0" className="sp-glow-stop" stopOpacity="0.42" />
            <stop offset="0.6" className="sp-glow-stop" stopOpacity="0.2" />
            <stop offset="1" className="sp-glow-stop" stopOpacity="0" />
          </radialGradient>
          <mask id={`${id}veil`}>
            <rect width={wide} height="100" fill="white" />
            {lamps.map(({ pin, level }) => (
              <circle
                key={pin.subject}
                className="sp-lamp"
                cx={pin.x * wide}
                cy={pin.y * 100}
                r={REACH}
                fill={`url(#${id}pool)`}
                style={{ opacity: level }}
              />
            ))}
          </mask>
        </defs>
        <rect
          className="sp-veil"
          width={wide}
          height="100"
          mask={`url(#${id}veil)`}
          style={{ opacity: life.dark }}
        />
        {lamps.map(({ pin, level }) => (
          <circle
            key={pin.subject}
            className="sp-lamp"
            data-place={pin.subject}
            data-light={level}
            cx={pin.x * wide}
            cy={pin.y * 100}
            r={REACH * 0.8}
            fill={`url(#${id}glow)`}
            style={{ opacity: level }}
          />
        ))}
        {placed.map(
          ({ agent, at, from }) =>
            at &&
            from && (
              <g key={agent.id} className="sp-trail" data-seat={agent.seat}>
                {[true, false].map((edge) => (
                  <line
                    key={String(edge)}
                    className={edge ? "sp-trail-edge" : undefined}
                    x1={from.x * wide}
                    y1={from.y * 100}
                    x2={at.x * wide}
                    y2={at.y * 100}
                  />
                ))}
              </g>
            ),
        )}
      </svg>
      {calling.map((pin) => (
        <span
          key={pin.subject}
          className="sp-calling"
          style={{ left: `${pin.x * 100}%`, top: `${pin.y * 100}%` }}
        />
      ))}
      {placed.map(({ agent }, i) => {
        const wait = doorstep(agent.seat, seats);
        const spot = spots[i] ?? { x: wait.x * wide, y: wait.y * 100 };
        return (
          <span
            key={agent.id}
            className="sp-agent"
            data-seat={agent.seat}
            data-away={spots[i] ? undefined : true}
            style={{ left: `${(spot.x / wide) * 100}%`, top: `${spot.y}%` }}
          >
            {agent.seat}
          </span>
        );
      })}
    </>
  );
}
