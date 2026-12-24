import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import test from "node:test";
import { Window } from "happy-dom";
import renderer from "../../nightcap/mini_games/battle-of-wits/client/renderer.ts";
import { tvScores } from "../src/mini-game-kit/index";
import type { MiniGameContext } from "../src/mini-game-kit/index";
import { mountPreview } from "../src/standalone-preview";
import { mountRoom } from "../src/standalone-room";

test("preview switches phone and TV pretend states without joining a room", async () => {
  const html = await readFile(
    resolve(process.env.DASHBOARD_DIR ?? "dashboard", "standalone/index.html"),
    "utf8",
  );
  const window = new Window({ url: "http://localhost:8766" });
  window.document.write(html);
  const root = window.document.querySelector("main")!;
  const contexts: MiniGameContext[] = [];
  const surfaces = {
    phone: { runtimeState: { player: { pretend: { lives: 1 } } } },
    shared_display: { runtimeState: {}, playerNames: { a: "Ada" } },
  };
  await mountPreview(
    root as unknown as HTMLElement,
    {
      gameId: "quick-wits",
      mount(stage, context) {
        contexts.push(context);
        stage.append(stage.ownerDocument.createElement("h2"));
        if (context.surface === "shared_display")
          tvScores(stage, undefined, [{ id: "a", score: 5 }]);
        return { update() {}, handleEvent() {}, unmount() {} };
      },
    },
    async (request) => {
      assert.equal(request, "/api/preview");
      return Response.json({
        definition: { game_id: "quick-wits" },
        participantId: "seat",
        characterId: "pretend",
        frames: [
          { label: "Opening", remainingMs: 2000, surfaces },
          { label: "Later", remainingMs: null, surfaces },
        ],
      });
    },
  );
  assert.equal(root.querySelector("form")!.hidden, true);
  assert.match(root.querySelector("#room-setup")!.textContent!, /Preview only/);
  assert.equal(contexts[0].characterId, "pretend");
  const surface = root.querySelector<HTMLSelectElement>("#preview-surface")!;
  surface.value = "shared_display";
  surface.dispatchEvent(new window.Event("change"));
  assert.equal(contexts[1].surface, "shared_display");
  assert.equal(contexts[1].characterId, "");
  assert.deepEqual(contexts[1].state.runtimeState, {});
  const frame = root.querySelector<HTMLSelectElement>("#preview-state")!;
  frame.value = "1";
  frame.dispatchEvent(new window.Event("change"));
  assert.equal(contexts[2].state.deadlineAt, null);
  // The real TV draws the scores; here one plain line does.
  assert.deepEqual(
    Array.from(
      root.querySelectorAll(".mgk-plain-scores"),
      (x) => x.textContent,
    ),
    ["Ada: 5"],
  );
  assert.equal((await contexts[2].submit({})).isAccepted, false);
});

test("a source page gives room directions and waits for the client before enabling Join", async () => {
  const html = await readFile(
    resolve(process.env.DASHBOARD_DIR ?? "dashboard", "standalone/index.html"),
    "utf8",
  );
  const window = new Window({ url: "http://localhost:8766" });
  window.document.write(html);
  const root = window.document.querySelector("main")!;
  const setup = root.querySelector<HTMLElement>("#room-setup")!;
  const form = root.querySelector<HTMLFormElement>("form")!;
  const join = form.querySelector<HTMLButtonElement>("button")!;
  assert.equal(root.querySelector("h1")?.textContent, "Mini-game room");
  assert.equal(form.hidden, true);
  assert.match(setup.textContent ?? "", /Open on this PC/);

  let failJoin: (reason: Error) => void = () => {};
  const fetcher: typeof fetch = () =>
    new Promise((_, reject) => {
      failJoin = reject;
    });
  const stop = mountRoom(root as unknown as HTMLElement, renderer, fetcher);
  try {
    assert.equal(setup.hidden, true);
    assert.equal(form.hidden, false);
    form.dispatchEvent(new window.Event("submit", { cancelable: true }));
    assert.equal(join.disabled, true);
    assert.equal(join.textContent, "Joining…");
    failJoin(new Error("offline"));
    await new Promise<void>((done) => setImmediate(done));
    assert.equal(join.disabled, false);
    assert.match(
      root.querySelector("#message")?.textContent ?? "",
      /Can't reach the room.*PowerShell/,
    );
  } finally {
    stop();
  }
});

test("players enter a code and only the host sees Start", async () => {
  const html = await readFile(
    resolve(process.env.DASHBOARD_DIR ?? "dashboard", "standalone/index.html"),
    "utf8",
  );
  for (const host of [false, true]) {
    const window = new Window({
      url: "http://localhost:8766/" + (host ? "#host=room-host-proof" : ""),
    });
    window.document.write(html.replace("__ROOM_ACCESS__", "code"));
    const root = window.document.querySelector("main")!;
    const form = root.querySelector<HTMLFormElement>("form")!;
    const code = root.querySelector<HTMLInputElement>("#room-code")!;
    const button = root.querySelector<HTMLButtonElement>("#start")!;
    const requests: string[] = [];
    const stop = mountRoom(
      root as unknown as HTMLElement,
      renderer,
      async (path, init) => {
        requests.push(String(path));
        assert.equal(
          (init?.headers as Headers).get("X-Room-Host"),
          host ? "room-host-proof" : null,
        );
        if (path === "/api/join") {
          assert.equal(
            JSON.parse(String(init?.body)).code,
            host ? "" : "ABCD234",
          );
          return Response.json({
            token: "seat",
            participant_id: "p",
            character_id: "c",
          });
        }
        return Response.json({
          players: ["Morgan"],
          game: null,
          definition: null,
          canStart: host,
        });
      },
    );
    try {
      assert.equal(window.location.hash, "");
      assert.equal(code.required, !host);
      if (!host) code.value = "ABCD234";
      form.dispatchEvent(new window.Event("submit", { cancelable: true }));
      await new Promise<void>((done) => setImmediate(done));
      assert.deepEqual(requests, ["/api/join", "/api/room"]);
      assert.equal(button.hidden, !host);
    } finally {
      stop();
    }
  }
});

test("a new room revision refreshes the screen without clearing the seat", async () => {
  const html = await readFile(
    resolve(process.env.DASHBOARD_DIR ?? "dashboard", "standalone/index.html"),
    "utf8",
  );
  const window = new Window({ url: "http://192.0.2.15:8765" });
  window.document.write(html.replace("__ROOM_REVISION__", "0"));
  const key = "battle-of-wits-seat";
  const saved = JSON.stringify({
    token: "seat-token",
    character_id: "char",
    participant_id: "seat",
  });
  window.sessionStorage.setItem(key, saved);
  let reloads = 0;
  window.location.reload = () => {
    reloads += 1;
  };
  const root = window.document.querySelector("main")!;
  const fetcher: typeof fetch = async () =>
    Response.json({
      players: ["Kit"],
      game: null,
      definition: null,
      revision: 1,
    });
  const stop = mountRoom(root as unknown as HTMLElement, renderer, fetcher);
  try {
    await new Promise<void>((done) => setImmediate(done));
    assert.equal(reloads, 1);
    assert.equal(window.sessionStorage.getItem(key), saved);
  } finally {
    stop();
  }
});

test("the standalone phone shows tied winners and every rank after a round", async () => {
  const html = await readFile(
    resolve(process.env.DASHBOARD_DIR ?? "dashboard", "standalone/index.html"),
    "utf8",
  );
  const window = new Window({ url: "http://192.0.2.15:8765" });
  window.document.write(html);
  window.sessionStorage.setItem(
    "battle-of-wits-seat",
    JSON.stringify({
      token: "seat-token",
      character_id: "character-river",
      participant_id: "river",
    }),
  );
  const root = window.document.querySelector("main")!;
  const fetcher: typeof fetch = async () =>
    Response.json({
      players: ["River", "Kit", "Ari"],
      definition: { game_id: "battle-of-wits", version: "0.1.0" },
      game: {
        runId: "finished-round",
        gameId: "battle-of-wits",
        status: "completed",
        deadlineAt: null,
        mySubmissions: [],
        playerNames: { river: "River", kit: "Kit", ari: "Ari" },
        resultHold: { phaseEntry: 0, standing: [["river", "kit"], ["ari"]] },
      },
    });
  const stop = mountRoom(root as unknown as HTMLElement, renderer, fetcher);
  try {
    await new Promise<void>((done) => setImmediate(done));
    const result = root.querySelector("#game")!;
    assert.equal(result.hidden, false);
    assert.match(result.textContent, /Winners: River, Kit/);
    assert.deepEqual(
      [...result.querySelectorAll("ol li")].map((row) => row.textContent),
      ["River, Kit", "Ari"],
    );
    assert.doesNotMatch(root.textContent, /Back to the story shortly/);
    assert.equal(
      root.querySelector<HTMLButtonElement>("#start")?.hidden,
      false,
    );
  } finally {
    stop();
    await window.happyDOM.close();
  }
});

test("two phone views join, show private state, and reconnect independently", async () => {
  const html = await readFile(
    resolve(process.env.DASHBOARD_DIR ?? "dashboard", "standalone/index.html"),
    "utf8",
  );
  const requests: string[] = [];
  const view = (token: string) => ({
    players: ["River", "Kit"],
    definition: { game_id: "battle-of-wits", version: "0.1.0" },
    game: {
      runId: "test-round",
      gameId: "battle-of-wits",
      status: "active",
      deadlineAt: new Date(Date.now() + 12000).toISOString(),
      mySubmissions: [],
      runtimeState: {
        stage: {
          phase: "question",
          index: 0,
          total: 3,
          kind: "choice",
          prompt: token === "River" ? "River's state" : "Kit's state",
          options: [{ id: "one", label: "One" }],
        },
        player: {},
      },
    },
  });
  function makePhone() {
    const window = new Window({ url: "http://192.0.2.15:8765" });
    window.document.write(html);
    const root = window.document.querySelector("main")!;
    const fetcher: typeof fetch = async (input, init) => {
      const path = String(input);
      const token = new Headers(init?.headers)
        .get("Authorization")
        ?.replace("Bearer ", "");
      if (path === "/api/join") {
        const { name } = JSON.parse(String(init?.body));
        return Response.json({
          token: name,
          character_id: name + "-character",
          participant_id: name + "-participant",
        });
      }
      assert.ok(token);
      requests.push(token);
      if (path === "/api/answer") {
        return Response.json({ submissionId: "saved", isAccepted: true });
      }
      return Response.json(view(token));
    };
    const mount = () =>
      mountRoom(root as unknown as HTMLElement, renderer, fetcher);
    return { window, root, mount };
  }
  const phones = [makePhone(), makePhone()];
  const close = phones.map((phone) => phone.mount());
  try {
    for (const [i, name] of ["River", "Kit"].entries()) {
      const { root, window } = phones[i];
      root.querySelector("input")!.value = name;
      root.querySelector("form")!.dispatchEvent(new window.Event("submit"));
    }
    await new Promise((done) => setTimeout(done, 25));
    assert.match(phones[0].root.textContent, /River's state/);
    assert.doesNotMatch(phones[0].root.textContent, /Kit's state/);
    assert.match(phones[1].root.textContent, /Kit's state/);
    close[0]();
    close[0] = phones[0].mount();
    await new Promise((done) => setTimeout(done, 25));
    assert.match(phones[0].root.textContent, /River's state/);
    assert.deepEqual(requests, ["River", "Kit", "River"]);
  } finally {
    for (const stop of close) stop();
    for (const { window } of phones) await window.happyDOM.close();
  }
});

test("the standalone phone says a stuck round is over and offers another", async () => {
  const html = await readFile(
    resolve(process.env.DASHBOARD_DIR ?? "dashboard", "standalone/index.html"),
    "utf8",
  );
  const window = new Window({ url: "http://192.0.2.15:8765" });
  window.document.write(html);
  window.sessionStorage.setItem(
    "battle-of-wits-seat",
    JSON.stringify({
      token: "seat-token",
      character_id: "character-river",
      participant_id: "river",
    }),
  );
  const root = window.document.querySelector("main")!;
  const fetcher: typeof fetch = async () =>
    Response.json({
      players: ["River"],
      definition: { game_id: "battle-of-wits", version: "0.1.0" },
      game: {
        runId: "stuck-round",
        gameId: "battle-of-wits",
        status: "cancelled",
        stalled: true,
        deadlineAt: null,
        mySubmissions: [],
        playerNames: { river: "River" },
      },
    });
  const stop = mountRoom(root as unknown as HTMLElement, renderer, fetcher);
  try {
    await new Promise<void>((done) => setImmediate(done));
    assert.match(
      root.querySelector("#game")!.textContent,
      /That game got stuck, so we're moving on\./,
    );
    assert.equal(
      root.querySelector<HTMLButtonElement>("#start")?.hidden,
      false,
    );
  } finally {
    stop();
    await window.happyDOM.close();
  }
});
