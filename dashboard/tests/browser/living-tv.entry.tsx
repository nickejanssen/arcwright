// A pretend search and a pretend Last Call on the TV's living map, drawn by the
// real screens over the practice map, for living-tv.test.tsx to watch.
//
// The address says what to play: #search (a busy table), #quiet (nobody does a
// thing), #lastcall, each with -still for reduced motion. #at=NAME puts up one
// moment and leaves it there, for a picture.

import "../../src/index.css";

import { createElement } from "react";
import { createRoot } from "react-dom/client";
import type { LobbyState } from "../../src/api/lobby.js";
import type { MapManifest } from "../../src/art/sitePlan.js";
import type { RoundState } from "../../src/api/round.js";
import { TvView } from "../../src/screens/DisplayScreen.js";
import { lobby, round } from "../helpers/round-fixtures.js";

type Plan = NonNullable<RoundState["plan"]>;

const NAMES = [
  "Maximiliana Quil",
  "Bartholomew Wynn",
  "Wilhelmina Brown",
  "Montgomery Wells",
];
const ids = NAMES.map((_, i) => `p${i}`);

const sleep = (ms: number) => new Promise((done) => setTimeout(done, ms));

// What happens, and at which second.
type Event =
  | { at: number; who: number; goes: string }
  | { at: number; who: number; shows: string; found: string; drawing?: string }
  | { at: number; who: number; rattles: string };

const EVENING: Event[] = [
  { at: 12, who: 0, goes: "practice_kitchen" },
  { at: 14, who: 1, goes: "practice_bathroom" },
  { at: 15, who: 2, goes: "practice_kitchen" },
  { at: 17, who: 3, goes: "practice_dog_bed" },
  {
    at: 40,
    who: 0,
    shows: "practice_kitchen",
    found: "A brass key",
    drawing: "key",
  },
  { at: 41, who: 2, goes: "practice_living_room" },
  {
    at: 42,
    who: 3,
    shows: "practice_dog_bed",
    found: "A torn page from the ledger, with the last three entries crossed",
  },
  { at: 90, who: 1, rattles: "practice_house_guest" },
  { at: 91, who: 1, goes: "practice_garden" },
  { at: 150, who: 0, goes: "practice_living_room" },
];

function planAt(
  map: MapManifest,
  events: readonly Event[],
  second: number,
): Plan {
  const name = (subject: string) =>
    map.pins.find((pin) => pin.subject === subject)?.name ?? subject;
  const past = events
    .map((event, i) => ({ ...event, seq: i + 1 }))
    .filter((event) => event.at <= second);
  const places = map.pins.filter((pin) => pin.kind !== "person");
  const moves = past.filter((e) => "goes" in e) as Array<{
    goes: string;
    who: number;
    seq: number;
  }>;
  const last = new Map(moves.map((move) => [move.who, move]));
  return {
    places: places.map((pin, i) => {
      const visitors = [
        ...new Set(
          moves.filter((m) => m.goes === pin.subject).map((m) => ids[m.who]),
        ),
      ];
      return {
        subjectId: pin.subject,
        number: i + 1,
        kind: pin.kind,
        label: name(pin.subject),
        name: name(pin.subject),
        x: pin.x * 100,
        y: pin.y * 100,
        visitors,
        searched: visitors.length > 0,
      };
    }),
    cards: past.flatMap((e) =>
      "shows" in e
        ? [
            {
              seq: e.seq,
              participantId: ids[e.who],
              subjectId: e.shows,
              subjectLabel: name(e.shows),
              subjectName: null,
              number: null,
              found: [
                { label: e.found, name: null, drawing: e.drawing ?? null },
              ],
            },
          ]
        : [],
    ),
    squirms: past.flatMap((e) =>
      "rattles" in e
        ? [
            {
              seq: e.seq,
              participantId: ids[e.who],
              subjectId: e.rattles,
              subjectLabel: name(e.rattles),
              subjectName: null,
            },
          ]
        : [],
    ),
    whereabouts: [...last.values()]
      .map((m) => ({
        seq: m.seq,
        participantId: ids[m.who],
        subjectId: m.goes,
      }))
      .sort((a, b) => a.seq - b.seq),
  };
}

const SEALS = [70, 74, 130];

function tvAt(
  map: MapManifest,
  kind: "search" | "quiet" | "lastcall",
  second: number,
  seals: readonly number[] = SEALS,
) {
  const last = kind === "lastcall";
  const plan = last
    ? { ...planAt(map, EVENING, 300), cards: [], squirms: [] }
    : planAt(map, kind === "quiet" ? [] : EVENING, second);
  const spent = (i: number) =>
    EVENING.filter((e) => "goes" in e && e.who === i && e.at <= second).length;
  const players = NAMES.map((name, i) => ({
    participantId: ids[i],
    name,
    ready: false,
    locked: last && seals[i] !== undefined && seals[i] <= second,
    isHost: i === 0,
    budget: 3 - spent(i),
    wins: i % 3,
  }));
  return createElement(TvView, {
    sessionId: "game-uuid-1111",
    feed: {
      lobby: lobby({
        status: "active",
        players: players.map((p) => ({
          participant_id: p.participantId,
          display_name: p.name,
        })) as LobbyState["players"],
      }),
      round: round({
        beatName: "An Invented Evening",
        phase: last ? "commit" : "choices",
        phaseEntry: 4,
        secondsLeft: (last ? 240 : 300) - second,
        players,
        playerCount: players.length,
        waitingFor: players
          .filter((p) => !p.locked)
          .map((p) => p.participantId),
        plan,
      }),
      unreachable: false,
      gone: false,
    },
    joinBaseUrl: "https://app.test",
  });
}

// What the room can see on the stage: the words, who stands where and which
// lamps are lit. The clock in the title band does not count as a change.
function seen(): string {
  const stage = document.querySelector<HTMLElement>('[data-zone="stage"]');
  const rooms = [...document.querySelectorAll(".sp-lamp[data-place]")].map(
    (lamp) => lamp.getAttribute("data-light"),
  );
  const agents = [...document.querySelectorAll<HTMLElement>(".sp-agent")].map(
    (agent) => `${agent.style.left} ${agent.style.top}`,
  );
  return JSON.stringify([stage?.innerText, rooms, agents]);
}

// Words on the stage smaller than 40 pixels at 1080p.
function small(): string[] {
  const scale = window.innerHeight / 1080;
  const found: string[] = [];
  const stage = document.querySelector('[data-zone="stage"]')!;
  const walker = document.createTreeWalker(stage, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const parent = node.parentElement!;
    if (!node.textContent?.trim() || parent.closest("svg")) continue;
    if (parent.getClientRects().length === 0) continue;
    if (getComputedStyle(parent).visibility === "hidden") continue;
    if (parent.closest(".rd-pin")) continue;
    const px = parseFloat(getComputedStyle(parent).fontSize) / scale;
    if (px < 39.9) found.push(`${node.textContent.trim()}: ${px.toFixed(1)}`);
  }
  return found;
}

const MOMENTS: Record<
  string,
  {
    kind: "search" | "lastcall";
    from: number;
    to: number;
    wait: number;
    seals?: number[];
  }
> = {
  together: { kind: "search", from: 11, to: 17, wait: 1200 },
  arrived: { kind: "search", from: 11, to: 12, wait: 2600 },
  shown: { kind: "search", from: 39, to: 40, wait: 1500 },
  shownlong: { kind: "search", from: 41, to: 42, wait: 9000 },
  squirm: { kind: "search", from: 89, to: 90, wait: 1500 },
  rest: { kind: "search", from: 120, to: 120, wait: 1500 },
  nobody: { kind: "search", from: 60, to: 60, wait: 17_000 },
  early: { kind: "lastcall", from: 20, to: 20, wait: 2500 },
  sealed: { kind: "lastcall", from: 69, to: 70, wait: 900 },
  late: { kind: "lastcall", from: 180, to: 180, wait: 2500 },
  final: { kind: "lastcall", from: 218, to: 218, wait: 2500 },
  done: {
    kind: "lastcall",
    from: 140,
    to: 140,
    wait: 2500,
    seals: [1, 2, 3, 4],
  },
};

async function run() {
  const map = (await (
    await fetch("/assets/maps/practice/manifest.json")
  ).json()) as MapManifest;
  const [mode, still] = window.location.hash.slice(1).split("-");
  document.documentElement.setAttribute(
    "data-reduce-motion",
    still ? "always" : "never",
  );
  const style = document.createElement("style");
  style.textContent = "html:has(.tv-root){font-size:calc(100vh / 67.5)}";
  document.head.append(style);
  const host = document.createElement("div");
  document.body.append(host);
  const root = createRoot(host);

  if (mode.startsWith("at=")) {
    const moment = MOMENTS[mode.slice(3)];
    root.render(tvAt(map, moment.kind, moment.from, moment.seals));
    await sleep(1500);
    root.render(tvAt(map, moment.kind, moment.to, moment.seals));
    await sleep(moment.wait);
    (window as unknown as { __ready: boolean }).__ready = true;
    return;
  }

  const kind = mode as "search" | "quiet" | "lastcall";
  const length = kind === "lastcall" ? 240 : 300;
  const tick = 250;
  const tiny = new Set<string>();
  const beats: Array<{ kind: string; ms: number }> = [];
  const changes: Array<{ at: number; seen: string }> = [];
  let up: Element | null = null;
  let upFor = 0;
  let crowded = 0;
  let moved = 0;
  for (let ms = 0; ms < length * 1000; ms += tick) {
    // The TV asks the engine for the room about every two seconds.
    if (ms % 2000 === 0) root.render(tvAt(map, kind, ms / 1000));
    await sleep(tick);
    const now = seen();
    if (changes[changes.length - 1]?.seen !== now)
      changes.push({ at: ms, seen: now });
    small().forEach((words) => tiny.add(words));
    const shown = [
      ...document.querySelectorAll(".tv-beat, .tv-seal[data-landing]"),
    ];
    crowded = Math.max(crowded, shown.length);
    if (shown[0] !== up) {
      if (up)
        beats.push({ kind: up.getAttribute("data-beat") ?? "seal", ms: upFor });
      up = shown[0] ?? null;
      upFor = 0;
    }
    if (up) upFor += tick;
    if (
      document.getAnimations().some((a) => {
        const t = a.effect?.getTiming();
        return Number(t?.duration) > 1;
      })
    )
      moved += 1;
  }
  const times = [...changes.map((c) => c.at), length * 1000];
  const gaps = times.slice(1).map((at, i) => at - times[i]);
  const agents = [...document.querySelectorAll(".sp-agent")].map(
    (a) => a.textContent,
  );
  window.parent.postMessage(
    {
      longestStill: Math.max(...gaps),
      changes: changes.length,
      beats,
      crowded,
      tiny: [...tiny],
      moved,
      agents,
    },
    "*",
  );
}

void run();
