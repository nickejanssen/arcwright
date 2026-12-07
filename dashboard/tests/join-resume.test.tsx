// Acceptance 1: sign-in kept across a closed tab. The join page resumes a
// stored seat without calling lobby-join, so no second seat is made.

import assert from "node:assert/strict";
import test from "node:test";

import { createElement } from "react";
import { ApiError, JoinError, joinLobby } from "../src/api/lobby.js";
import type { LobbyJoinResult, LobbyState } from "../src/api/lobby.js";
import { createSeatStore } from "../src/api/seatStore.js";
import { mount, memoryStorage, setUrl, typeInto } from "./helpers/dom.js";
import App from "../src/App.js";
import JoinScreen from "../src/screens/JoinScreen.js";

const auth = { idToken: "id", refreshToken: "refresh", expiresAt: 9e12 };

function lobby(status: string): LobbyState {
  return {
    session_id: "game-1",
    join_code: "K7QP",
    status,
    current_beat_id: "beat_internal_1",
    is_terminal: false,
    min_players: 2,
    player_count: 1,
    players: [],
  };
}

function setup(fetchLobby: (id: string) => Promise<LobbyState>) {
  const storage = memoryStorage();
  const store = createSeatStore(() => storage);
  const calls = { join: 0, navigate: [] as string[] };
  const deps = {
    store,
    fetchLobby,
    join: async (): Promise<LobbyJoinResult> => {
      calls.join += 1;
      return {
        participant_id: "p-new",
        session_id: "game-1",
        display_name: "Jordan",
        character_id: "c-new",
        player_token: "custom-token",
      };
    },
    exchange: async () => auth,
    navigate: (path: string) => void calls.navigate.push(path),
  };
  return { store, storage, calls, deps };
}

function save(store: ReturnType<typeof createSeatStore>) {
  store.save({
    gameId: "game-1",
    joinCode: "K7QP",
    participantId: "p-1",
    characterId: "c-1",
    displayName: "Jordan",
    auth,
  });
}

test("a closed and reopened tab goes straight to the phone page without joining again", async () => {
  const { store, calls, deps } = setup(async () => lobby("active"));
  save(store);

  const page = await mount(createElement(JoinScreen, { code: "k7qp", deps }));

  assert.deepEqual(calls.navigate, ["/play"]);
  assert.equal(calls.join, 0, "lobby-join is never called for a held seat");
  assert.ok(!page.text().includes("Join"), "the form does not flash");
  await page.unmount();
});

test("a link with no code resumes the most recent seat", async () => {
  const { store, calls, deps } = setup(async () => lobby("created"));
  save(store);

  const page = await mount(createElement(JoinScreen, { deps }));
  assert.deepEqual(calls.navigate, ["/play"]);
  await page.unmount();
});

test("a different code shows the form and leaves the other seat alone", async () => {
  const { store, calls, deps } = setup(async () => lobby("active"));
  save(store);

  const page = await mount(createElement(JoinScreen, { code: "OTHR", deps }));
  assert.deepEqual(calls.navigate, []);
  assert.ok(page.button("Join"));
  assert.ok(store.get("game-1"), "the held seat is untouched");
  await page.unmount();
});

test("a QR rejoin keeps its room when another tab updates the most recent seat", async () => {
  const storage = memoryStorage();
  let clock = Date.now() + 60_000;
  const store = createSeatStore(
    () => storage,
    () => ++clock,
  );
  save(store);
  const firstSeat = store.get("game-1")!;
  const globals = globalThis as Record<string, unknown>;
  const savedLocal = Object.getOwnPropertyDescriptor(globals, "localStorage");
  const realFetch = globals.fetch;
  const seen: string[] = [];
  Object.defineProperty(globals, "localStorage", {
    value: storage,
    configurable: true,
  });
  setUrl("https://app.test/join?code=K7QP");
  const realReplace = window.history.replaceState;
  const realNavigate = window.location.replace;
  function otherTabOpensItsRoom() {
    // Simulate the other tab selecting its own room during the handoff.
    store.save({
      ...firstSeat,
      gameId: "game-2",
      joinCode: "NEXT",
      displayName: "Other",
    });
  }
  window.history.replaceState = (...args) => {
    otherTabOpensItsRoom();
    realReplace.apply(window.history, args);
  };
  window.location.replace = (url) => {
    otherTabOpensItsRoom();
    setUrl(new URL(url, window.location.href).href);
  };
  globals.fetch = async (input: RequestInfo | URL) => {
    seen.push(String(input));
    return Response.json(lobby("active"));
  };
  try {
    const initial = await mount(createElement(App));
    try {
      assert.equal(window.location.pathname, "/play");
      assert.equal(window.location.search + window.location.hash, "");
      assert.equal(store.mostRecent()?.gameId, "game-2");
      assert.ok(!seen.some((url) => url.includes("/sessions/game-2/")));
    } finally {
      await initial.unmount();
    }

    // A reload has the same entry in this tab but fresh component state.
    store.touch("game-2");
    seen.length = 0;
    const reopened = await mount(createElement(App));
    try {
      assert.ok(seen.some((url) => url.includes("/sessions/game-1/")));
      assert.ok(!seen.some((url) => url.includes("/sessions/game-2/")));
    } finally {
      await reopened.unmount();
    }

    store.clear("game-1");
    seen.length = 0;
    const missing = await mount(createElement(App));
    try {
      assert.match(missing.text(), /This tab could not open your seat/);
      assert.deepEqual(seen, []);
    } finally {
      await missing.unmount();
    }

    realReplace.call(window.history, { gameId: 42 }, "", "/play");
    const malformed = await mount(createElement(App));
    try {
      assert.match(malformed.text(), /This tab could not open your seat/);
      assert.deepEqual(seen, []);
    } finally {
      await malformed.unmount();
    }

    realReplace.call(window.history, null, "", "/play");
    const direct = await mount(createElement(App));
    try {
      assert.ok(seen.some((url) => url.includes("/sessions/game-2/")));
      assert.ok(!seen.some((url) => url.includes("/sessions/game-1/")));
    } finally {
      await direct.unmount();
    }
  } finally {
    window.history.replaceState = realReplace;
    window.location.replace = realNavigate;
    window.history.replaceState(null, "", "/join");
    globals.fetch = realFetch;
    if (savedLocal) Object.defineProperty(globals, "localStorage", savedLocal);
    else delete globals.localStorage;
  }
});

test("a game that no longer exists clears the seat and shows the form", async () => {
  const { store, deps, calls } = setup(async () => {
    throw new ApiError("gone", 404);
  });
  save(store);

  const page = await mount(createElement(JoinScreen, { code: "K7QP", deps }));
  assert.equal(store.get("game-1"), null);
  assert.deepEqual(calls.navigate, []);
  assert.ok(page.button("Join"));
  await page.unmount();
});

test("a finished game clears the seat and shows the form", async () => {
  const { store, deps } = setup(async () => lobby("completed"));
  save(store);

  const page = await mount(createElement(JoinScreen, { deps }));
  assert.equal(store.get("game-1"), null);
  assert.ok(page.button("Join"));
  await page.unmount();
});

test("an engine that cannot be reached keeps the seat and goes to the phone page", async () => {
  const { store, calls, deps } = setup(async () => {
    throw new Error("network down");
  });
  save(store);

  const page = await mount(createElement(JoinScreen, { deps }));
  assert.deepEqual(calls.navigate, ["/play"]);
  assert.ok(store.get("game-1"));
  await page.unmount();
});

test("a blocked phone handoff retries the selected rejoin without joining again", async () => {
  const { store, calls, deps } = setup(async () => {
    throw new Error("network down");
  });
  save(store);
  let blocked = true;
  const selected: string[] = [];
  const originalNavigate = deps.navigate;
  const page = await mount(
    createElement(JoinScreen, {
      code: "K7QP",
      deps: {
        ...deps,
        navigate(path, gameId) {
          if (blocked) throw new Error("history unavailable");
          selected.push(gameId);
          originalNavigate(path);
        },
      },
    }),
  );
  try {
    assert.match(page.text(), /This phone would not save your seat/);
    assert.deepEqual(calls.navigate, []);
    assert.ok(store.get("game-1"));

    blocked = false;
    await page.click("Join");
    assert.deepEqual(calls.navigate, ["/play"]);
    assert.deepEqual(selected, ["game-1"]);
    assert.equal(calls.join, 0);
  } finally {
    await page.unmount();
  }
});

test("joining stores the seat and opens the phone page with no ID in the address", async () => {
  const { store, calls, deps } = setup(async () => lobby("created"));
  const page = await mount(createElement(JoinScreen, { code: "k7qp", deps }));

  await typeInto(
    page.container.querySelector("#name") as HTMLInputElement,
    "Jordan",
  );
  await page.click("Join");

  assert.equal(calls.join, 1);
  assert.deepEqual(calls.navigate, ["/play"]);
  const kept = store.get("game-1");
  assert.equal(kept?.displayName, "Jordan");
  assert.equal(kept?.joinCode, "K7QP");
  await page.unmount();
});

test("a refused join says why, in plain words", async () => {
  for (const [failure, words] of [
    ["bad_code", "That code did not work. Check the TV."],
    ["started", "This game has started. Use the phone you joined with."],
    ["room_full", "This room is full."],
  ] as const) {
    const { deps } = setup(async () => lobby("created"));
    deps.join = async () => {
      throw new JoinError(failure, 409);
    };
    const page = await mount(createElement(JoinScreen, { code: "K7QP", deps }));
    await typeInto(
      page.container.querySelector("#name") as HTMLInputElement,
      "Jordan",
    );
    await page.click("Join");
    assert.ok(page.text().includes(words), `shows: ${words}`);
    await page.unmount();
  }
});

test("an interrupted join reuses its attempt through a retry and a tab refresh", async () => {
  window.sessionStorage.clear();
  const { store, deps, calls } = setup(async () => lobby("created"));
  const firstJoin = deps.join;
  const attempts: Array<{ code: string; key?: string }> = [];
  let exchanges = 0;
  const joinDeps = {
    ...deps,
    join: async (_name: string, code: string, key?: string) => {
      attempts.push({ code, key });
      const result = await firstJoin();
      if (attempts.length < 4) throw new Error("join response lost");
      return result;
    },
    exchange: async () => {
      if (++exchanges === 1) throw new Error("sign-in interrupted");
      return auth;
    },
  };
  const render = async (code: string) => {
    const page = await mount(
      createElement(JoinScreen, { code, deps: joinDeps }),
    );
    await typeInto(
      page.container.querySelector("#name") as HTMLInputElement,
      "Jordan",
    );
    return page;
  };

  const original = await render("k7qp");
  await original.click("Join");
  await original.click("Join");
  await original.unmount();

  const otherRoom = await render("OTHR");
  await otherRoom.click("Join");
  await otherRoom.unmount();

  const refreshed = await render("K7QP");
  try {
    await refreshed.click("Join");
    assert.equal(store.get("game-1"), null);
    await refreshed.click("Join");
    assert.deepEqual(
      attempts.map(({ code }) => code),
      ["K7QP", "K7QP", "OTHR", "K7QP", "K7QP"],
    );
    const key = attempts[0]?.key;
    assert.match(key ?? "", /^[a-f0-9]{64}$/);
    assert.ok(
      attempts[1]?.key === key &&
        attempts[3]?.key === key &&
        attempts[4]?.key === key,
    );
    assert.ok(attempts[2]?.key && attempts[2].key !== key);
    assert.equal(store.get("game-1")?.participantId, "p-new");
    assert.equal(store.get("game-1")?.characterId, "c-new");
    assert.deepEqual(calls.navigate, ["/play"]);
    assert.equal(
      window.sessionStorage.length,
      1,
      "only the other room remains pending",
    );
  } finally {
    await refreshed.unmount();
    window.sessionStorage.clear();
  }
});

test("the join API sends the attempt privately and recognizes room_full", async () => {
  const key = "ab".repeat(32);
  await assert.rejects(
    joinLobby(
      "Test Player",
      "k7qp",
      async (url, init) => {
        assert.equal(url, "/v1/lobby-join");
        assert.deepEqual(JSON.parse(String(init?.body)), {
          name: "Test Player",
          join_code: "K7QP",
          join_attempt_key: key,
        });
        return Response.json(
          { detail: { code: "room_full" } },
          { status: 409 },
        );
      },
      key,
    ),
    (error: unknown) =>
      error instanceof JoinError && error.failure === "room_full",
  );
});

test("a browser that will not keep the seat leaves the player on a message, and trying again never joins twice", async () => {
  const { store, calls, deps } = setup(async () => lobby("created"));
  let blocked = true;
  let handoffBlocked = true;
  const selected: string[] = [];
  deps.store = {
    ...store,
    save: (seat) => (blocked ? false : store.save(seat)),
  };
  const originalNavigate = deps.navigate;
  const page = await mount(
    createElement(JoinScreen, {
      code: "K7QP",
      deps: {
        ...deps,
        navigate(path, gameId) {
          if (handoffBlocked) throw new Error("history unavailable");
          selected.push(gameId);
          originalNavigate(path);
        },
      },
    }),
  );
  await typeInto(
    page.container.querySelector("#name") as HTMLInputElement,
    "Jordan",
  );

  await page.click("Join");
  assert.equal(calls.join, 1, "the engine made the seat once");
  assert.deepEqual(calls.navigate, [], "the phone does not go to /play");
  assert.ok(
    page.text().includes("This phone would not save your seat."),
    "a plain message stays on screen",
  );
  assert.ok(page.button("Join"), "the form is still there");

  // Storage works again and the same seat is saved, but navigation fails.
  blocked = false;
  await page.click("Join");
  assert.equal(calls.join, 1, "no second seat is made");
  assert.deepEqual(calls.navigate, []);
  assert.equal(store.get("game-1")?.characterId, "c-new");

  handoffBlocked = false;
  await page.click("Join");
  assert.equal(calls.join, 1, "no second seat is made");
  assert.deepEqual(calls.navigate, ["/play"]);
  assert.deepEqual(selected, ["game-1"]);
  await page.unmount();
});
