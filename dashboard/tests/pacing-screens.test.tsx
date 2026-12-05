// AW-399: the game waits for players. The screens say who is awaited, give the
// host Next on a paced step and Start now while the rules are up, teach a timed
// step before its timer, explain a refused name, and draw the join code here.

import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";

import { act, createElement } from "react";
import { createControls } from "../src/api/controls.js";
import type { Controls } from "../src/api/controls.js";
import { JoinError, joinLobby } from "../src/api/lobby.js";
import { fetchRound } from "../src/api/round.js";
import type { RoundState } from "../src/api/round.js";
import { TvView } from "../src/screens/DisplayScreen.js";
import { PhoneView } from "../src/screens/WaitingScreen.js";
import BriefingPhone from "../src/screens/briefing/BriefingPhone.js";
import { readCard } from "../src/screens/briefing/cards.js";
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
  assert.equal(page.container.querySelector("img"), null);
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
