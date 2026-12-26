// Runs in a real browser (tv-zones.test.tsx starts one): draws each TV screen
// at one screen size with long, invented content, and reports any words that
// are cut off, spill out of their zone or sit on top of each other. A screen
// that pages its text is watched until every line has been on screen whole: a
// timed one turns its own pages, and one the host paces is drawn page by page.

import "../../src/index.css";

import { createElement, useEffect, useRef } from "react";
import type { ReactElement } from "react";
import { createRoot } from "react-dom/client";

import type { LobbyState } from "../../src/api/lobby.js";
import type { RoundState } from "../../src/api/round.js";
import type { TheoryForm } from "../../src/api/endgame.js";
import { TvView } from "../../src/screens/DisplayScreen.js";
import BriefingTv from "../../src/screens/briefing/BriefingTv.js";
import ReportCards from "../../src/screens/endgame/ReportCards.js";
import TheoryPhone from "../../src/screens/endgame/TheoryPhone.js";
import { hostPages } from "../../src/screens/round/pageSplit.js";
import TvLayout from "../../src/tv/TvLayout.js";
import PhoneFrame from "../../src/shell/PhoneFrame.js";
import MiniGamePhone from "../../src/screens/round/MiniGamePhone.js";
import { RendererRegistry } from "../../src/mini-games/registry.js";
import AgencyLedger from "../../src/shell/AgencyLedger.js";
import {
  PlayClock,
  PlayStrip,
  seatsRef,
  useGameReports,
} from "../../src/screens/round/PlayStrip.js";
import {
  RoundLedger,
  TvTitle,
  nextGameTitle,
} from "../../src/screens/round/TvParts.js";
import steadyHands from "../../../nightcap/mini_games/steady-hands/client/renderer";
import steadyDefinition from "../../../nightcap/mini_games/steady-hands/definitions/0.1.0.json";
import type {
  MiniGameContext,
  MiniGameDefinition,
} from "../../src/mini-game-kit/index.js";
import type { MiniGameState } from "../../src/mini-game-kit/wire-types.js";
import precisionBriefing from "../../../nightcap/mini_games/pin-precision/client/briefing.json";
import quiz from "../../../nightcap/mini_games/battle-of-wits/client/renderer.js";
import lockRace from "../../../nightcap/mini_games/lock-race/client/renderer.js";
import lockDefinition from "../../../nightcap/mini_games/lock-race/definitions/0.1.0.json";
import alibi from "../../../nightcap/mini_games/alibi-hour/client/renderer.js";
import search from "../../../nightcap/mini_games/search-and-find/client/renderer.js";
import searchDefinition from "../../../nightcap/mini_games/search-and-find/definitions/0.2.0.json";
import { copy } from "../../src/shell/copy.js";
import InvestigatePhone from "../../src/screens/round/InvestigatePhone.js";
import {
  ME,
  fakeEngine,
  lobby,
  round,
  withFetch,
} from "../helpers/round-fixtures.js";
import type { FixtureItem } from "../helpers/round-fixtures.js";

declare const FIT_CARD: unknown;
declare const FIT_FONT: string;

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
  budget: 10 + i,
  wins: i,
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
// Where a case-shaped plan puts them: a place has a shape 30 by 20 percent of
// the plan, and the engine's plan rule keeps two shapes at least 32 apart
// across or 22 apart down.
const CASE_SPOTS = [
  [17, 12],
  [50, 35],
  [83, 12],
  [17, 58],
  [50, 81],
  [83, 58],
];
const PLAN_PLACES: NonNullable<RoundState["plan"]>["places"] = CASE_SPOTS.map(
  ([x, y], i) => ({
    subjectId: `place-${i}`,
    number: i + 1,
    kind: "place",
    label: `Place number ${i + 1}`,
    // Half have a short name; the rest print the whole label, wrapped.
    name: i % 2 === 0 ? `Place ${i + 1}` : null,
    x,
    y,
    visitors: EVERYONE,
  }),
);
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

// A reaction on the plan: who made which person squirm, and nothing else.
const SQUIRM = {
  seq: 1,
  participantId: EVERYONE[1],
  subjectId: "person-1",
  subjectLabel: "A person whose name is as long as the longest one",
  subjectName: null,
};
const SQUIRM_PLAN = {
  places: PLAN_PLACES,
  cards: PLAN_CARDS,
  squirms: [SQUIRM],
};

// The living map on a crowded layout, its last place with as long a name as a
// case gives one. `at` says which place each player searched last.
const LONG_PLACE = "The keeper's cupboard beneath the stairs";
const livingPlan = (
  at: readonly number[],
): NonNullable<RoundState["plan"]> => ({
  places: Array.from({ length: 10 }, (_, i) => {
    const visitors = EVERYONE.filter((_, player) => at[player] === i);
    return {
      subjectId: `dense-${i}`,
      number: i + 1,
      kind: "place",
      label: `Place number ${i + 1}`,
      name: i === 9 ? LONG_PLACE : null,
      x: 50,
      y: 50,
      visitors,
      searched: visitors.length > 0,
    };
  }),
  cards: [],
  squirms: [],
  whereabouts: at.map((place, i) => ({
    seq: i + 1,
    participantId: EVERYONE[i],
    subjectId: `dense-${place}`,
  })),
});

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

// The mini-games' own TV screens, mounted inside the panel as the real stage
// does, with long invented names and questions.
function Game({
  game,
  state,
  definition,
  seats = 4,
  trouble = false,
}: {
  game: typeof quiz;
  state: Record<string, unknown>;
  definition?: Record<string, unknown>;
  seats?: number;
  // The engine is out of reach while the game is up.
  trouble?: boolean;
}) {
  const stage = useRef<HTMLElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const { quip, scores, clock } = useGameReports(panel);
  const over = Boolean(state.resultHold);
  const players = PLAYERS.slice(0, seats);
  useEffect(() => {
    const mounted = game.mount(stage.current!, {
      surface: "shared_display",
      characterId: "",
      participantId: "display",
      definition: definition ?? {
        duration_seconds: 20,
        rules: { period_ms: 2000, target_half_width_ms: 100 },
      },
      state: {
        status: "active",
        runId: "run",
        runtimeState: {},
        mySubmissions: [],
        resultHold: null,
        playerNames: Object.fromEntries(
          PLAYERS.map((p, i) => [EVERYONE[i], p.name]),
        ),
        deadlineAt: new Date(Date.now() + 18_000).toISOString(),
        ...state,
      },
      submit: async () => ({ isAccepted: false }),
    } as unknown as MiniGameContext);
    return () => mounted.unmount();
  }, [game, state]);
  return (
    <main className="tv-root">
      <TvLayout
        title={<TvTitle title={nextGameTitle(game.gameId)} />}
        aside={over ? undefined : <PlayClock clock={clock} />}
        play={
          over
            ? undefined
            : {
                quip: quip ?? LONG_QUIP,
                trouble: trouble ? copy.vesper.engineUnreachable : null,
              }
        }
        vesper="Eyes up here. I am watching your hands, all of them."
        players={
          over ? (
            <RoundLedger players={players} />
          ) : (
            <PlayStrip players={players} scores={scores} />
          )
        }
      >
        <div
          ref={(element) => {
            panel.current = element;
            seatsRef(players)(element);
          }}
          className="tv-mini-game tv-panel"
        >
          <div>
            <section ref={stage} className="mini-game-stage" />
          </div>
        </div>
      </TvLayout>
    </main>
  );
}

// As long as Vesper's longest reaction gets with three long names in it.
const LONG_QUIP =
  "Maximiliana Quil told the truth. Bartholomew Wynn & Wilhelmina Brown & Montgomery Wells spotted it.";

const QUESTION = {
  index: 0,
  total: 14,
  kind: "choice",
  prompt:
    "Which of these invented lighthouse keepers painted the whole tower purple while everybody else was out to lunch on a Tuesday ok?",
  options: [
    "The one with the very tall green hat",
    "Somebody who only ever walked backwards",
    "Her cousin from the umbrella factory",
    "A goose that had the keys all along now",
  ].map((label, i) => ({ id: `o${i}`, label })),
  lives: Object.fromEntries(EVERYONE.map((id) => [id, 3])),
  scores: Object.fromEntries(EVERYONE.map((id) => [id, 12])),
  locked: EVERYONE.slice(0, 2),
};
// The longest question in the bank is shorter than this, and a typed answer
// may be 40 characters.
const ALIBI = {
  players: EVERYONE,
  seats: Object.fromEntries(EVERYONE.map((id) => [id, id])),
  subject: "p0",
  question:
    "What would this person rescue first from a burning lighthouse full of geese?",
  turn: 0,
  ready: ["p1", "p2"],
  scores: { p0: 0, p1: 12, p2: 4, p3: 2 },
  revealed: [] as unknown[],
};
const ALIBI_CARD = {
  id: 1,
  text: "A brass trumpet wrapped in wet newspaper",
  author: "p0",
  truth: true,
  voters: ["p1", "p2", "p3"],
};
const alibiAt = (phase: string, more: Record<string, unknown> = {}) => ({
  runtimeState: { ...ALIBI, phase, ...more },
});
const RANKED = EVERYONE.map((id) => [id]);
const hold = (standing: string[][]) => ({
  status: "completed",
  deadlineAt: null,
  resultHold: {
    phaseEntry: 3,
    standing,
    landingMarks: Object.fromEntries(
      EVERYONE.map((id, i) => [id, 300 + i * 200]),
    ),
  },
});
const FLOOR = {
  // Every real thing: the list is as full as it gets, and the longest name in
  // the game is on a wanted card.
  items: searchDefinition.authored_content.items,
  wanted: ["sunscreen", "duck", "starfish"],
  claims: { heel: ["p0"], whistle: ["p1"] },
  found: { heel: [0.3, 0.6], whistle: [0.6, 0.6] },
  points: { p0: 3, p1: 2, p2: 1, p3: 0 },
  racers: EVERYONE,
  seats: Object.fromEntries(EVERYONE.map((id, i) => [id, i])),
  freeze_ms: 1500,
  misses: {},
};

const GAMES: Screen[] = (
  [
    [
      "quiz question",
      quiz,
      { runtimeState: { stage: { ...QUESTION, phase: "question" } } },
      [QUESTION.prompt, ...QUESTION.options.map((o) => o.label)],
    ],
    [
      "quiz question, late",
      quiz,
      {
        runtimeState: {
          stage: {
            ...QUESTION,
            phase: "question",
            lives: { p0: 3, p1: 2, p2: 1, p3: 0 },
            van: { p3: 4 },
            scores: { p0: 12, p1: 12, p2: 8, p3: 4 },
            standing: [["p0"], ["p1"], ["p2"], ["p3"]],
          },
        },
      },
      [QUESTION.prompt, NAMES[3], "In the van"],
    ],
    [
      "quiz countdown",
      quiz,
      {
        deadlineAt: new Date(Date.now() + 60_000).toISOString(),
        runtimeState: {
          stage: { ...QUESTION, phase: "question", answer_seconds: 1 },
        },
      },
      ["Eyes up"],
    ],
    [
      "quiz reveal",
      quiz,
      {
        runtimeState: {
          stage: {
            ...QUESTION,
            phase: "reveal",
            answer: ["o1"],
            correct: EVERYONE,
            standing: RANKED,
          },
        },
      },
      [`✓ ${QUESTION.options[1].label}`],
    ],
    ["quiz result", quiz, hold(RANKED), [`Winner: ${NAMES[0]}`]],
    ["quiz tie", quiz, hold([EVERYONE]), ["Nobody gets the sleuth"]],
    [
      "search floor",
      search,
      { runtimeState: FLOOR },
      [NAMES[3], ...FLOOR.items.map((it) => it.label)],
    ],
    [
      "search result",
      search,
      hold(RANKED),
      [`${NAMES[0]} found the most! +1 sleuth`],
    ],
    ["search tie", search, hold([EVERYONE]), ["Nobody gets the sleuth"]],
    [
      "search, a find and lights out",
      search,
      { runtimeState: { ...FLOOR, double_at: new Date(0).toISOString() } },
      ["Lights out! Double points!"],
    ],
    ["alibi writing", alibi, alibiAt("write"), [ALIBI.question, NAMES[3]]],
    ["alibi voting", alibi, alibiAt("vote"), [ALIBI.question, "Locked in"]],
    ["alibi suspense", alibi, alibiAt("suspense"), ["Who wrote it?"]],
    [
      "alibi reveal",
      alibi,
      alibiAt("reveal", { revealed: [ALIBI_CARD] }),
      [ALIBI_CARD.text, ...NAMES.slice(1)],
    ],
    [
      "alibi winner",
      alibi,
      alibiAt("result", { winners: ["p0"] }),
      [`${NAMES[0]} wins!`],
    ],
  ] as Array<[string, typeof quiz, Record<string, unknown>, string[]]>
).map(([name, game, state, expect]) => ({
  name,
  element: <Game key={name} game={game} state={state} />,
  expect,
}));
// Steady Hands on the TV (#658), drawn by its own package into the stage: four
// long names, taps near both ends of the lock, and the reveal.
const PIN = steadyDefinition.rules.pins;
const LEAD = steadyDefinition.rules.lead_ms;
const PIN_MS = steadyDefinition.rules.pin_ms;
const pinAt = (pin: number, fraction: number) =>
  LEAD + pin * PIN_MS + Math.round(PIN[pin].period_ms * fraction);

function SteadyHandsTv(props: {
  at: number;
  taps?: Record<string, (number | null)[]>;
  resultHold?: MiniGameState["resultHold"];
}) {
  const stage = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    const duration = steadyDefinition.duration_seconds * 1000;
    const serverMs = Date.now();
    const view = steadyHands.mount(stage.current!, {
      surface: "shared_display",
      sessionId: "game-uuid-1111",
      participantId: "display",
      characterId: "",
      definition: steadyDefinition as unknown as MiniGameDefinition,
      submit: async () => ({ submissionId: "x", isAccepted: true }),
      onEvent: () => () => {},
      reportPerf: () => {},
      state: {
        runId: "run",
        gameId: "steady-hands",
        status: props.resultHold ? "completed" : "active",
        deadlineAt: new Date(serverMs - props.at + duration).toISOString(),
        runtimeState: {
          contenders: EVERYONE,
          pressed: [],
          taps: props.taps ?? {},
        },
        resultHold: props.resultHold,
        mySubmissions: [],
        playerNames: Object.fromEntries(
          PLAYERS.map((p) => [p.participantId, p.name]),
        ),
      },
    });
    return () => view.unmount();
  }, [props]);
  return createElement(
    TvLayout,
    {
      round: playing({ phase: "mini_game" }),
      title: createElement(TvTitle, { title: "Steady Hands" }),
      vesper: copy.vesper.miniGame,
    },
    createElement(
      "div",
      { className: "tv-mini-game tv-panel" },
      createElement("div", {
        ref: stage,
        className: "mini-game-stage",
      }),
    ),
  );
}

const STEADY_TAPS = {
  p0: [pinAt(0, 0.01), pinAt(1, 0.16), null],
  p1: [pinAt(0, 0.49), null, null],
  p2: [pinAt(0, 0.25), pinAt(1, 0.5), null],
  p3: [null, pinAt(1, 0.08), null],
};

const LOCK_ZERO = Object.fromEntries(EVERYONE.map((id) => [id, 0]));
const LOCK = {
  racers: EVERYONE,
  seats: Object.fromEntries(EVERYONE.map((id) => [id, id])),
  total: 4,
  seed: 120,
  opens_at: new Date(Date.now() - 20_000).toISOString(),
  pins: { p0: 3, p1: 2, p2: 1, p3: 0 },
  since: Object.fromEntries(EVERYONE.map((id) => [id, 3000])),
  jam_until: { ...LOCK_ZERO, p3: Date.now() * 2 },
  lock_until: { ...LOCK_ZERO },
  finish: {},
  reached: { ...LOCK_ZERO },
  hits: { ...LOCK_ZERO },
  misses: { ...LOCK_ZERO },
  last: Object.fromEntries(EVERYONE.map((id) => [id, [0, ""]])),
};
// The same games with fewer people at the table.
const FEWER: Screen[] = [2, 3].flatMap((seats) => {
  const who = EVERYONE.slice(0, seats);
  const few = <T,>(all: Record<string, T>) =>
    Object.fromEntries(who.map((id) => [id, all[id]]));
  const screens: Array<[string, unknown, Record<string, unknown>, unknown?]> = [
    [
      "quiz",
      quiz,
      {
        stage: {
          ...QUESTION,
          phase: "question",
          lives: few(QUESTION.lives),
          scores: few(QUESTION.scores),
        },
      },
    ],
    ["search", search, { ...FLOOR, racers: who }],
    [
      "alibi writing",
      alibi,
      { ...ALIBI, phase: "write", players: who, ready: ["p1"] },
    ],
    ["lock race", lockRace, { ...LOCK, racers: who }, lockDefinition],
  ];
  return screens.map(([name, game, runtimeState, definition]) => ({
    name: `${name}, ${seats} players`,
    element: (
      <Game
        key={`${name}${seats}`}
        game={game as typeof quiz}
        definition={definition as Record<string, unknown> | undefined}
        state={{ runtimeState }}
        seats={seats}
      />
    ),
    expect: NAMES.slice(0, seats),
  }));
});

const TROUBLE: Screen[] = (
  [
    ["quiz", quiz, { stage: { ...QUESTION, phase: "question" } }],
    ["search", search, FLOOR],
    [
      "alibi reveal",
      alibi,
      alibiAt("reveal", { revealed: [ALIBI_CARD] }).runtimeState,
    ],
    ["lock race", lockRace, LOCK, lockDefinition],
  ] as Array<[string, unknown, Record<string, unknown>, unknown?]>
).map(([name, game, runtimeState, definition]) => ({
  name: `${name}, engine out of reach`,
  element: (
    <Game
      key={`${name} trouble`}
      game={game as typeof quiz}
      definition={definition as Record<string, unknown> | undefined}
      state={{ runtimeState }}
      trouble
    />
  ),
  expect: [copy.vesper.engineUnreachable],
}));

const lockScreen = (
  name: string,
  state: Record<string, unknown>,
  expect: string[],
): Screen => ({
  name,
  element: (
    <Game
      key={name}
      game={lockRace as unknown as typeof quiz}
      definition={lockDefinition as unknown as Record<string, unknown>}
      state={state}
    />
  ),
  expect,
});

const SCREENS: Screen[] = [
  ...GAMES,
  ...FEWER,
  ...TROUBLE,
  lockScreen("lock race lanes", { runtimeState: LOCK }, [
    NAMES[0],
    NAMES[3],
    "Set all four pins first!",
  ]),
  lockScreen(
    "lock race result",
    {
      runtimeState: {
        ...LOCK,
        pins: { p0: 4, p1: 3, p2: 1, p3: 0 },
        finish: { p0: 34_200 },
      },
      ...hold(RANKED),
    },
    [`${NAMES[0]} wins. +1 sleuth`, "4 pins in 31.2 s"],
  ),
  lockScreen("lock race tie", { runtimeState: LOCK, ...hold([EVERYONE]) }, [
    "Nobody gets the sleuth",
  ]),
  {
    // No game draws the strip yet; four long names are the most it must hold.
    name: "the Agency Ledger, four players",
    element: (
      <main className="tv-root">
        <TvLayout
          vesper={copy.vesper.miniGame}
          players={
            <AgencyLedger
              labels={{
                sleuths: (n) => (n === 1 ? "sleuth" : "sleuths"),
                wins: (n) => (n === 1 ? "win" : "wins"),
              }}
              players={NAMES.map((name, i) => ({
                id: `p${i}`,
                name,
                seat: (i + 1) as 1 | 2 | 3 | 4,
                sleuths: 10 + i,
                wins: i,
              }))}
            />
          }
        >
          <div className="tv-panel">
            <p className="tv-text">Invented words for the stage.</p>
          </div>
        </TvLayout>
      </main>
    ),
    expect: NAMES,
  },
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
      `${NAMES[2]} shows:`,
      SHOWN_LONG[2],
      `${NAMES[0]} shows:`,
      SHOWN_LONG[0],
    ],
  },
  {
    // Two finds as long as any in a real case, under long names.
    name: "choices, two long finds",
    element: active({
      phase: "choices",
      plan: {
        places: PLAN_PLACES,
        cards: PLAN_CARDS.slice(-2).map((card) => ({
          ...card,
          found: [
            { ...card.found[0], name: null, label: LONG[0].slice(0, 101) },
          ],
        })),
      },
    }),
    // The newest always stays, whatever steps back for it.
    expect: [LONG[0].slice(0, 101)],
  },
  {
    // The plan is up first; then a reaction arrives and fills the side.
    name: "choices, a person squirms",
    element: active({
      phase: "choices",
      plan: { places: PLAN_PLACES, cards: PLAN_CARDS },
    }),
    turns: [
      active({
        phase: "choices",
        plan: { places: PLAN_PLACES, cards: PLAN_CARDS },
      }),
      active({ phase: "choices", plan: SQUIRM_PLAN }),
    ],
    expect: [copy.round.tvSquirm(NAMES[1], SQUIRM.subjectLabel)],
  },
  {
    // Four long names walk at once.
    name: "choices, everybody searches at once",
    element: active({ phase: "choices", plan: livingPlan([]) }),
    turns: [
      active({ phase: "choices", plan: livingPlan([]) }),
      active({ phase: "choices", plan: livingPlan([0, 1, 2, 3]) }),
    ],
    expect: NAMES.map((name) => copy.round.tvSearched(name)),
  },
  {
    // One agent, on their last sleuth, somewhere with a long name.
    name: "choices, one agent searches",
    element: active({ phase: "choices", plan: livingPlan([]) }),
    turns: [
      active({ phase: "choices", plan: livingPlan([]) }),
      active({
        phase: "choices",
        players: PLAYERS.map((p) => ({ ...p, budget: 1 })),
        plan: livingPlan([9]),
      }),
    ],
    expect: [copy.round.tvSearched(NAMES[0]), LONG_PLACE, copy.round.left(1)],
  },
  {
    name: "choices, a place nobody has searched",
    element: active({ phase: "choices", plan: livingPlan([]) }),
    turns: [
      active({ phase: "choices", plan: livingPlan([]) }),
      active({ phase: "choices", plan: livingPlan([]) }),
    ],
    expect: [copy.round.tvUnsearched],
  },
  {
    // A new round: everybody still stands where they were in the last one,
    // which this round's map does not mark.
    name: "choices, a new round with new places",
    element: active({
      phase: "choices",
      plan: {
        ...livingPlan([0, 1, 2, 3]),
        places: livingPlan([]).places.slice(4),
      },
    }),
    expect: ["On the table"],
  },
  {
    name: "choices, somebody shows a long find",
    element: active({ phase: "choices", plan: livingPlan([0, 1, 2, 3]) }),
    turns: [
      active({ phase: "choices", plan: livingPlan([0, 1, 2, 3]) }),
      active({
        phase: "choices",
        plan: {
          ...livingPlan([0, 1, 2, 3]),
          cards: [
            {
              ...PLAN_CARDS[3],
              found: [
                { label: LONG[0].slice(0, 160), name: null, drawing: "letter" },
              ],
            },
          ],
        },
      }),
    ],
    expect: [LONG[0].slice(0, 160)],
  },
  ...(
    [
      ["the lights go out", 100, [true, false, true, false]],
      ["the last lamp", 20, [false, true, false, false]],
      ["every report sealed", 90, [true, true, true, true]],
    ] as const
  ).map(([name, secondsLeft, locked]) => ({
    name: `last call, ${name}`,
    element: active({
      phase: "commit",
      secondsLeft,
      plan: livingPlan([0, 1, 1, 9]),
      players: PLAYERS.map((p, i) => ({ ...p, locked: locked[i] })),
    }),
    expect: [...NAMES, copy.endgame.lastCallPrompt],
  })),
  {
    name: "bridge",
    element: active({ phase: "bridge" }),
    expect: LONG.slice(0, 2),
  },
  {
    // One line of his own: said in his box, at the longest a script line runs.
    name: "bridge, one line from Vesper",
    element: active({
      phase: "bridge",
      lines: [
        { ...lines([LONG.join(" ").slice(0, 360)])[0], speaker: "Vesper" },
      ],
    }),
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
    ...turned({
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
    name: "report counts",
    element: hostPaced({
      phase: "result",
      closing: {
        result: {
          decided_by: "closest_tie",
          winner_deferred: true,
          report_size: 4,
          winners: [],
          players: EVERYONE.map((participant_id, correct_count) => ({
            participant_id,
            correct_count: Math.min(2, correct_count),
            solved: false,
          })),
        },
      },
    }),
    expect: NAMES,
  },
  {
    name: "shared evening win",
    element: hostPaced({
      phase: "winner",
      closing: {
        result: {
          decided_by: "duel_shared",
          winner_deferred: false,
          report_size: 4,
          winners: EVERYONE.map((participant_id) => ({
            participant_id,
            proof: null,
          })),
          players: EVERYONE.map((participant_id) => ({
            participant_id,
            correct_count: 2,
            solved: false,
          })),
        },
      },
    }),
    expect: NAMES,
  },
  {
    name: "sudden death briefing",
    element: createElement(
      "main",
      { className: "tv-root" },
      createElement(BriefingTv, {
        round: playing({
          phase: "mini_game",
          eligibleToPlay: EVERYONE.slice(0, 2),
          briefing: {
            gameId: "pin-precision",
            definitionVersion: "0.1.0",
            tieBreakAttempt: 1,
          },
        }),
        load: async () => precisionBriefing,
      }),
    ),
    expect: precisionBriefing.rules,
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
    // Nobody has a line of their own, so the awards have the stage.
    name: "postmortem, awards alone",
    ...turned({
      phase: "recap",
      closing: {
        recap: {
          lines: [],
          // Every award there is, the first of them shared by the whole table.
          awards: [
            { kind: "investigations_used", participants: EVERYONE },
            {
              kind: "subjects_looked_into",
              participants: EVERYONE.slice(0, 2),
            },
            { kind: "investigations_left", participants: EVERYONE.slice(3) },
          ],
        },
      },
    }),
    expect: NAMES,
  },
  {
    name: "verdict, nobody caught",
    element: hostPaced({
      phase: "result",
      closing: {
        result: {
          decided_by: "closest",
          solution_sealed: true,
          winner_deferred: true,
          report_size: 4,
          winners: [],
          players: EVERYONE.map((participant_id) => ({
            participant_id,
            correct_count: null,
            solved: false,
          })),
        },
      },
    }),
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
  {
    name: "steady hands, pins landing",
    element: createElement(SteadyHandsTv, {
      at: pinAt(0, 0.2),
      taps: STEADY_TAPS,
    }),
    expect: [...NAMES, "Pin 1 of 3"],
    moving: true,
  },
  {
    name: "steady hands, the reveal",
    element: createElement(SteadyHandsTv, {
      at: 25_000,
      resultHold: {
        phaseEntry: 4,
        standing: [["p2"], ["p0", "p1"], ["p3"]],
        landingMarks: STEADY_TAPS,
      },
    }),
    expect: [...NAMES, "Wilhelmina Brown takes the extra sleuth."],
    moving: true,
  },
];

// This page has no server, so the map's manifest is answered here, with the
// subjects these screens invent, and the missing picture is kept from swapping
// the map for its list. map-plate.test.tsx measures the real picture.
// Coordinates only, with invented subjects. This crowded layout exercises
// the same edge and spacing constraints as the approved map.
const DENSE_POINTS = [
  [66, 32],
  [76.5, 20.7],
  [61.6, 73.8],
  [39.8, 15.9],
  [50.5, 79.4],
  [90, 29.3],
  [6.8, 48.3],
  [35.5, 80.4],
  [61.3, 8.6],
  [18.2, 81.4],
];
const MAP_POINTS: Array<[string, number, number]> = [
  ...CASE_SPOTS.map(([x, y], i): [string, number, number] => [
    `place-${i}`,
    x,
    y,
  ]),
  ["boat", 17, 12],
  ["lamp", 83, 12],
  ["pump", 50, 35],
  ["ticket", 17, 58],
  ["net", 83, 58],
  ["vault", 50, 81],
  ...DENSE_POINTS.map(([x, y], i): [string, number, number] => [
    `dense-${i}`,
    x,
    y,
  ]),
];
function serveMap(before: typeof fetch): typeof fetch {
  return (async (input: RequestInfo | URL, init?: RequestInit) =>
    String(input) === "/assets/maps/practice/manifest.json"
      ? new Response(
          JSON.stringify({
            version: 1,
            id: "fit",
            image: { file: "none.jpg", width: 1920, height: 1080 },
            title: "The map",
            key: [],
            pins: MAP_POINTS.map(([subject, x, y]) => ({
              subject,
              kind: "place",
              x: x / 100,
              y: y / 100,
              icon: subject.startsWith("dense-") ? "painted" : "place",
              label: "below",
            })),
          }),
        )
      : before(input, init)) as typeof fetch;
}
window.fetch = serveMap(window.fetch.bind(window));
window.addEventListener(
  "error",
  (event) => {
    const at = event.target;
    if (at instanceof HTMLImageElement && at.classList.contains("sp-image")) {
      event.stopImmediatePropagation();
    }
  },
  true,
);

// What the map must satisfy wherever it is drawn (phone or TV): it is the
// picture and not the fallback list, every pin's centre is on it, and a phone's
// pin is big enough to tap.
function planProblems(tag: string): string[] {
  const out: string[] = [];
  const plan = document.querySelector<HTMLElement>(".rd-plan");
  if (!plan) return [`${tag}: no plan is drawn`];
  const frame = plan.querySelector<HTMLElement>(".sp-view");
  if (!frame) return [`${tag}: the map's picture is not drawn`];
  const planBox = frame.getBoundingClientRect();
  const pins = [...frame.querySelectorAll<HTMLElement>(".rd-pin")];
  if (pins.length === 0) out.push(`${tag}: the map has no pins`);
  for (const pin of pins) {
    const box = pin.getBoundingClientRect();
    const who = clip(pin.textContent ?? "?");
    const x = box.left + box.width / 2;
    const y = box.top + box.height / 2;
    if (
      x < planBox.left ||
      x > planBox.right ||
      y < planBox.top ||
      y > planBox.bottom
    ) {
      out.push(`${tag}: the pin of "${who}" is off the map`);
    }
    if (pin.tagName === "BUTTON" && (box.width < 44 || box.height < 44)) {
      out.push(`${tag}: the pin of "${who}" is too small to tap`);
    }
  }
  // The TV's agents: whole, on the map, and no number under another's token.
  const agents = [
    ...frame.querySelectorAll<HTMLElement>(".sp-agent:not([data-away])"),
  ].map((agent) => ({
    seat: agent.textContent,
    box: agent.getBoundingClientRect(),
  }));
  agents.forEach((a, i) => {
    if (outside(a.box, planBox, 1, 1))
      out.push(`${tag}: agent ${a.seat} is cut off by the map's edge`);
    for (const b of agents.slice(i + 1)) {
      const apart = Math.hypot(a.box.x - b.box.x, a.box.y - b.box.y);
      if (apart < a.box.width * 0.85)
        out.push(`${tag}: agent ${a.seat} covers agent ${b.seat}`);
    }
  });
  // D-194: nothing beside or on the TV's map is under 40px at 1080p.
  for (const node of document.querySelectorAll<HTMLElement>(
    ".tv-plan-stage :is(p, li, h2, strong, span)",
  )) {
    const words = [...node.childNodes].some(
      (child) => child.nodeType === 3 && child.textContent?.trim(),
    );
    if (!words || node.closest(".rd-pin")) continue;
    if (node.getClientRects().length === 0) continue;
    const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
    if (parseFloat(getComputedStyle(node).fontSize) < rem * 2.5 - 0.1)
      out.push(`${tag}: "${clip(node.textContent ?? "")}" is under 40px`);
  }
  return out;
}

// A phone's investigate screen, as the real screen draws it, with a plan of
// six places shaped like a case's: one with nothing yet, three found with
// pictures, one the player cannot open until they find something, and one
// whose name is as long as a name may be.
const PHONE_PLACES: Array<[string, string, string, number, number, number]> = [
  ["boat", "Boat shed", "Boat shed", 17, 12, 1],
  ["lamp", "The lamp room", "Lamp room", 83, 12, 2],
  ["pump", "Pressure pumps", "Pressure pumps", 50, 35, 3],
  ["ticket", "The ticket office", "Ticket office", 17, 58, 4],
  ["net", "Old net store", "Old net store", 83, 58, 5],
];
function phoneItems(): FixtureItem[] {
  return PHONE_PLACES.map(([id, label, name, x, y, number], i) => ({
    opportunity_id: `opp-${id}`,
    subject_id: id,
    subject_kind: "place",
    subject_label: label,
    subject_name: name,
    label: `Look around the ${label}`,
    cost: 1,
    taken: i === 1 || i === 2 || i === 4,
    content: "Words nobody reads in this test.",
    gives: [],
    plan: { x, y, number },
    found:
      i === 1 || i === 2 || i === 4
        ? [
            {
              concept_id: `c-${id}`,
              label: "A found thing",
              name: "Found thing",
              drawing: ["key", "ledger", "letter"][i % 3],
            },
          ]
        : [],
  }));
}

async function runPhone(width: number) {
  const engine = fakeEngine({ budget: 3, items: phoneItems() });
  engine.lockedPlaces = [
    {
      subject_id: "vault",
      subject_kind: "place",
      subject_label: "The strong room",
      subject_name: "Strong room",
      plan_x: 50,
      plan_y: 81,
      plan_number: 6,
    },
  ];
  const problems: string[] = [];
  document.documentElement.setAttribute("data-reduce-motion", "always");
  engine.fetch = serveMap(engine.fetch);
  await withFetch(engine, async () => {
    const host = document.createElement("div");
    host.className = "sh-phone";
    host.style.width = `${width}px`;
    host.style.boxSizing = "border-box";
    document.body.style.margin = "0";
    document.body.append(host);
    const root = createRoot(host);
    root.render(
      createElement(InvestigatePhone, {
        sessionId: "game-uuid-1111",
        lobby: lobby(),
        round: round({ phase: "choices" }),
        seat: { participantId: ME, displayName: "Jordan" },
        getToken: async () => "player-sign-in",
      }),
    );
    for (let i = 0; i < 50 && !document.querySelector(".rd-pin"); i += 1) {
      await sleep(100);
    }
    await sleep(500);
    await document.fonts.ready;
    problems.push(...planProblems(`phone ${width}`));
    const pins = [...host.querySelectorAll(".sp-view button.rd-pin")];
    const names = pins.map((pin) => pin.getAttribute("aria-label") ?? "");
    if (
      pins.length !== 6 ||
      names.some((name) => !name) ||
      new Set(names).size !== 6
    ) {
      problems.push(`phone ${width}: expected six uniquely named map buttons`);
    }
    if (host.querySelector(".rd-legend-row")) {
      problems.push(`phone ${width}: duplicate map list is visible`);
    }
    if (host.scrollWidth > width + 1) {
      problems.push(`phone ${width}: the page scrolls sideways`);
    }
    const found = document.querySelectorAll(".rd-pin-found").length;
    const lockedPins = document.querySelectorAll(".rd-pin-locked").length;
    if (found !== 3 || lockedPins !== 1) {
      problems.push(`phone ${width}: expected 3 found and 1 locked shapes`);
    }
    root.unmount();
    host.remove();
  });
  return problems;
}

async function runDensePhone(width: number, roundNumber: number) {
  const tag = `dense phone ${width}, round ${roundNumber}`;
  const points = DENSE_POINTS.map(([x, y], i) => ({
    id: `dense-${i}`,
    name: `Room ${i + 1}`,
    x,
    y,
    number: i + 1,
  }));
  const isFuture = (i: number) => roundNumber < 4 && i % 3 === roundNumber % 3;
  const engine = fakeEngine({
    budget: 5,
    items: points
      .filter((_, i) => !isFuture(i))
      .map((p) => ({
        opportunity_id: `search-${p.id}`,
        subject_id: p.id,
        subject_kind: "place",
        subject_label: p.name,
        subject_name: p.name,
        label: `Search ${p.name}`,
        cost: 1,
        taken: false,
        content: "An invented finding.",
        gives: [],
        plan: { x: p.x, y: p.y, number: p.number },
        found: [],
      })),
  });
  engine.lockedPlaces = points
    .filter((_, i) => isFuture(i))
    .map((p) => ({
      subject_id: p.id,
      subject_kind: "place",
      subject_label: p.name,
      subject_name: p.name,
      plan_x: p.x,
      plan_y: p.y,
      plan_number: p.number,
      opens_round: roundNumber + 1,
    }));
  engine.fetch = serveMap(engine.fetch);
  const problems: string[] = [];
  await withFetch(engine, async () => {
    const host = document.createElement("div");
    host.className = "sh-phone";
    host.style.width = `${width}px`;
    host.style.boxSizing = "border-box";
    document.body.append(host);
    const root = createRoot(host);
    root.render(
      createElement(InvestigatePhone, {
        sessionId: `dense-${roundNumber}`,
        lobby: lobby(),
        round: round({ phase: "choices", beatName: `Round ${roundNumber}` }),
        seat: { participantId: ME, displayName: "Jordan" },
        getToken: async () => "player-sign-in",
      }),
    );
    for (let i = 0; i < 50 && !host.querySelector(".rd-pin"); i++)
      await sleep(100);
    await document.fonts.ready;
    await sleep(100);
    problems.push(...planProblems(tag));
    const frame = host.querySelector(".sp-view")!.getBoundingClientRect();
    const markers = [
      ...host.querySelectorAll<HTMLElement>(
        ".sp-view .rd-pin-price, .sp-view .rd-pin-round, .sp-view .rd-pin-name:not(.sp-name-off)",
      ),
    ].map((el) => ({
      box: el.getBoundingClientRect(),
      text: el.closest("button")?.getAttribute("aria-label") ?? "",
    }));
    if (markers.length !== points.length)
      problems.push(
        `${tag}: expected one visible marker per pin, got ${markers.length}`,
      );
    for (const [i, a] of markers.entries()) {
      if (
        a.box.left < frame.left ||
        a.box.top < frame.top ||
        a.box.right > frame.right ||
        a.box.bottom > frame.bottom
      )
        problems.push(`${tag}: ${a.text} marker leaves map`);
      for (const b of markers.slice(i + 1)) {
        if (
          Math.min(a.box.right, b.box.right) >
            Math.max(a.box.left, b.box.left) &&
          Math.min(a.box.bottom, b.box.bottom) > Math.max(a.box.top, b.box.top)
        )
          problems.push(`${tag}: ${a.text} overlaps ${b.text}`);
      }
    }
    root.unmount();
    host.remove();
  });
  return problems;
}

async function runReport(width: number, capture?: "expanded" | "focused") {
  const labels = ["Suspect", "Motive", "Method", "Evidence"];
  const form: TheoryForm = {
    open: true,
    phase_entry: 7,
    deadline_at: null,
    seconds_left: 30,
    four_card_report: true,
    account: [],
    proof_options: [],
    theory: {
      state: "drafting",
      answers: { card0: "pick0" },
      proof: null,
      revision: 1,
    },
    slots: labels.map((label, i) => ({
      slot_id: `card${i}`,
      label,
      kind: "concept",
      options: SHOWN_LONG.map((words, j) => ({
        value: `pick${j}`,
        label: words,
        text: null,
      })),
    })),
  };
  const host = document.createElement("div");
  host.className = "sh-phone endgame-theory";
  host.style.width = `${width}px`;
  document.body.append(host);
  const root = createRoot(host);
  root.render(
    createElement(ReportCards, {
      form,
      locked: false,
      busy: false,
      confirm: false,
      setConfirm() {},
      async save() {},
      async lock() {},
    }),
  );
  for (let i = 0; i < 50 && !host.querySelector("nav"); i += 1)
    await sleep(100);
  await document.fonts.ready;
  const tabs = [
    ...host.querySelectorAll<HTMLButtonElement>(".report-card-tab"),
  ];
  const cards = [...host.querySelectorAll<HTMLFieldSetElement>(".report-card")];
  if (capture) {
    if (capture === "expanded") for (const card of cards) card.hidden = false;
    document.body.dataset.compare = capture;
    document.body.dataset.reportHeight = String(
      Math.ceil(host.getBoundingClientRect().height),
    );
    return [];
  }
  const problems: string[] = [];
  if (tabs.length !== labels.length)
    problems.push("expected all four card tabs");
  for (const tab of tabs) {
    tab.click();
    await sleep(100);
    if (cards.filter((card) => !card.hidden).length !== 1)
      problems.push("expected one expanded card");
    for (const node of host.querySelectorAll<HTMLElement>(
      "h1, legend, button, small, button span",
    )) {
      if (node.getClientRects().length === 0) continue;
      const css = getComputedStyle(node);
      if (Number.parseFloat(css.fontSize) < 11)
        problems.push("font below 11px");
      if (
        css.textOverflow === "ellipsis" ||
        (node.scrollWidth > node.clientWidth + 1 && node.clientWidth > 0)
      ) {
        problems.push(`text does not fit: ${node.textContent}`);
      }
    }
    if (host.scrollWidth > width + 1) problems.push("report scrolls sideways");
  }
  root.unmount();
  host.remove();
  return [...new Set(problems)];
}

// The Evidence card with a full notebook: 40 finds with long names, some
// starred, one chosen and one open, on a phone at the usual and the largest
// text size. Nothing may be cut off or spill sideways, and every tap target
// keeps its 44px (AW-462).
async function runEvidence(width: number) {
  const FINDS = 40;
  const sources = [
    ["The harbourmaster with the very long title", "person"],
    ["Aunt Perpetua", "person"],
    ["The drawing room with the unfinished ceiling", "place"],
    ["Boathouse", "place"],
    [null, null],
  ] as const;
  const options = Array.from({ length: FINDS }, (_, j) => ({
    value: `pick${j}`,
    label: `${SHOWN_LONG[j % SHOWN_LONG.length]} (${j})`,
    text: `${TALK_LONG} ${TALK_LONG}`,
  }));
  const finds = options.map((option, j) => {
    const [foundFrom, foundKind] = sources[j % sources.length];
    return {
      conceptId: option.value,
      label: option.label,
      text: option.text,
      foundFrom,
      foundKind,
      roundTitle: null,
      roundNumber: null,
    };
  });
  const form: TheoryForm = {
    open: true,
    phase_entry: 7,
    deadline_at: null,
    seconds_left: 30,
    four_card_report: true,
    account: [],
    proof_options: [],
    theory: {
      state: "drafting",
      answers: { card0: "pick3" },
      proof: null,
      revision: 1,
    },
    slots: [{ slot_id: "card0", label: "Evidence", kind: "concept", options }],
  };
  const problems: string[] = [];
  for (const size of ["normal", "xlarge"]) {
    document.documentElement.setAttribute("data-text-size", size);
    const host = document.createElement("div");
    host.className = "sh-phone";
    host.style.width = `${width}px`;
    // Holds the fixed seal sheet to the phone's width, whatever the window's.
    host.style.transform = "translateZ(0)";
    host.style.height = `${window.innerHeight}px`;
    host.style.overflowY = "auto";
    document.body.append(host);
    const root = createRoot(host);
    const show = (confirm: boolean) =>
      root.render(
        createElement(ReportCards, {
          form,
          finds,
          starred: new Set(["pick1", "pick7"]),
          locked: false,
          busy: false,
          confirm,
          setConfirm() {},
          async save() {},
          async lock() {},
        }),
      );
    show(false);
    for (let i = 0; i < 50 && !host.querySelector(".report-option"); i += 1)
      await sleep(100);
    host
      .querySelector<HTMLButtonElement>('[aria-label^="Evidence: "]')
      ?.click();
    await sleep(100);
    await document.fonts.ready;
    const tag = `${size} text`;
    const rows = host.querySelectorAll(".report-option");
    if (rows.length !== FINDS) problems.push(`${tag}: ${rows.length} finds`);
    if (!host.querySelector(".report-preview"))
      problems.push(`${tag}: no find opened`);
    for (const node of host.querySelectorAll<HTMLElement>(
      ".report-chosen p, .report-preview p, .report-group h3, .report-option, .report-option span, .report-card button",
    )) {
      const css = getComputedStyle(node);
      if (
        css.textOverflow === "ellipsis" ||
        (node.scrollWidth > node.clientWidth + 1 && node.clientWidth > 0) ||
        (node.scrollHeight > node.clientHeight + 1 &&
          css.overflowY !== "visible")
      )
        problems.push(`${tag}: text does not fit: ${node.textContent}`);
      if (node.tagName === "BUTTON" && node.getBoundingClientRect().height < 44)
        problems.push(`${tag}: a button under 44px: ${node.textContent}`);
    }
    if (host.scrollWidth > width + 1)
      problems.push(`${tag}: the report scrolls sideways`);
    // The sheet that asks to seal: its buttons need no scrolling, under a clock.
    show(true);
    await sleep(100);
    const sheet = host.querySelectorAll('[role="dialog"] > button');
    if (sheet.length !== 2) problems.push(`${tag}: no seal sheet`);
    for (const button of sheet) {
      const box = button.getBoundingClientRect();
      if (box.top < 0 || box.bottom > window.innerHeight)
        problems.push(`${tag}: off screen in the sheet: ${button.textContent}`);
    }
    root.unmount();
    host.remove();
  }
  return [...new Set(problems)];
}

// A phone's conversation screen with long, invented words: a reply, a catch,
// a long question and a long finding to show, at one phone width.
const TALK_LONG =
  "The lighthouse keeper polished every one of the brass rails on Monday and then wrote a stern letter about the price of polish and the manners of the gulls";
async function runConversation(width: number) {
  const opener: FixtureItem = {
    opportunity_id: "opp-talk",
    subject_id: "person-1",
    subject_kind: "person",
    subject_label: "The harbourmaster with the very long title",
    subject_name: null,
    label: "Talk to the harbourmaster",
    cost: 1,
    taken: true,
    content: "Hello.",
    gives: [],
    talks: true,
    found: [],
  };
  const engine = fakeEngine({ budget: 3, items: [opener] });
  engine.conversations["person-1"] = {
    subject_id: "person-1",
    subject_label: opener.subject_label,
    opener_id: "opp-talk",
    greeting: TALK_LONG,
    questions: [
      { id: "q1", label: `Where were you? ${TALK_LONG}`, reply: TALK_LONG },
      { id: "q2", label: "Who saw you there at the time?", reply: TALK_LONG },
      { id: "q3", label: "What did you hear afterwards?", reply: TALK_LONG },
    ],
    options: [
      {
        concept_id: "c1",
        label: TALK_LONG,
        name: "A brass key",
        drawing: "key",
      },
      {
        concept_id: "c2",
        label: "A torn page",
        name: undefined,
        drawing: "ledger",
      },
    ],
    catch_concept: "c1",
    catch_line: TALK_LONG,
    shrug_line: "Hm.",
    asked: [],
    shown: null,
    unlocked_by_catch: [],
  };
  const problems: string[] = [];
  document.documentElement.setAttribute("data-reduce-motion", "always");
  await withFetch(engine, async () => {
    const host = document.createElement("div");
    host.className = "sh-phone";
    host.style.width = `${width}px`;
    host.style.boxSizing = "border-box";
    document.body.style.margin = "0";
    document.body.append(host);
    const root = createRoot(host);
    root.render(
      createElement(InvestigatePhone, {
        sessionId: "game-uuid-1111",
        lobby: lobby(),
        round: round({ phase: "choices" }),
        seat: { participantId: ME, displayName: "Jordan" },
        getToken: async () => "player-sign-in",
      }),
    );
    const click = async (find: () => Element | null | undefined) => {
      for (let i = 0; i < 50 && !find(); i += 1) await sleep(100);
      const button = find() as HTMLElement | null;
      button?.scrollIntoView({ block: "nearest" });
      button?.click();
      await sleep(400);
    };
    const buttonWith = (text: string) => () =>
      [...document.querySelectorAll("button")].find((b) =>
        (b.textContent ?? "").includes(text),
      );
    const check = (stage: string) => {
      const tag = `conversation ${width} ${stage}`;
      if (host.scrollWidth > width + 1) {
        problems.push(`${tag}: the page scrolls sideways`);
      }
      const hostBox = host.getBoundingClientRect();
      const boxes: Array<{ box: DOMRect; text: string }> = [];
      for (const el of host.querySelectorAll<HTMLElement>(
        ".rd-bubble, .rd-item, .sh-button, .rd-portrait, .rd-talk-name",
      )) {
        const box = el.getBoundingClientRect();
        if (box.width === 0) continue;
        const label = clip(el.textContent || el.className);
        const scrollBody = el.closest<HTMLElement>(".rd-body");
        const clipBox = scrollBody?.getBoundingClientRect();
        const top = Math.max(box.top, clipBox?.top ?? box.top);
        const bottom = Math.min(box.bottom, clipBox?.bottom ?? box.bottom);
        if (bottom > top) {
          boxes.push({
            box: new DOMRect(box.left, top, box.width, bottom - top),
            text: label,
          });
        }
        if (box.left < hostBox.left - 1 || box.right > hostBox.right + 1) {
          problems.push(`${tag}: "${label}" leaves the screen`);
        }
        if (
          el.scrollWidth > el.clientWidth + 1 &&
          el.matches(".rd-bubble, .rd-item, .sh-button")
        ) {
          problems.push(`${tag}: "${label}" is cut off`);
        }
      }
      for (const [i, a] of boxes.entries()) {
        for (const b of boxes.slice(i + 1)) {
          const w =
            Math.min(a.box.right, b.box.right) -
            Math.max(a.box.left, b.box.left);
          const h =
            Math.min(a.box.bottom, b.box.bottom) -
            Math.max(a.box.top, b.box.top);
          if (w > 4 && h > 4) {
            problems.push(`${tag}: "${a.text}" sits on "${b.text}"`);
          }
        }
      }
      if (!document.querySelector(".rd-portrait svg")) {
        problems.push(`${tag}: no portrait is drawn`);
      }
    };
    await click(buttonWith("Talk to the harbourmaster"));
    await sleep(400);
    await document.fonts.ready;
    if (!document.querySelector(".rd-chat")) {
      problems.push(`conversation ${width}: the conversation did not open`);
    }
    check("opened");
    await click(buttonWith("Where were you?"));
    if (document.querySelectorAll(".rd-bubble-them").length < 2) {
      problems.push(`conversation ${width}: the reply is not on screen`);
    }
    check("after a question");
    await click(buttonWith("Show a finding"));
    check("choosing a finding");
    await click(buttonWith("A brass key"));
    if (!document.querySelector(".rd-bubble-catch")) {
      problems.push(`conversation ${width}: the catch is not on screen`);
    }
    check("after a catch");
    root.unmount();
    host.remove();
  });
  return problems;
}

const sleep = (ms: number) => new Promise((done) => setTimeout(done, ms));

const outside = (r: DOMRect, b: DOMRect, x: number, y: number) =>
  r.left < b.left - x ||
  r.right > b.right + x ||
  r.top < b.top - y ||
  r.bottom > b.bottom + y;

const clip = (text: string) => text.trim().slice(0, 40);

function look(): { problems: string[]; whole: string[] } {
  const problems: string[] = [];
  if (document.querySelector(".rd-plan")) {
    problems.push(...planProblems("plan"));
  }
  // Each block of words, and whether every part of it is on screen whole.
  const blocks = new Map<Element, boolean>();
  for (const zone of document.querySelectorAll<HTMLElement>("[data-zone]")) {
    const name = zone.dataset.zone!;
    const zoneBox = zone.getBoundingClientRect();
    for (const box of zone.querySelectorAll(".tv-panel, button, [role=img]")) {
      // A hidden control takes no room, so there is nothing to spill.
      if (box.getClientRects().length === 0) continue;
      if (outside(box.getBoundingClientRect(), zoneBox, 2, 2)) {
        problems.push(`${name}: ${box.className} spills out of the zone`);
      }
    }
    // A picture or panel a game draws whole must sit whole inside its frame,
    // not run past the frame's edge where it is cropped.
    for (const part of zone.querySelectorAll(
      ".snf-board, .snf-list, .snf-stage",
    )) {
      const frame = part.closest(".tv-panel")?.getBoundingClientRect();
      if (!frame || part.getClientRects().length === 0) continue;
      if (outside(part.getBoundingClientRect(), frame, 2, 2)) {
        problems.push(`${name}: ${part.className} is cut off by its frame`);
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
  // Search and Find re-cuts the zones, so its stage reaches round the others.
  // What it draws must still keep clear of them.
  for (const part of document.querySelectorAll(
    ".tv-playing .snf-board, .tv-playing .snf-list, .tv-playing .snf-head",
  )) {
    const a = part.getBoundingClientRect();
    for (const zone of document.querySelectorAll<HTMLElement>(
      '[data-zone="title"], [data-zone="controls"], [data-zone="players"]',
    )) {
      const b = zone.getBoundingClientRect();
      if (
        Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 &&
        Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1
      )
        problems.push(`${part.className} runs into ${zone.dataset.zone}`);
    }
  }
  // The picture comes first: it keeps most of the largest 16 by 9 the TV holds.
  const picture = document.querySelector(".tv-playing .snf-board");
  if (picture) {
    const tv = picture.closest(".tv-root")!.getBoundingClientRect();
    const share =
      picture.getBoundingClientRect().width /
      Math.min(tv.width, (tv.height * 16) / 9);
    if (share < 0.7)
      problems.push(`the picture has only ${Math.round(share * 100)}%`);
  }
  // Each name on its list stays on its own row, on one line.
  for (const label of document.querySelectorAll(".snf-tv .snf-card-label")) {
    const row = label.closest(".snf-card")!.getBoundingClientRect();
    const words = document.createRange();
    words.selectNodeContents(label);
    if (
      words.getBoundingClientRect().right > row.right ||
      words.getClientRects().length > 1
    )
      problems.push(`"${label.textContent}" does not fit its row`);
  }
  const whole = [...blocks]
    .filter(([, ok]) => ok)
    .map(([block]) => block.textContent ?? "");
  return { problems, whole };
}

// Both Last Call confirmations after the engine refused the lock, at the usual
// and the largest text size. The report closes its sheet and says why beside
// its button, on screen without scrolling (AW-462). The older form keeps its
// sheet, so the page must scroll far enough to show the error above it (#677).
async function runSealFailure(width: number) {
  const problems: string[] = [];
  const options = SHOWN_LONG.map((words, j) => ({
    value: `pick${j}`,
    label: words,
    text: null,
  }));
  const slots = ["Suspect", "Motive", "Method", "Evidence"].map((label, i) => ({
    slot_id: `card${i}`,
    label,
    options,
  }));
  const realFetch = window.fetch;
  const style = document.createElement("style");
  // Headless Chrome will not open a window as narrow as a phone.
  style.textContent = `.sh-phone, [role="dialog"] { max-width: ${width}px !important; }
    [role="dialog"] { max-width: ${width - 16}px !important; }`;
  document.head.append(style);
  for (const size of ["normal", "xlarge"]) {
    for (const fourCards of [true, false]) {
      const tag = `${size}, ${fourCards ? "Seal report" : "Lock"}`;
      document.documentElement.setAttribute("data-text-size", size);
      const form: TheoryForm = {
        open: true,
        phase_entry: 7,
        four_card_report: fourCards,
        account: [],
        proof_options: options,
        theory: {
          state: "drafting",
          answers: Object.fromEntries(slots.map((s) => [s.slot_id, "pick0"])),
          proof: "pick0",
          revision: 1,
        },
        slots,
      };
      window.fetch = async (_url, init) =>
        init?.method === "POST"
          ? new Response("{}", { status: 500 })
          : new Response(JSON.stringify(form), { status: 200 });
      const host = document.createElement("div");
      host.className = "sh-phone";
      const bar = document.createElement("header");
      bar.className = "sh-phone-bar";
      const body = document.createElement("main");
      body.className = "sh-phone-body";
      host.append(bar, body);
      document.body.append(host);
      const root = createRoot(body);
      root.render(
        createElement(TheoryPhone, {
          sessionId: "game-uuid-1111",
          lobby: lobby(),
          round: round({ phase: "commit" }),
          seat: { participantId: ME, displayName: "Jordan" },
          getToken: async () => "player-sign-in",
        }),
      );
      const press = async (label: string) => {
        for (let i = 0; i < 50; i += 1) {
          const button = [...host.querySelectorAll("button")].find(
            (b) => b.textContent?.trim() === label && !b.disabled,
          );
          if (button) return button.click();
          await sleep(100);
        }
        problems.push(`${tag}: no "${label}" button`);
      };
      const words = copy.endgame;
      await press(fourCards ? words.fileReport : words.lock);
      await sleep(200);
      await press(fourCards ? words.sealReport : words.lock);
      for (let i = 0; i < 50 && !host.querySelector('[role="alert"]'); i += 1) {
        await sleep(100);
      }
      await document.fonts.ready;
      await sleep(300);
      window.scrollTo(0, fourCards ? 0 : document.documentElement.scrollHeight);
      await sleep(100);
      const sheet = host.querySelector('[role="dialog"]');
      const alert = host.querySelector('[role="alert"]');
      const retry = [...host.querySelectorAll("button")].find(
        (b) => b.textContent?.trim() === words.retry,
      );
      if (Boolean(sheet) === fourCards || !alert || !retry) {
        problems.push(`${tag}: wrong sheet, or the error or Retry is missing`);
      } else {
        const top = sheet?.getBoundingClientRect().top ?? window.innerHeight;
        for (const [what, node] of [
          ["the error", alert],
          ["Retry", retry],
        ] as const) {
          const box = node.getBoundingClientRect();
          if (box.top < 0 || box.bottom > top) {
            problems.push(
              `${tag}: ${what} is at ${Math.round(box.top)} to ${Math.round(box.bottom)}, the room ends at ${Math.round(top)}`,
            );
          }
        }
      }
      root.unmount();
      host.remove();
    }
  }
  window.fetch = realFetch;
  return problems;
}

// Search and Find on a phone, in a frame of the phone's own size: the page never
// scrolls, no name is cut short, and the picture keeps the most room. Drawn in
// the last seconds, when the head has the most to hold.
async function runSearchPhone(width: number, height: number, text = "") {
  // Sideways, or with the largest text on a small phone, the page may scroll.
  const scrolls = width > height || text !== "";
  const tag = `search phone ${width}x${height} ${text}`;
  const problems: string[] = [];
  const frame = document.createElement("iframe");
  frame.style.cssText = `width:${width}px;height:${height}px;border:0`;
  document.body.append(frame);
  const doc = frame.contentDocument!;
  if (text) doc.documentElement.dataset.textSize = text;
  for (const style of document.querySelectorAll("style, link[rel=stylesheet]"))
    doc.head.append(doc.importNode(style, true));
  const host = doc.createElement("div");
  doc.body.append(host);
  const root = createRoot(host);
  // The game's own phone screen, inside the two layers WaitingScreen adds, so
  // every layer between the page and the picture is a real one.
  const registry = new RendererRegistry();
  registry.register(search);
  const active = {
    run_id: "run",
    game_id: "search-and-find",
    definition_version: "0.2.0",
    status: "active",
    deadline_at: new Date(Date.now() + 12_000).toISOString(),
    runtime_state: {
      ...FLOOR,
      wanted: ["sunscreen", "pocketwatch", "heel"],
      double_at: new Date(Date.now() - 1_000).toISOString(),
    },
    my_submissions: [],
  };
  const fetcher = (async (input: RequestInfo | URL) =>
    String(input).includes("/events?since=")
      ? new Response(new ReadableStream({ start() {} }))
      : Response.json(
          String(input).includes("/mini-games/active")
            ? active
            : { players: [] },
        )) as typeof fetch;
  root.render(
    <PhoneFrame
      menu={{ sessionStatus: "active" } as never}
      settings={{} as never}
      onSettingsChange={() => undefined}
      roomCode={null}
      joinUrl={null}
    >
      <div className="rd-phone-layout">
        <div className="rd-phone-active">
          <MiniGamePhone
            sessionId="fit"
            lobby={{ status: "running", players: [] } as unknown as LobbyState}
            getToken={async () => "token"}
            seat={{
              participantId: "p1",
              characterId: "p1",
              displayName: PLAYERS[1].name,
            }}
            round={round({ phase: "mini_game", beatName: "Round 2" })}
            stageServices={{
              registry,
              loadDefinition: async () => searchDefinition as never,
              fetcher,
            }}
          />
        </div>
      </div>
    </PhoneFrame>,
  );
  for (let i = 0; i < 40 && !doc.querySelector(".snf-board"); i++)
    await sleep(50);
  await doc.fonts.ready;
  await sleep(400);
  const page = doc.documentElement;
  if (page.scrollWidth > width) problems.push(`${tag}: scrolls sideways`);
  if (!scrolls && page.scrollHeight > height + 1)
    problems.push(`${tag}: scrolls down`);
  const labels = [...doc.querySelectorAll<HTMLElement>(".snf-card-label")];
  if (labels.length !== 3) problems.push(`${tag}: ${labels.length} things`);
  for (const label of [
    ...labels,
    ...doc.querySelectorAll<HTMLElement>(".snf-feedback"),
  ]) {
    if (
      label.scrollWidth > label.clientWidth + 1 ||
      label.scrollHeight > label.clientHeight + 3
    )
      problems.push(`${tag}: "${label.textContent}" is cut off`);
  }
  const picture = doc.querySelector(".snf-viewport")!.getBoundingClientRect();
  if (picture.height < (scrolls ? 200 : height * 0.42))
    problems.push(`${tag}: the picture is only ${picture.height}px tall`);
  // The clock, the sound, pause and the menu share one row, each a thumb wide.
  const row = [
    ".snf-timer",
    ".mgk-mute",
    '[aria-label="Pause"]',
    '[aria-label="Menu"]',
  ].map((name) => doc.querySelector(name)!.getBoundingClientRect());
  for (const box of row.slice(1))
    if (box.width < 44 || box.height < 44)
      problems.push(`${tag}: an icon is ${box.width}x${box.height}px`);
  if (row.slice(1).some((box, i) => box.left < row[i].right))
    problems.push(`${tag}: the top row overlaps`);
  if (row[2].top >= row[0].bottom)
    problems.push(`${tag}: the menu is not on the clock's row`);
  // A clue card still open above the race keeps the ordinary header.
  const card = doc.createElement("p");
  card.textContent = "A clue";
  doc.querySelector(".rd-mini-game")!.before(card);
  const bar = doc.querySelector(".sh-phone-bar")!.getBoundingClientRect();
  if (card.getBoundingClientRect().top < bar.bottom)
    problems.push(`${tag}: the menu covers a card above the race`);
  card.remove();
  const tabs = () => doc.querySelector(".rd-tabs")!.getClientRects().length;
  if (tabs() !== 0) problems.push(`${tag}: the tabs take the picture's room`);
  doc.querySelector(".snf-board")!.remove();
  if (tabs() === 0) problems.push(`${tag}: the tabs do not come back`);
  root.unmount();
  frame.remove();
  return problems;
}

async function run() {
  const mode = window.location.hash.slice(1);
  if (mode === "g") {
    const problems: string[] = [];
    for (const [width, height] of [
      [320, 568],
      [375, 553],
      [390, 664],
      [412, 870],
      [844, 390],
    ])
      problems.push(...(await runSearchPhone(width, height)));
    problems.push(...(await runSearchPhone(360, 640, "xlarge")));
    const out = document.createElement("pre");
    out.id = "fit-report";
    out.textContent = encodeURIComponent(
      JSON.stringify([{ screen: "search phones", problems, pages: "" }]),
    );
    document.body.replaceChildren(out);
    return;
  }
  if (mode.startsWith("s")) {
    const width = Number(mode.slice(1));
    const problems = await runSealFailure(width);
    const out = document.createElement("pre");
    out.id = "fit-report";
    out.textContent = encodeURIComponent(
      JSON.stringify([
        { screen: `seal failure ${width}`, problems, pages: "" },
      ]),
    );
    document.body.replaceChildren(out);
    return;
  }
  if (mode === "expanded" || mode === "focused") {
    await runReport(360, mode);
    return;
  }
  if (mode.startsWith("e")) {
    const width = Number(mode.slice(1));
    const problems = await runEvidence(width);
    const out = document.createElement("pre");
    out.id = "fit-report";
    out.textContent = encodeURIComponent(
      JSON.stringify([{ screen: `evidence ${width}`, problems, pages: "" }]),
    );
    document.body.replaceChildren(out);
    return;
  }
  if (mode.startsWith("r")) {
    const width = Number(mode.slice(1));
    const problems = await runReport(width);
    const out = document.createElement("pre");
    out.id = "fit-report";
    out.textContent = encodeURIComponent(
      JSON.stringify([{ screen: `report ${width}`, problems, pages: "" }]),
    );
    document.body.replaceChildren(out);
    return;
  }
  if (mode.startsWith("c")) {
    await document.fonts.ready;
    const width = Number(mode.slice(1));
    const problems = await runConversation(width);
    const out = document.createElement("pre");
    out.id = "fit-report";
    out.textContent = encodeURIComponent(
      JSON.stringify([
        { screen: `conversation ${width}`, problems, pages: "" },
      ]),
    );
    document.body.replaceChildren(out);
    return;
  }
  if (mode.startsWith("p")) {
    await document.fonts.ready;
    const width = Number(mode.slice(1));
    const problems = await runPhone(width);
    for (let n = 1; n <= 4; n++)
      problems.push(...(await runDensePhone(width, n)));
    const out = document.createElement("pre");
    out.id = "fit-report";
    out.textContent = encodeURIComponent(
      JSON.stringify([{ screen: `phone ${width}`, problems, pages: "" }]),
    );
    document.body.replaceChildren(out);
    return;
  }
  // "1920x1080" checks every screen; "1920x1080@name" draws one and leaves it
  // up, for a picture.
  const [size, only] = decodeURIComponent(mode).split("@");
  const [width, height] = size.split("x").map(Number);
  const sized = document.createElement("style");
  sized.textContent =
    `html:has(.tv-root){font-size:${FIT_FONT.replace(/100vh/g, `${height}px`).replace(/100vw/g, `${width}px`)}!important}` +
    `.tv-root{width:${width}px!important;height:${height}px!important}`;
  document.head.append(sized);
  await document.fonts.ready;

  const report: Array<{ screen: string; problems: string[]; pages: string }> =
    [];
  for (const screen of SCREENS) {
    if (only && screen.name !== only) continue;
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
    if (only) return;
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
      if (height === 1080 && screen.name !== "accused") {
        for (const node of document.querySelectorAll(
          ".tv-report-counts li, .tv-m4-status, .tv-m4-winner-name",
        )) {
          if (Number.parseFloat(getComputedStyle(node).fontSize) < 28)
            problems.add("report text below 28px");
        }
      }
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
