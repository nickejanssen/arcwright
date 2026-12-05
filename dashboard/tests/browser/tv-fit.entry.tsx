// Runs in a real browser (tv-zones.test.tsx starts one): draws each TV screen
// at one screen size with long, invented content, and reports any words that
// are cut off, spill out of their zone or sit on top of each other. A screen
// that pages its text is watched until every line has been on screen whole: a
// timed one turns its own pages, and one the host paces is drawn page by page.

import "../../src/index.css";

import { createElement } from "react";
import type { ReactElement } from "react";
import { createRoot } from "react-dom/client";

import type { LobbyState } from "../../src/api/lobby.js";
import type { RoundState } from "../../src/api/round.js";
import { TvView } from "../../src/screens/DisplayScreen.js";
import BriefingTv from "../../src/screens/briefing/BriefingTv.js";
import { hostPages } from "../../src/screens/round/pageSplit.js";
import { copy } from "../../src/shell/copy.js";
import { lobby, round } from "../helpers/round-fixtures.js";

declare const FIT_CARD: unknown;

const NAMES = [
  "Maximiliana Quil",
  "Bartholomew Wynn",
  "Wilhelmina Brown",
  "Montgomery Wells",
];
const PLAYERS = NAMES.map((name, i) => ({
  participantId: `p${i}`,
  name,
  ready: false,
  locked: false,
  isHost: i === 0,
}));
const EVERYONE = PLAYERS.map((p) => p.participantId);

// Invented sentences about nothing in any case, each about as long as the
// longest line an arc or case is likely to write.
const LONG = [
  "The lighthouse keeper polished every one of the brass rails on Monday, counted them twice over, and then wrote a stern letter to the harbour board about the price of polish and the manners of the gulls.",
  "By Tuesday the gulls had formed a committee, elected a chair with a very loud voice, and tabled a motion that all herring left unattended on the jetty should be considered a public donation to the arts.",
  "On Wednesday the baker delivered nine loaves to a house that had ordered none, refused to take any of them back, and insisted that bread, once it has seen a hallway, can never really be happy elsewhere.",
  "Nobody has yet explained the accordion in the coal shed, the single yellow glove on the weathervane, or why the parish clock now strikes thirteen whenever somebody mentions the vicar's allotment aloud.",
  "The harbour board replied on Friday, in triplicate, that polish was a matter for another committee, gulls were a matter for nobody at all, and the accordion would be discussed after the summer recess.",
  "And so the keeper hung up his cloth, locked the lamp room behind him, and walked down all two hundred and nine steps to tell the whole village exactly what he thought of every single one of them.",
];

// Six places on the site plan, each with every player found something, and
// three long findings shown to the room: the busiest the plan screen gets.
const SHOWN_LONG = [
  "A brass key with a green ribbon, found wedged behind the boiler house door",
  "A torn page from the ledger, with the last three entries crossed through",
  "A tide table pinned beside the pit, circled twice in thick red pencil",
];
const PLAN_PLACES: NonNullable<RoundState["plan"]>["places"] = [
  [14, 20],
  [45, 14],
  [78, 22],
  [22, 58],
  [60, 52],
  [84, 74],
].map(([x, y], i) => ({
  subjectId: `place-${i}`,
  number: i + 1,
  kind: "place",
  label: `Place number ${i + 1} with a name as long as the longest one`,
  // Half have a short name; the rest print the whole label, wrapped.
  name: i % 2 === 0 ? `Place ${i + 1}` : null,
  x,
  y,
  visitors: EVERYONE,
}));
// Four finds shown over the game: three at places on this round's plan and one
// at a person, which is named instead of numbered. The TV shows the newest two.
const PLAN_CARDS: NonNullable<RoundState["plan"]>["cards"] = [
  ...SHOWN_LONG.map((label, i) => ({
    seq: i + 1,
    participantId: EVERYONE[i],
    subjectId: `place-${i}`,
    subjectLabel: PLAN_PLACES[i].label,
    subjectName: PLAN_PLACES[i].name,
    number: i + 1,
    found: [{ label, name: null, drawing: i === 0 ? "key" : null }],
  })),
  {
    seq: 4,
    participantId: EVERYONE[0],
    subjectId: "person-1",
    subjectLabel: "A person whose name is as long as the longest one",
    subjectName: null,
    number: null,
    found: [{ label: SHOWN_LONG[0], name: null, drawing: "letter" }],
  },
];

const lines = (texts: string[]) =>
  texts.map((text) => ({ text, speaker: "Harbourmaster", hints: {} }));

function seated(status: string): LobbyState {
  return lobby({
    status,
    min_players: 2,
    player_count: PLAYERS.length,
    players: PLAYERS.map((p) => ({
      participant_id: p.participantId,
      display_name: p.name,
    })) as LobbyState["players"],
  });
}

function playing(over: Partial<RoundState>): RoundState {
  return round({
    beatName: "The Longest Round Title Anyone Wrote",
    players: PLAYERS,
    playerCount: PLAYERS.length,
    waitingFor: EVERYONE,
    lines: lines(LONG.slice(0, 2)),
    ...over,
  });
}

function view(status: string, r: RoundState | null, unreachable = false) {
  return createElement(TvView, {
    sessionId: "game-uuid-1111",
    feed: { lobby: seated(status), round: r, unreachable, gone: false },
    joinBaseUrl: "https://a-rather-long-address.example.test",
  });
}

const active = (over: Partial<RoundState>, unreachable = false) =>
  view("active", playing(over), unreachable);
const paced = (over: Partial<RoundState>): Partial<RoundState> => ({
  hostPaced: true,
  waitingFor: ["p0"],
  ...over,
});
const hostPaced = (over: Partial<RoundState>) => active(paced(over));

// A host-paced step's pages, each drawn as the host would turn to it.
function turned(over: Partial<RoundState>) {
  const count = Math.max(1, hostPages(playing(paced(over))).length);
  const pages = Array.from({ length: count }, (_, hostPage) =>
    hostPaced({ ...over, hostPage }),
  );
  return { element: pages[0], turns: pages };
}

interface Screen {
  name: string;
  element: ReactElement;
  // The pages of a screen the host turns, in order.
  turns?: ReactElement[];
  // Words that must each be on screen, whole, at some moment.
  expect?: string[];
  // Left to stage itself, one line after another.
  moving?: boolean;
}

const SCREENS: Screen[] = [
  { name: "lobby", element: view("created", null) },
  {
    name: "lobby, waiting for more",
    element: createElement(TvView, {
      sessionId: "game-uuid-1111",
      feed: {
        lobby: lobby({ status: "created", min_players: 2, player_count: 0 }),
        round: null,
        unreachable: false,
        gone: false,
      },
      joinBaseUrl: "https://a-rather-long-address.example.test",
    }),
  },
  { name: "paused", element: view("paused", playing({ status: "paused" })) },
  { name: "ended", element: view("completed", null) },
  {
    name: "scene",
    element: active({ phase: "scene", lines: lines(LONG.slice(0, 4)) }),
    expect: LONG.slice(0, 4),
  },
  { name: "choices", element: active({ phase: "choices" }) },
  {
    name: "choices, on the site plan",
    element: active({
      phase: "choices",
      plan: { places: PLAN_PLACES, cards: PLAN_CARDS },
    }),
    // The newest two: the third place's find and the find shown at a person.
    expect: [
      `${NAMES[2]} shows: ${SHOWN_LONG[2]}`,
      `${NAMES[0]} shows: ${SHOWN_LONG[0]}`,
    ],
  },
  {
    name: "bridge",
    element: active({ phase: "bridge" }),
    expect: LONG.slice(0, 2),
  },
  { name: "last call", element: active({ phase: "commit" }) },
  {
    name: "stalled",
    element: active({ phase: "bridge", notice: "mini_game_stalled" }),
  },
  {
    name: "unreachable and stalled",
    element: active({ phase: "bridge", notice: "mini_game_stalled" }, true),
  },
  {
    name: "accused",
    element: hostPaced({
      phase: "reveal",
      closing: {
        reveal: {
          players: EVERYONE.map((participant_id) => ({
            participant_id,
            answer: {
              label:
                "the second understudy from the Tuesday amateur dramatics society",
            },
          })),
        },
      },
    }),
    expect: NAMES,
  },
  {
    name: "truth",
    ...turned({ phase: "bridge", lines: lines(LONG) }),
    expect: LONG,
  },
  {
    name: "truth, arriving line by line",
    ...turned({ phase: "bridge", lines: lines(LONG) }),
    expect: LONG,
    moving: true,
  },
  {
    name: "truth, one enormous line",
    ...turned({ phase: "bridge", lines: lines([LONG.join(" ")]) }),
    expect: LONG,
  },
  {
    name: "verdict",
    element: hostPaced({
      phase: "result",
      closing: {
        result: {
          players: EVERYONE.map((participant_id, i) => ({
            participant_id,
            solved: i < 2,
          })),
          winners: ["p0", "p1"].map((participant_id) => ({
            participant_id,
            proof: {
              label:
                "A receipt for nine loaves, signed twice and dated the wrong Wednesday",
            },
          })),
          decided_by: "shared",
        },
      },
    }),
    expect: NAMES,
  },
  {
    name: "postmortem",
    ...turned({
      phase: "recap",
      closing: {
        recap: {
          lines: EVERYONE.map((participant_id, i) => ({
            participant_id,
            text: LONG[i],
            hints: {},
          })),
        },
      },
    }),
    expect: LONG.slice(0, 4),
  },
  {
    name: "rules before the quiz",
    element: createElement(
      "main",
      { className: "tv-root" },
      createElement(BriefingTv, {
        round: playing({
          phase: "mini_game",
          briefing: { gameId: "battle-of-wits", definitionVersion: "0.1.0" },
        }),
        load: async () => FIT_CARD,
      }),
    ),
  },
  {
    name: "rules before Last Call",
    element: createElement(
      "main",
      { className: "tv-root" },
      createElement(BriefingTv, {
        round: playing({
          phase: "commit",
          briefing: { gameId: null, definitionVersion: null },
        }),
        load: async () => ({
          ...copy.briefing.lastCall,
          rules: copy.briefing.lastCall.rules,
        }),
      }),
    ),
  },
];

const sleep = (ms: number) => new Promise((done) => setTimeout(done, ms));

const outside = (r: DOMRect, b: DOMRect, x: number, y: number) =>
  r.left < b.left - x ||
  r.right > b.right + x ||
  r.top < b.top - y ||
  r.bottom > b.bottom + y;

const clip = (text: string) => text.trim().slice(0, 40);

function look(): { problems: string[]; whole: string[] } {
  const problems: string[] = [];
  // Each block of words, and whether every part of it is on screen whole.
  const blocks = new Map<Element, boolean>();
  for (const zone of document.querySelectorAll<HTMLElement>("[data-zone]")) {
    const name = zone.dataset.zone!;
    const zoneBox = zone.getBoundingClientRect();
    for (const box of zone.querySelectorAll(".tv-panel, button, [role=img]")) {
      if (outside(box.getBoundingClientRect(), zoneBox, 2, 2)) {
        problems.push(`${name}: ${box.className} spills out of the zone`);
      }
    }
    const drawn: Array<{ box: DOMRect; node: Node; text: string }> = [];
    const walker = document.createTreeWalker(zone, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const text = node.textContent ?? "";
      const parent = node.parentElement!;
      if (!text.trim() || parent.closest("svg")) continue;
      if (getComputedStyle(parent).visibility === "hidden") continue;
      const range = document.createRange();
      range.selectNodeContents(node);
      const rects = [...range.getClientRects()].filter((r) => r.width > 0);
      if (rects.length === 0) continue;
      const slack = parseFloat(getComputedStyle(parent).fontSize) * 0.2;
      const bounds = [zoneBox];
      for (let a: HTMLElement | null = parent; a && a !== zone; ) {
        const style = getComputedStyle(a);
        if (style.overflow !== "visible")
          bounds.push(a.getBoundingClientRect());
        if (
          style.textOverflow === "ellipsis" &&
          a.scrollWidth > a.clientWidth + 1
        ) {
          problems.push(`${name}: "${clip(text)}" is shortened with dots`);
        }
        a = a.parentElement;
      }
      const cut = rects.some((r) =>
        bounds.some((b) => outside(r, b, 2, slack)),
      );
      if (cut) problems.push(`${name}: "${clip(text)}" is cut off`);
      const block = parent.closest("p, li, h1, h2") ?? parent;
      blocks.set(block, !cut && (blocks.get(block) ?? true));
      for (const box of rects) drawn.push({ box, node, text });
    }
    for (const [i, a] of drawn.entries()) {
      for (const b of drawn.slice(i + 1)) {
        if (a.node === b.node) continue;
        const w =
          Math.min(a.box.right, b.box.right) - Math.max(a.box.left, b.box.left);
        const h =
          Math.min(a.box.bottom, b.box.bottom) - Math.max(a.box.top, b.box.top);
        if (w > 4 && h > Math.min(a.box.height, b.box.height) * 0.35) {
          problems.push(`${name}: "${clip(a.text)}" sits on "${clip(b.text)}"`);
        }
      }
    }
    if (name !== "controls" && drawn.length === 0) {
      problems.push(`${name}: nothing is drawn`);
    }
  }
  const whole = [...blocks]
    .filter(([, ok]) => ok)
    .map(([block]) => block.textContent ?? "");
  return { problems, whole };
}

async function run() {
  const [width, height] = window.location.hash.slice(1).split("x").map(Number);
  const sized = document.createElement("style");
  sized.textContent =
    `html:has(.tv-root){font-size:calc(${height}px / 67.5)!important}` +
    `.tv-root{width:${width}px!important;height:${height}px!important}`;
  document.head.append(sized);
  await document.fonts.ready;

  const report: Array<{ screen: string; problems: string[]; pages: string }> =
    [];
  for (const screen of SCREENS) {
    if (screen.moving) {
      document.documentElement.removeAttribute("data-reduce-motion");
    } else {
      document.documentElement.setAttribute("data-reduce-motion", "always");
    }
    const host = document.createElement("div");
    document.body.append(host);
    const root = createRoot(host);
    const turns = screen.turns ?? [screen.element];
    let turn = 0;
    let since = 0;
    root.render(turns[turn]);
    const problems = new Set<string>();
    const unseen = new Set(screen.expect ?? []);
    let pages = "";
    // The first looks come after the screen has settled; paged text is then
    // watched for up to two minutes of the page's own clock.
    for (let second = 1; second <= 120; second += 1) {
      await sleep(1000);
      await document.fonts.ready;
      const seen = look();
      seen.problems.forEach((p) => problems.add(p));
      const counter = document.querySelector(".tv-page")?.textContent;
      pages = counter?.split(" of ")[1] ?? pages;
      for (const words of unseen) {
        if (seen.whole.some((text) => text.includes(words)))
          unseen.delete(words);
      }
      if (!screen.turns) {
        if (second >= 12 && unseen.size === 0) break;
        continue;
      }
      if (document.querySelector<HTMLElement>(".tv-line[style*='zoom']")) {
        problems.add(`page ${turn + 1} had to be set smaller to fit`);
      }
      // The host turns on once the page has been up long enough to arrive.
      since += 1;
      if (since < 14) continue;
      if (turn === turns.length - 1) break;
      turn += 1;
      since = 0;
      root.render(turns[turn]);
    }
    for (const words of unseen) {
      problems.add(`never on screen whole: "${clip(words)}"`);
    }
    report.push({ screen: screen.name, problems: [...problems], pages });
    root.unmount();
    host.remove();
  }
  const out = document.createElement("pre");
  out.id = "fit-report";
  out.textContent = encodeURIComponent(JSON.stringify(report));
  document.body.replaceChildren(out);
}

void run();
