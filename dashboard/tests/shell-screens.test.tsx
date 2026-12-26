// Screens 1, 2, 3 and 23 from fixture data: the key words show, no internal ID
// appears anywhere, and the TV shows nothing private.

import assert from "node:assert/strict";
import test, { mock } from "node:test";

import { act, createElement } from "react";
import type { Controls } from "../src/api/controls";
import type { LobbyState } from "../src/api/lobby.js";
import type { RoundState } from "../src/api/round.js";
import { PhoneView } from "../src/screens/WaitingScreen.js";
import { TvView, formatClock } from "../src/screens/DisplayScreen.js";
import { DEFAULT_SETTINGS } from "../src/shell/settings.js";
import SettingsPanel from "../src/shell/SettingsPanel.js";
import { gameButtons, memoryStorage, mount, typeInto } from "./helpers/dom.js";
import { joinLobby } from "../src/api/lobby.js";
import { createSeatStore } from "../src/api/seatStore.js";
import JoinScreen from "../src/screens/JoinScreen.js";

// Values that must never be drawn: internal IDs and tokens.
const SECRETS = [
  "beat_internal_1",
  "concept_internal_9",
  "game-uuid-1111",
  "participant-uuid-2222",
  "participant-uuid-3333",
  "character-uuid-4444",
  "custom-token-5555",
];

function lobby(over: Partial<LobbyState> = {}): LobbyState {
  return {
    session_id: "game-uuid-1111",
    join_code: "K7QP",
    status: "created",
    current_beat_id: "beat_internal_1",
    is_terminal: false,
    min_players: 2,
    player_count: 1,
    players: [
      { participant_id: "participant-uuid-2222", display_name: "Jordan" },
    ],
    ...over,
  };
}

function round(over: Partial<RoundState> = {}): RoundState {
  return {
    sessionStatus: "active",
    beatName: "The Study",
    phase: "scene",
    status: "running",
    secondsLeft: 102,
    phaseEntry: 3,
    readyCount: 1,
    playerCount: 3,
    players: [],
    lines: [{ concept_id: "concept_internal_9", text: "A line" }],
    ...over,
  };
}

const noop = async () => undefined;
const controls = {
  start: noop,
  pause: noop,
  resume: noop,
  moveOn: noop,
  nextPage: noop,
  end: noop,
  resolveMiniGame: noop,
  cancelMiniGame: noop,
};

function tv(l: LobbyState | null, r: RoundState | null, extra = {}) {
  return createElement(TvView, {
    sessionId: "game-uuid-1111",
    feed: { lobby: l, round: r, unreachable: false, gone: false, ...extra },
    joinBaseUrl: "https://app.test",
    // These tests are about the shell's own screens, so no phase has a round
    // screen of its own here (those are tested in round-screens.test.tsx).
    slots: {},
  });
}

function phone(
  l: LobbyState | null,
  r: RoundState | null,
  {
    controls: used = controls,
    ...feed
  }: { controls?: Controls; gone?: true } = {},
) {
  return createElement(PhoneView, {
    sessionId: "game-uuid-1111",
    displayName: "Jordan",
    joinCode: "K7QP",
    joinUrl: "https://app.test/join?code=K7QP",
    feed: { lobby: l, round: r, unreachable: false, gone: false, ...feed },
    role: "player",
    controls: used,
    settings: DEFAULT_SETTINGS,
    onSettingsChange: () => undefined,
    slots: {},
  });
}

function assertNoSecrets(text: string, html: string) {
  for (const secret of SECRETS) {
    assert.ok(!text.includes(secret), `text leaks ${secret}`);
    assert.ok(!html.includes(secret), `markup leaks ${secret}`);
  }
}

test("screen 1, the TV room: code, count, names, and no maximum player count", async () => {
  const few = await mount(tv(lobby(), null));
  assert.ok(few.text().includes("Join on your phone"));
  assert.ok(few.text().includes("K7QP"));
  assert.ok(few.text().includes("Needs 2 or more players to start."));
  assert.ok(few.text().includes("Jordan"));
  assert.ok(
    !/\b(2 to 4|4 players|up to)\b/.test(few.text()),
    "no maximum printed",
  );
  assertNoSecrets(few.text(), few.container.innerHTML);
  await few.unmount();

  const enough = await mount(
    tv(
      lobby({
        player_count: 3,
        players: [
          { participant_id: "participant-uuid-2222", display_name: "Jordan" },
          { participant_id: "participant-uuid-3333", display_name: null },
        ],
      }),
      null,
    ),
  );
  assert.ok(enough.text().includes("3 seated. The host can start the game."));
  assert.ok(
    enough.text().includes("Guest"),
    "an unnamed player is not shown as an ID",
  );
  assert.equal(gameButtons(enough).length, 0, "the TV has no controls");
  await enough.unmount();
});

test("the TV shows connecting, cannot-reach and game-gone states", async () => {
  const connecting = await mount(tv(null, null));
  assert.ok(connecting.text().includes("Connecting..."));
  await connecting.unmount();

  const opening = await mount(tv(null, null, { opening: true }));
  assert.ok(opening.text().includes("Opening the office…"));
  await opening.unmount();

  const down = await mount(tv(null, null, { unreachable: true }));
  assert.ok(down.text().includes("Cannot reach the game. Trying again."));
  await down.unmount();

  const gone = await mount(tv(null, null, { gone: true }));
  assert.ok(gone.text().includes("This game is no longer running."));
  await gone.unmount();
});

test("one failed lobby poll puts no notice on the TV", async () => {
  const stuck =
    "I can't reach the laptop running tonight's game. Check that the game window is still open on it.";
  mock.timers.enable({ apis: ["setTimeout"] });
  const page = await mount(tv(lobby(), null, { unreachable: true }));
  const pass = async (ms: number) => {
    await act(async () => {
      mock.timers.tick(ms);
    });
  };
  try {
    assert.ok(!page.text().includes("Cannot reach the game."), page.text());
    await pass(9_000);
    assert.ok(!page.text().includes(stuck));
    await pass(1_500);
    assert.ok(page.text().includes(stuck), page.text());
    await page.rerender(tv(lobby(), null));
    assert.ok(!page.text().includes(stuck));
    // The clock starts again with the next failure.
    await page.rerender(tv(lobby(), null, { unreachable: true }));
    assert.ok(!page.text().includes(stuck));
  } finally {
    await page.unmount();
    mock.timers.reset();
  }
});

test("screen 23 on the TV: Paused and the time left, from the engine's seconds", async () => {
  const page = await mount(
    tv(
      lobby({ status: "paused" }),
      round({ status: "paused", secondsLeft: 102 }),
    ),
  );
  assert.ok(page.text().includes("Paused"));
  assert.ok(page.text().includes("1:42 left in this part"));
  assertNoSecrets(page.text(), page.container.innerHTML);
  await page.unmount();
  assert.equal(formatClock(5), "0:05");
  assert.equal(formatClock(-3), "0:00");
});

test("the TV in play shows no beat, phase or concept name", async () => {
  const page = await mount(tv(lobby({ status: "active" }), round()));
  assert.ok(page.text().includes("Play continues."));
  for (const word of ["scene", "The Study", "A line", "Current beat"]) {
    assert.ok(!page.text().includes(word), `shows ${word}`);
  }
  assertNoSecrets(page.text(), page.container.innerHTML);
  await page.unmount();
});

test("screen 3, the phone seated: greeting, waiting words, who is at the table, Menu", async () => {
  const page = await mount(phone(lobby(), null));
  assert.ok(page.text().includes("You're hired, Jordan."));
  assert.ok(
    page
      .text()
      .includes(
        "Look at the TV while the others arrive. The host starts the game.",
      ),
  );
  assert.ok(page.text().includes("At the table: Jordan"));
  assert.ok(page.button("Menu"));
  assertNoSecrets(page.text(), page.container.innerHTML);
  await page.unmount();
});

test("any player can pause from the phone's own bar, and resume from the paused screen", async () => {
  const calls: string[] = [];
  const asked = {
    ...controls,
    pause: async () => void calls.push("pause"),
    resume: async () => void calls.push("resume"),
  };
  const view = (status: string) =>
    phone(lobby({ status }), round(), { controls: asked });
  const page = await mount(view("active"));
  const pause = page.container.querySelector<HTMLButtonElement>(
    '[aria-label="Pause"]',
  );
  assert.ok(pause, "a player who is not the host sees Pause without a menu");
  pause.click();
  assert.deepEqual(calls, ["pause"]);

  await page.rerender(view("paused"));
  assert.ok(page.text().includes("Paused"));
  assert.equal(page.container.querySelector('[aria-label="Pause"]'), null);
  await page.click("Resume");
  assert.deepEqual(calls, ["pause", "resume"]);
  await page.click("Menu");
  assert.ok(page.button("Resume"), "it is still in the menu too");
  assertNoSecrets(page.text(), page.container.innerHTML);
  await page.unmount();
});

test("a pause that fails says so, and the game goes on", async () => {
  const page = await mount(
    phone(lobby({ status: "active" }), round(), {
      controls: {
        ...controls,
        pause: async () => {
          throw new Error("offline");
        },
      },
    }),
  );
  await page.click("Pause");
  assert.ok(page.text().includes("That did not work. Try again."));
  await page.unmount();
});

test("the phone in play and at the end, and when the game is gone", async () => {
  const play = await mount(phone(lobby({ status: "active" }), round()));
  assert.ok(play.text().includes("Eyes on the TV."));
  assertNoSecrets(play.text(), play.container.innerHTML);
  await play.unmount();

  const over = await mount(phone(lobby({ status: "completed" }), round()));
  assert.ok(over.text().includes("The game has ended."));
  await over.unmount();

  const gone = await mount(phone(null, null, { gone: true }));
  assert.ok(gone.text().includes("This game is no longer running."));
  assert.equal(
    gone.container.querySelector("a")?.getAttribute("href"),
    "/join",
    "a way back to the join page",
  );
  await gone.unmount();
});

test("Settings: text size, motion, room code and rejoin link; the link is the join address", async () => {
  const changes: Array<{ textSize: string; reduceMotion: string }> = [];
  const page = await mount(
    createElement(SettingsPanel, {
      settings: DEFAULT_SETTINGS,
      onChange: (next) => void changes.push(next),
      roomCode: "K7QP",
      joinUrl: "https://app.test/join?code=K7QP",
      onBack: () => undefined,
    }),
  );
  for (const words of [
    "Text size",
    "Normal",
    "Large",
    "Extra large",
    "Reduce motion",
    "Follow my phone",
    "Always",
    "Room code: K7QP",
    "https://app.test/join?code=K7QP",
  ]) {
    assert.ok(page.text().includes(words), `shows ${words}`);
  }
  assert.ok(page.button("Copy link"));
  assert.ok(!page.text().includes("Leave game"), "Leave game is not offered");
  assert.ok(!page.text().includes("token"));

  const large = Array.from(page.container.querySelectorAll("label")).find((l) =>
    l.textContent?.includes("Large"),
  )!;
  (large.querySelector("input") as HTMLInputElement).click();
  assert.deepEqual(changes[0], { textSize: "large", reduceMotion: "system" });
  await page.unmount();
});

test("a game that vanishes while the Menu is open shows the way back, not an empty phone", async () => {
  const page = await mount(phone(lobby({ status: "active" }), round()));
  await page.click("Menu");
  assert.ok(page.button("Pause"), "the menu is open");

  await page.rerender(phone(null, null, { gone: true }));
  assert.ok(page.text().includes("This game is no longer running."));
  assert.equal(
    page.container.querySelector("a")?.getAttribute("href"),
    "/join",
  );
  await page.unmount();

  // The same when Settings is the open panel.
  const settings = await mount(phone(lobby({ status: "active" }), round()));
  await settings.click("Menu");
  await settings.click("Settings");
  await settings.rerender(phone(null, null, { gone: true }));
  assert.ok(settings.text().includes("This game is no longer running."));
  await settings.unmount();
});

test("an unnamed player is shown with the shared word from the copy file", async () => {
  const page = await mount(
    tv(
      lobby({
        players: [
          { participant_id: "participant-uuid-3333", display_name: null },
        ],
      }),
      null,
    ),
  );
  assert.ok(page.text().includes("Guest"));
  await page.unmount();
});

function joinPage(replies: Response[]) {
  const sent: string[] = [];
  const paths: string[] = [];
  const fetcher = (async (_input: unknown, init?: RequestInit) => {
    sent.push((JSON.parse(String(init?.body)) as { name: string }).name);
    return replies.shift()!;
  }) as typeof fetch;
  const element = createElement(JoinScreen, {
    code: "K7QP",
    deps: {
      store: createSeatStore(() => memoryStorage()),
      fetchLobby: async () => lobby(),
      join: (name: string, code: string, key: string) =>
        joinLobby(name, code, fetcher, key),
      exchange: async () => ({
        idToken: "id",
        refreshToken: "refresh",
        expiresAt: 9e12,
      }),
      navigate: (path: string) => void paths.push(path),
    },
  });
  return { sent, paths, element };
}

test("a taken name shows the suggestion and joins with it", async () => {
  window.sessionStorage.clear();
  const h = joinPage([
    Response.json(
      { detail: { code: "name_taken", suggestion: "Sam B" } },
      { status: 409 },
    ),
    Response.json(
      {
        participant_id: "p-2",
        session_id: "game-1",
        display_name: "Sam B",
        character_id: "c-2",
        player_token: "t",
      },
      { status: 201 },
    ),
  ]);
  const page = await mount(h.element);
  await typeInto(
    page.container.querySelector("#name") as HTMLInputElement,
    "Sam",
  );
  await page.click("Join");
  assert.ok(page.text().includes("Sam is taken. Sam B?"), page.text());
  assert.ok(!page.text().includes("This game has started"));
  assert.deepEqual(h.paths, []);

  await page.click("Join as Sam B");
  assert.deepEqual(h.sent, ["Sam", "Sam B"]);
  assert.deepEqual(h.paths, ["/play"]);
  await page.unmount();
  window.sessionStorage.clear();
});

test("a taken name with no suggestion asks for another, and typing clears it", async () => {
  window.sessionStorage.clear();
  const h = joinPage([
    Response.json(
      { detail: { code: "name_taken", suggestion: null } },
      { status: 409 },
    ),
  ]);
  const page = await mount(h.element);
  const input = page.container.querySelector("#name") as HTMLInputElement;
  await typeInto(input, "Sam");
  await page.click("Join");
  assert.ok(
    page.text().includes("That name is taken. Try another, then tap Join."),
  );
  assert.ok(!page.text().includes("Join as"));
  await typeInto(input, "Samira");
  assert.ok(!page.text().includes("That name is taken."));
  await page.unmount();
  window.sessionStorage.clear();
});

// AW-427: the host's own phone says so, and has Start on it.
function hostLobby(
  over: {
    role?: "host" | "player";
    isHost?: boolean;
    players?: number;
    start?: () => Promise<void>;
  } = {},
) {
  const room =
    over.isHost === undefined
      ? null
      : round({
          sessionStatus: "created",
          phase: null,
          status: null,
          players: [
            {
              participantId: "participant-uuid-2222",
              name: "Jordan",
              ready: false,
              isHost: over.isHost,
            },
          ],
        });
  return createElement(PhoneView, {
    sessionId: "game-uuid-1111",
    displayName: "Jordan",
    participantId: "participant-uuid-2222",
    joinCode: "K7QP",
    joinUrl: "https://app.test/join?code=K7QP",
    feed: {
      lobby: lobby({ player_count: over.players ?? 2 }),
      round: room,
      unreachable: false,
      gone: false,
    },
    role: over.role ?? "player",
    controls: { ...controls, start: over.start ?? noop },
    settings: DEFAULT_SETTINGS,
    onSettingsChange: () => undefined,
    slots: {},
  });
}

const HOST_LINE = "You're the host. Start when everyone's here.";

test("the host's lobby says they are the host and has Start", async () => {
  let starts = 0;
  const page = await mount(
    hostLobby({
      role: "host",
      isHost: true,
      start: async () => void (starts += 1),
    }),
  );
  assert.ok(page.text().includes(HOST_LINE), page.text());
  assert.ok(!page.text().includes("The host starts the game."));
  await page.click("Start game");
  assert.equal(starts, 1);
  await page.unmount();

  const short = await mount(hostLobby({ role: "host", players: 1 }));
  assert.ok(short.button("Start game").disabled, "disabled below the minimum");
  assert.ok(short.text().includes("Needs 2 or more players."));
  await short.unmount();
});

test("a start that fails says so and can be tapped again", async () => {
  const page = await mount(
    hostLobby({
      role: "host",
      start: async () => {
        throw new Error("engine down");
      },
    }),
  );
  await page.click("Start game");
  assert.ok(
    page.text().includes("The game won't budge. Tap Start game again."),
  );
  assert.ok(!page.button("Start game").disabled);
  await page.unmount();
});

test("nobody else's lobby shows Start or the host line", async () => {
  for (const element of [
    hostLobby(),
    hostLobby({ isHost: false }),
    // The role was read before the host handed over; the room knows better.
    hostLobby({ role: "host", isHost: false }),
  ]) {
    const page = await mount(element);
    assert.ok(!page.text().includes(HOST_LINE));
    assert.ok(!page.buttons().some((b) => b.textContent === "Start game"));
    assert.ok(page.text().includes("The host starts the game."));
    await page.unmount();
  }
});

test("a phone that became host from the room view gets Start in the Menu", async () => {
  const page = await mount(hostLobby({ role: "player", isHost: true }));
  await page.click("Menu");
  assert.ok(page.button("Start game"));
  await page.unmount();
});

// AW-426: a phone still in a room that a new one replaced.
test("a closed room shows the new code and a Join link", async () => {
  const page = await mount(
    phone(lobby({ status: "abandoned", successor_join_code: "N3WC" }), null),
  );
  assert.ok(
    page.text().includes("This room has closed. The new code is N3WC."),
    page.text(),
  );
  const link = page.container.querySelector("a");
  assert.equal(link?.textContent, "Join");
  assert.equal(link?.getAttribute("href"), "/join?code=N3WC");
  assert.ok(!page.text().includes("You're hired"));
  assertNoSecrets(page.text(), page.container.innerHTML);
  await page.unmount();
});

test("a closed room with no new code says to look at the TV", async () => {
  const page = await mount(phone(lobby({ status: "abandoned" }), null));
  assert.ok(
    page.text().includes("This room has closed. The new code is on the TV."),
    page.text(),
  );
  assert.equal(
    page.container.querySelector("a")?.getAttribute("href"),
    "/join",
  );
  await page.unmount();
});
