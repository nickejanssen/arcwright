// AW-399 (plan 2a): a tap that lands while the room is updating still counts.
// The button under the finger must be the same element before and after the
// update, so redrawing a list never swallows a tap.

import { gameReports } from "./helpers/game-reports.js";
import assert from "node:assert/strict";
import test from "node:test";

import { act, createElement } from "react";
import { Window as HappyWindow } from "happy-dom";

import renderer from "../../nightcap/mini_games/battle-of-wits/client/renderer.ts";
import definition from "../../nightcap/mini_games/battle-of-wits/definitions/0.1.0.json";
import type { RoundState } from "../src/api/round.js";
import type {
  MiniGameContext,
  MiniGameDefinition,
} from "../src/mini-game-kit/index.js";
import type {
  ContentEvent,
  MiniGameState,
} from "../src/mini-game-kit/wire-types.js";
import InvestigatePhone from "../src/screens/round/InvestigatePhone.js";
import { finishUndo, mount, settle } from "./helpers/dom.js";
import {
  ME,
  fakeEngine,
  lobby,
  round,
  withFetch,
} from "./helpers/round-fixtures.js";

function investigate(r: RoundState) {
  return createElement(InvestigatePhone, {
    sessionId: "game-uuid-1111",
    lobby: lobby(),
    round: r,
    seat: { participantId: ME, displayName: "Jordan" },
    getToken: async () => "player-sign-in",
  });
}

test("the investigation list keeps its buttons while others update the room", async () => {
  const engine = fakeEngine({ budget: 3 });
  await withFetch(engine, async () => {
    const before = round({ phase: "choices", secondsLeft: 200, readyCount: 0 });
    const page = await mount(investigate(before));
    const find = () =>
      page
        .buttons()
        .find((b) => b.textContent?.includes("Ask about the evening"))!;
    const pressed = find();

    // Somebody else gets ready and the clock runs into the last minute.
    await page.rerender(
      investigate({
        ...before,
        secondsLeft: 40,
        readyCount: 1,
        waitingFor: [ME],
        players: before.players.map((p) => ({
          ...p,
          ready: p !== before.players[0],
        })),
      }),
    );

    assert.equal(find(), pressed, "the same button element");
    assert.ok(pressed.isConnected);
    await act(async () => {
      pressed.click();
    });
    await settle();
    assert.ok(page.text().includes("Sleuthing…"), "the tap counted");

    // The confirm button survives an update too.
    const yes = page.button("Undo");
    await page.rerender(investigate({ ...before, secondsLeft: 39 }));
    assert.equal(page.button("Undo"), yes);
    await finishUndo();
    assert.equal(engine.effects.length, 1);
    await page.unmount();
  });
});

const question = {
  phase: "question",
  index: 0,
  total: 3,
  kind: "choice",
  prompt: "How many?",
  options: ["One", "Two", "Three", "Four"].map((label) => ({
    id: label.toLowerCase(),
    label,
  })),
  lives: { "char-1": 2, "char-2": 2, "char-3": 2 },
  locked: [] as string[],
};

function quiz(surface: MiniGameContext["surface"]) {
  const window = new HappyWindow();
  const root = window.document.createElement("section");
  window.document.body.appendChild(root);
  const sent: unknown[] = [];
  const told = gameReports(root);
  const state: MiniGameState = {
    runId: "current-run",
    gameId: "battle-of-wits",
    status: "active",
    deadlineAt: new Date(Date.now() + 12000).toISOString(),
    runtimeState: {
      stage: question,
      player: { "char-1": { locked: false } },
    },
    mySubmissions: [],
    playerNames: { "char-1": "River", "char-2": "Kit", "char-3": "Pat" },
  };
  const lifecycle = renderer.mount(root as unknown as HTMLElement, {
    surface,
    sessionId: "room",
    participantId: "seat-1",
    characterId: "char-1",
    state,
    definition: definition as MiniGameDefinition,
    async submit(payload, submissionId) {
      sent.push(payload);
      return { submissionId: submissionId ?? "saved", isAccepted: true };
    },
    onEvent: () => () => {},
    reportPerf: () => {},
  });
  const event = (type: string, payload: object): ContentEvent => ({
    event_id: "event",
    session_id: "room",
    sequence_number: 1,
    timestamp: new Date().toISOString(),
    actor_id: null,
    target_audience: "all",
    target_player_id: null,
    category: "state_transition",
    presentation_hints: {
      emotion: null,
      urgency: null,
      voice_hint: null,
      pause_before_ms: 0,
      lighting_hint: null,
    },
    event_type: type,
    payload: { run_id: "current-run", ...payload },
  });
  return { window, root, sent, told, state, lifecycle, event };
}

test("another player's lock does not redraw a phone that is still choosing", async () => {
  const phone = quiz("phone");
  try {
    const four = () =>
      [...phone.root.querySelectorAll("button")].find(
        (b) => b.getAttribute("aria-label") === "Four",
      )!;
    const pressed = four();

    // The lock arrives both ways: as an event and with the next poll.
    phone.lifecycle.handleEvent(
      phone.event("battle_of_wits_locked", { index: 0, locked: ["char-2"] }),
    );
    phone.lifecycle.update({
      ...phone.state,
      runtimeState: {
        stage: { ...question, locked: ["char-2", "char-3"] },
        player: { "char-1": { locked: false } },
      },
    });

    assert.equal(four(), pressed, "the same button element");
    assert.ok(pressed.isConnected);
    pressed.click();
    await new Promise<void>((resolve) => setImmediate(resolve));
    assert.deepEqual(phone.sent, [
      { action: "choice", question_index: 0, option_id: "four" },
    ]);
    // Locked: a clear tick and the words, and who is still awaited.
    assert.ok(phone.root.querySelector(".locked-in .locked-tick"));
    assert.match(phone.root.textContent, /Locked in Four/);
  } finally {
    phone.lifecycle.unmount();
    await phone.window.happyDOM.close();
  }
});

test("the TV shows who has locked and who is still awaited, never an answer", async () => {
  const tv = quiz("shared_display");
  try {
    // The hearts come first, then what the player is doing.
    const pills = () =>
      tv.told.scores.map((entry) => entry.note?.replace(/^♥+ /, ""));
    assert.deepEqual(pills(), ["Thinking", "Thinking", "Thinking"]);
    tv.lifecycle.handleEvent(
      tv.event("battle_of_wits_locked", {
        index: 0,
        locked: ["char-2", "char-3"],
      }),
    );
    assert.deepEqual(pills(), ["Thinking", "✓ Locked in", "✓ Locked in"]);
    assert.doesNotMatch(tv.root.textContent, /Correct answer/);
    assert.equal(tv.root.querySelectorAll("button").length, 0);

    // A poll that is behind the event does not take a lock away.
    tv.lifecycle.update({
      ...tv.state,
      runtimeState: { stage: { ...question, locked: ["char-2"] } },
    });
    assert.deepEqual(pills(), ["Thinking", "✓ Locked in", "✓ Locked in"]);

    // A lock for another question is ignored.
    tv.lifecycle.handleEvent(
      tv.event("battle_of_wits_locked", { index: 2, locked: ["char-1"] }),
    );
    assert.deepEqual(pills(), ["Thinking", "✓ Locked in", "✓ Locked in"]);
  } finally {
    tv.lifecycle.unmount();
    await tv.window.happyDOM.close();
  }
});
