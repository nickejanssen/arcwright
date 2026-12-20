// AW-399: the game waits for players. The screens say who is awaited, give the
// host Next on a paced step and Start now while the rules are up, teach a timed
// step before its timer, explain a refused name, and draw the join code here.

import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";

import { act, createElement, useState } from "react";
import { createControls } from "../src/api/controls.js";
import type { Controls } from "../src/api/controls.js";
import { JoinError, joinLobby } from "../src/api/lobby.js";
import { fetchRound } from "../src/api/round.js";
import type { RoundState } from "../src/api/round.js";
import { TvView } from "../src/screens/DisplayScreen.js";
import { PhoneView } from "../src/screens/WaitingScreen.js";
import PostmortemTv from "../src/screens/endgame/PostmortemTv.js";
import BriefingPhone from "../src/screens/briefing/BriefingPhone.js";
import { readCard } from "../src/screens/briefing/cards.js";
import InvestigatePhone from "../src/screens/round/InvestigatePhone.js";
import { hostPages } from "../src/screens/round/pageSplit.js";
import StoryTv from "../src/screens/round/StoryTv.js";
import { HostAction, WaitingLine } from "../src/shell/PhoneWaiting.js";
import { qrPath } from "../src/shell/QrCode.js";
import { DEFAULT_SETTINGS } from "../src/shell/settings.js";
import { shortNameList } from "../src/shell/waiting.js";
import { mount, settle } from "./helpers/dom.js";
import {
  ME,
  fakeEngine,
  lobby,
  round,
  withFetch,
} from "./helpers/round-fixtures.js";

const dashboard = process.env.DASHBOARD_DIR ?? process.cwd();
const HOST = "participant-uuid-3333";

const players = [
  { participantId: ME, name: "Jordan", ready: false },
  { participantId: HOST, name: "Avery", ready: true, isHost: true },
];

function recorded() {
  const moves: Array<number | undefined> = [];
  const noop = async () => undefined;
  const controls: Controls = {
    start: noop,
    pause: noop,
    resume: noop,
    moveOn: async (entry) => void moves.push(entry),
    nextPage: noop,
    end: noop,
    resolveMiniGame: noop,
    cancelMiniGame: noop,
  };
  return { moves, controls };
}

const paced = (over: Partial<RoundState> = {}) =>
  round({
    phase: "reveal",
    players,
    hostPaced: true,
    waitingFor: [HOST],
    ...over,
  });

test("the room read says who is awaited, who hosts, and what is being taught", async () => {
  const state = await fetchRound(
    "game",
    async () =>
      new Response(
        JSON.stringify({
          session_status: "active",
          phase: "mini_game",
          phase_entry: 4,
          host_paced: false,
          briefing: { game_id: "battle-of-wits", definition_version: "0.1.0" },
          waiting_for: [ME],
          players: [
            { participant_id: ME, display_name: "Jordan", is_host: true },
          ],
        }),
      ),
  );
  assert.deepEqual(state?.briefing, {
    gameId: "battle-of-wits",
    definitionVersion: "0.1.0",
  });
  assert.deepEqual(state?.waitingFor, [ME]);
  assert.equal(state?.players[0].isHost, true);
});

test("move on names the step the host saw, so a late tap does nothing", async () => {
  const sent: Array<{ url: string; body: unknown }> = [];
  const controls = createControls("game", async () => "token", (async (
    url: RequestInfo | URL,
    init?: RequestInit,
  ) => {
    sent.push({ url: String(url), body: init?.body ?? null });
    return new Response("{}");
  }) as typeof fetch);
  await controls.moveOn(9);
  assert.deepEqual(sent, [
    { url: "/v1/sessions/game/round/move-on", body: '{"phase_entry":9}' },
  ]);
});

// Six invented lines, long enough that no two of them share a page with a third.
const STORY = ["One", "Two", "Three", "Four", "Five", "Six"].map((n) => ({
  text: `${n}. ${"The gulls held their meeting on the jetty. ".repeat(5)}`,
  speaker: null,
  hints: {},
}));
const telling = (over: Partial<RoundState> = {}) =>
  paced({ phase: "bridge", lines: STORY, ...over });
const recapped = (over: Partial<RoundState> = {}) =>
  paced({
    phase: "recap",
    closing: {
      recap: {
        lines: STORY.map((line) => ({ participant_id: ME, text: line.text })),
      },
    },
    ...over,
  });
const starts = (r: RoundState) =>
  hostPages(r).map((page) => page[0].text.split(".")[0]);

for (const phase of ["scene", "bridge", "recap"] as const) {
  test(`timed ${phase} plays on the TV without asking the phone for Ready`, async () => {
    const text = "The gulls held their meeting on the jetty.";
    const watching = {
      hostPaced: false,
      waitingFor: [],
      players: players.map((player) => ({ ...player, ready: false })),
    };
    const r = round({
      ...watching,
      phase,
      lines: [{ text }],
      ...(phase === "recap" && {
        closing: { recap: { lines: [{ participant_id: ME, text }] } },
      }),
    });
    const feed = { lobby: lobby(), round: r, unreachable: false, gone: false };
    await withFetch(fakeEngine(), async () => {
      const tv = await mount(
        createElement(TvView, {
          sessionId: "game-uuid-1111",
          feed,
          joinBaseUrl: "https://app.test",
        }),
      );
      const phone = await mount(
        createElement(PhoneView, {
          sessionId: "game-uuid-1111",
          displayName: "Jordan",
          joinCode: "K7QP",
          joinUrl: "https://app.test/join?code=K7QP",
          feed,
          role: "player",
          participantId: ME,
          getToken: async () => "player-sign-in",
          controls: recorded().controls,
          settings: DEFAULT_SETTINGS,
          onSettingsChange: () => undefined,
        }),
      );
      try {
        assert.ok(tv.text().includes(text));
        if (phase === "recap") {
          assert.ok(!tv.container.querySelector(".tv-host .cf-vesper-line"));
        }
        assert.deepEqual(
          {
            readyList: Boolean(tv.container.querySelector(".tv-ready")),
            readyButton: phone
              .buttons()
              .some((b) => b.textContent === "I'm ready"),
          },
          { readyList: false, readyButton: false },
        );
        assert.doesNotMatch(tv.text(), /Waiting for/);
        assert.doesNotMatch(phone.text(), /Waiting for/);
      } finally {
        await phone.unmount();
        await tv.unmount();
      }
    });
  });
}

for (const [name, Screen, step] of [
  ["the ending story", StoryTv, telling],
  ["the recap", PostmortemTv, recapped],
] as const) {
  test(`on ${name} the TV shows the host's page and never turns it itself`, async () => {
    document.documentElement.setAttribute("data-reduce-motion", "always");
    const real = globalThis.setTimeout;
    const waits: number[] = [];
    globalThis.setTimeout = ((run: () => void, ms?: number) => {
      waits.push(ms ?? 0);
      return real(run, ms);
    }) as typeof setTimeout;
    try {
      const firsts = starts(step());
      assert.ok(firsts.length > 1, "this much writing needs pages");
      const tv = (hostPage: number) =>
        createElement(Screen, {
          sessionId: "g",
          lobby: lobby(),
          round: step({ hostPage }),
        });
      const page = await mount(tv(0));
      assert.ok(page.text().includes(`${firsts[0]}. The gulls`));
      assert.ok(page.text().includes(`Page 1 of ${firsts.length}`));
      assert.ok(!page.text().includes(`${firsts[1]}. The gulls`));
      assert.deepEqual(
        waits.filter((ms) => ms >= 8000),
        [],
        "no page is waiting on a clock",
      );
      await page.rerender(tv(1));
      assert.ok(page.text().includes(`${firsts[1]}. The gulls`));
      assert.ok(page.text().includes(`Page 2 of ${firsts.length}`));
      assert.ok(!page.text().includes(`${firsts[0]}. The gulls`));
      await page.unmount();

      // A TV that reloads reads the page from the room view.
      const reloaded = await mount(tv(1));
      assert.ok(reloaded.text().includes(`Page 2 of ${firsts.length}`));
      assert.ok(reloaded.text().includes(`${firsts[1]}. The gulls`));
      await reloaded.unmount();

      // Every written line is on exactly one page.
      assert.equal(
        hostPages(step())
          .flat()
          .map((block) => block.text).length,
        STORY.length,
      );
    } finally {
      globalThis.setTimeout = real;
      document.documentElement.removeAttribute("data-reduce-motion");
    }
  });
}

test("the timed Truth is narrated once and does not ask the host to tap Next", async () => {
  const page = await mount(
    createElement(StoryTv, {
      sessionId: "game-uuid-1111",
      lobby: lobby(),
      round: round({
        phase: "scene",
        hostPaced: false,
        waitingFor: [],
        lines: [{ text: "The gulls held their meeting on the jetty." }],
        closing: { reveal: { players: [] } },
      }),
    }),
  );
  try {
    assert.ok(!page.container.querySelector(".tv-host .cf-vesper-line"));
    assert.doesNotMatch(page.text(), /tap Next/);
    assert.match(page.text(), /The gulls held their meeting/);
  } finally {
    await page.unmount();
  }
});

test("the host's Next turns each page and then moves the step on", async () => {
  const sent: string[] = [];
  const total = hostPages(telling()).length;
  let turn: (page: number) => void = () => undefined;
  function Room({ from }: { from: number }) {
    const [hostPage, setPage] = useState(from);
    turn = setPage;
    const { controls } = recorded();
    return createElement(HostAction, {
      round: telling({ hostPage }),
      participantId: HOST,
      isHost: true,
      controls: {
        ...controls,
        nextPage: async (entry, page) =>
          void sent.push(`page ${entry}:${page}`),
        moveOn: async (entry) => void sent.push(`move ${entry}`),
      },
    });
  }
  // The phone joins (or reloads) on whatever page the room is on.
  const page = await mount(createElement(Room, { from: 1 }));
  assert.ok(page.text().includes(`Page 2 of ${total}`));
  assert.ok(page.text().includes("Tap Next for the next page on the TV."));
  for (let at = 1; at < total - 1; at += 1) {
    await page.click("Next");
    assert.equal(page.button("Next").disabled, true, "one tap, one page");
    await act(async () => turn(at + 1));
    assert.equal(page.button("Next").disabled, false);
  }
  assert.equal(sent[0], "page 7:1");
  assert.ok(!sent.includes(`move 7`), "not before the last page is up");
  await page.unmount();

  const last = await mount(createElement(Room, { from: total - 1 }));
  assert.ok(last.text().includes(`Page ${total} of ${total}`));
  await last.click("Next");
  assert.equal(sent.at(-1), "move 7");
  await last.unmount();
});

test("the page number comes from the room read, and a turn names what was seen", async () => {
  const state = await fetchRound(
    "game",
    async () =>
      new Response(
        JSON.stringify({
          session_status: "active",
          phase: "recap",
          phase_entry: 9,
          host_paced: true,
          host_page: 2,
          players: [],
        }),
      ),
  );
  assert.equal(state?.hostPage, 2);
  const sent: Array<{ url: string; body: unknown }> = [];
  const controls = createControls("game", async () => "token", (async (
    url: RequestInfo | URL,
    init?: RequestInit,
  ) => {
    sent.push({ url: String(url), body: init?.body ?? null });
    return new Response("{}");
  }) as typeof fetch);
  await controls.nextPage(9, 2);
  assert.deepEqual(sent, [
    {
      url: "/v1/sessions/game/round/next-page",
      body: '{"phase_entry":9,"from_page":2}',
    },
  ]);
});

test("the host gets Next on a paced step, once per step", async () => {
  const { moves, controls } = recorded();
  const element = (r: RoundState) =>
    createElement(HostAction, {
      round: r,
      participantId: HOST,
      isHost: true,
      controls,
    });
  const page = await mount(element(paced()));
  assert.ok(page.button("Next").className.includes("sh-button-big"));
  await page.click("Next");
  assert.deepEqual(moves, [7]);
  assert.equal(page.button("Next").disabled, true, "not twice on one step");
  await page.rerender(element(paced({ phaseEntry: 8 })));
  assert.equal(page.button("Next").disabled, false);
  await page.click("Next");
  assert.deepEqual(moves, [7, 8]);
  await page.unmount();
});

test("only the host can move on, and only where the engine allows it", async () => {
  const { controls } = recorded();
  for (const [isHost, r, buttons] of [
    [false, paced(), 0],
    [true, round({ phase: "choices", players }), 0],
    [true, paced({ status: "paused" }), 0],
    [
      true,
      round({
        phase: "mini_game",
        players,
        briefing: { gameId: "battle-of-wits", definitionVersion: "0.1.0" },
      }),
      1,
    ],
  ] as const) {
    const page = await mount(
      createElement(HostAction, {
        round: r,
        participantId: ME,
        isHost,
        controls,
      }),
    );
    assert.equal(page.buttons().length, buttons);
    if (buttons) assert.ok(page.button("Start now"));
    await page.unmount();
  }
});

test("a phone is told who is awaited, and a paced ending is never a dead end", async () => {
  const line = async (r: RoundState, participantId: string, isHost = false) => {
    const page = await mount(
      createElement(WaitingLine, {
        round: r,
        participantId,
        isHost,
        controls: recorded().controls,
      }),
    );
    const text = page.text();
    await page.unmount();
    return text;
  };
  const choosing = round({ phase: "choices", players, waitingFor: [ME] });
  assert.equal(await line(choosing, HOST, true), "Waiting for Jordan");
  // The player the game is waiting for is not told to wait.
  assert.equal(await line(choosing, ME), "");
  assert.equal(await line(paced(), ME), "Waiting for Avery to tap Next.");

  // The whole phone screen of each paced ending step, for guest and host.
  const real = globalThis.fetch;
  globalThis.fetch = fakeEngine().fetch;
  for (const phase of ["scene", "reveal", "result", "recap"]) {
    for (const [participantId, role] of [
      [ME, "player"],
      [HOST, "host"],
    ] as const) {
      const page = await mount(
        createElement(PhoneView, {
          sessionId: "game-uuid-1111",
          displayName: "Jordan",
          joinCode: "K7QP",
          joinUrl: "https://app.test/join?code=K7QP",
          feed: {
            lobby: lobby(),
            round: paced({ phase }),
            unreachable: false,
            gone: false,
          },
          role,
          seat: { participantId, displayName: "x" },
          getToken: async () => "player-sign-in",
          controls: recorded().controls,
          settings: DEFAULT_SETTINGS,
          onSettingsChange: () => undefined,
        }),
      );
      if (role === "host") assert.ok(page.button("Next"), phase);
      else assert.match(page.text(), /Waiting for Avery to tap Next\./, phase);
      assert.ok(
        !page.buttons().some((b) => b.textContent === "I'm ready"),
        `${phase}: no button that does nothing`,
      );
      assert.equal(page.container.querySelector(".rd-clock"), null, phase);
      await page.unmount();
    }
  }
  globalThis.fetch = real;
});

test("the TV names who is awaited, shortened when many", async () => {
  assert.deepEqual(shortNameList(["A", "B"]), ["A", "B"]);
  assert.deepEqual(shortNameList(["A", "B", "C", "D"]), ["A", "3 more"]);
  for (const [r, expected] of [
    [
      round({ phase: "choices", players, waitingFor: [ME] }),
      "Waiting for Jordan",
    ],
    [paced(), "Waiting for Avery to tap Next."],
  ] as const) {
    const page = await mount(
      createElement(TvView, {
        sessionId: "game-uuid-1111",
        feed: { lobby: lobby(), round: r, unreachable: false, gone: false },
        joinBaseUrl: "https://app.test",
      }),
    );
    assert.equal(
      page.container.querySelector('[data-zone="controls"] .tv-waiting')
        ?.textContent,
      expected,
    );
    await page.unmount();
  }
});

const cardFile = () =>
  JSON.parse(
    readFileSync(
      join(
        dashboard,
        "..",
        "nightcap",
        "mini_games",
        "battle-of-wits",
        "client",
        "briefing.json",
      ),
      "utf8",
    ),
  );

test("a player can still mark Ready during choices", async () => {
  const engine = fakeEngine();
  await withFetch(engine, async () => {
    const page = await mount(
      createElement(InvestigatePhone, {
        sessionId: "game-uuid-1111",
        lobby: lobby(),
        round: round({ phase: "choices", players, waitingFor: [ME] }),
        seat: { participantId: ME, displayName: "Jordan" },
        getToken: async () => "player-sign-in",
      }),
    );
    try {
      await page.click("I'm ready");
      assert.deepEqual(engine.readyEntries, [7]);
      assert.ok(page.text().includes("You're ready."));
    } finally {
      await page.unmount();
    }
  });
});

test("the quiz's rules card is whole and quotes the game's own numbers", () => {
  const card = readCard(cardFile());
  assert.ok(card);
  const { rules } = JSON.parse(
    readFileSync(
      join(
        dashboard,
        "..",
        "nightcap",
        "mini_games",
        "battle-of-wits",
        "definitions",
        "0.1.0.json",
      ),
      "utf8",
    ),
  );
  const text = card.rules.join(" ");
  assert.ok(text.includes(`${rules.choice_seconds} seconds`));
  assert.ok(text.includes(`${rules.sort_seconds} seconds`));
  assert.ok(text.includes(`${rules.lives} hearts`));
  assert.equal(readCard({ ...cardFile(), rules: [] }), null);
});

test("Got it sends ready for the step the player is reading", async () => {
  const engine = fakeEngine();
  await withFetch(engine, async () => {
    const page = await mount(
      createElement(BriefingPhone, {
        sessionId: "game-uuid-1111",
        lobby: lobby(),
        round: round({
          phase: "mini_game",
          briefing: { gameId: "battle-of-wits", definitionVersion: "0.1.0" },
        }),
        seat: { participantId: ME, displayName: "Jordan" },
        getToken: async () => "player-sign-in",
        load: async () => cardFile(),
      }),
    );
    assert.ok(page.text().includes(cardFile().rules[0]), "the rules are read");
    assert.doesNotMatch(page.text(), /\d:\d\d/, "no clock yet");
    assert.equal(engine.readyEntries.length, 0);
    assert.ok(!page.text().includes("Got it"));
    for (const rule of cardFile().rules.slice(1)) {
      await page.click("Next");
      assert.ok(page.text().includes(rule));
      assert.ok(rule.split(/\s+/).length <= 8);
    }
    await page.click("Got it");
    assert.deepEqual(engine.readyEntries, [7]);
    assert.ok(page.container.querySelector(".locked-in"));
    await page.unmount();
  });
});

test("Last Call is taught before its clock", async () => {
  await withFetch(fakeEngine(), async () => {
    const page = await mount(
      createElement(TvView, {
        sessionId: "game-uuid-1111",
        feed: {
          lobby: lobby(),
          round: round({
            phase: "commit",
            players,
            briefing: { gameId: null, definitionVersion: null },
          }),
          unreachable: false,
          gone: false,
        },
        joinBaseUrl: "https://app.test",
      }),
    );
    assert.ok(page.container.querySelector(".tv-rule-list"));
    assert.equal(page.container.querySelector(".tv-clock"), null);
    await settle();
    await page.unmount();
  });
});

test("a refused name is explained, so the player can try another", async () => {
  for (const [code, failure] of [
    ["name_blocked", "name_refused"],
    ["name_link", "name_refused"],
    ["name_too_long", "name_too_long"],
  ]) {
    await assert.rejects(
      joinLobby(
        "x",
        "K7QP",
        (async () =>
          new Response(JSON.stringify({ detail: { code } }), {
            status: 422,
          })) as typeof fetch,
      ),
      (error) => error instanceof JoinError && error.failure === failure,
    );
  }
});

test("the join code is drawn in the page, with no outside service", async () => {
  const url = "https://app.test/join?code=K7QP";
  const { size, path } = qrPath(url);
  assert.ok(size >= 29, "a version 1 code or larger, with its margin");
  // The three finder squares start at the margin in three corners.
  for (const corner of ["M4 4h", `M${size - 5} 4h`, `M4 ${size - 5}h`]) {
    assert.ok(path.includes(corner), corner);
  }
  const page = await mount(
    createElement(TvView, {
      sessionId: "game-uuid-1111",
      feed: {
        lobby: lobby({ status: "created" }),
        round: null,
        unreachable: false,
        gone: false,
      },
      joinBaseUrl: "https://app.test",
    }),
  );
  const code = page.container.querySelector("svg.tv-qr");
  assert.equal(code?.getAttribute("data-qr-text"), url);
  // The only picture file is the host's own face, served by the app.
  assert.deepEqual(
    [...page.container.querySelectorAll("img")].map((i) =>
      i.getAttribute("src"),
    ),
    ["/assets/images/vesper-head.jpg"],
  );
  await act(async () => undefined);
  await page.unmount();

  const sources = readdirSync(join(dashboard, "src"), { recursive: true })
    .map(String)
    .filter((name) => /\.(tsx?|css)$/.test(name));
  for (const name of sources) {
    const source = readFileSync(join(dashboard, "src", name), "utf8");
    assert.doesNotMatch(source, /qrserver|fonts\.googleapis|fonts\.gstatic/);
  }
});

// Invented shots standing in for a staged story.
const SHOTS = [
  {
    text: "The pier is closed.",
    speaker: "Guide",
    hints: {
      scene_id: "card",
      scene_data: { label: "Pier", body: "Closed for gulls" },
      duration_ms: 4000,
    },
  },
  {
    text: "Looking costs one sleuth.",
    speaker: "Guide",
    hints: {
      scene_id: "map",
      scene_data: {
        rooms: [{ floor: "Shore", name: "Jetty", active: true }],
        sleuths: 5,
        phone: { title: "Gull report", action: "Show everyone" },
      },
      duration_ms: 4000,
    },
  },
];

for (const [when, secondsLeft, here, gone] of [
  ["at the start", 8, "The pier is closed.", "Looking costs one sleuth."],
  ["mid story", 3, "Looking costs one sleuth.", "The pier is closed."],
] as const) {
  test(`a staged story ${when} shows its shot on TV and phone, with no Ready`, async () => {
    const r = round({
      phase: "scene",
      lines: SHOTS,
      secondsLeft,
      // Even an unknown waiting list must not bring a Ready control back.
      waitingFor: undefined,
      players,
    });
    const feed = { lobby: lobby(), round: r, unreachable: false, gone: false };
    await withFetch(fakeEngine(), async () => {
      const tv = await mount(
        createElement(StoryTv, { sessionId: "g", lobby: lobby(), round: r }),
      );
      const phone = await mount(
        createElement(PhoneView, {
          sessionId: "game-uuid-1111",
          displayName: "Jordan",
          joinCode: "K7QP",
          joinUrl: "https://app.test/join?code=K7QP",
          feed,
          role: "player",
          participantId: ME,
          getToken: async () => "player-sign-in",
          controls: recorded().controls,
          settings: DEFAULT_SETTINGS,
          onSettingsChange: () => undefined,
        }),
      );
      try {
        assert.ok(tv.text().includes(here));
        assert.ok(!tv.text().includes(gone));
        assert.equal(tv.container.querySelector(".tv-ready"), null);
        assert.equal(
          phone.buttons().some((b) => b.textContent === "I'm ready"),
          false,
        );
        const panel = secondsLeft === 3 ? "5 sleuths" : "Eyes on the TV.";
        assert.ok(phone.text().includes(panel), "the phone follows the TV");
      } finally {
        await phone.unmount();
        await tv.unmount();
      }
    });
  });
}
