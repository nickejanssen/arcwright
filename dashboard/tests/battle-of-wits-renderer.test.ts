import assert from "node:assert/strict";
import { resolve } from "node:path";
import test from "node:test";
import { Window as HappyWindow } from "happy-dom";
import { createServer, isFileLoadingAllowed, normalizePath } from "vite";

import renderer from "../../nightcap/mini_games/battle-of-wits/client/renderer.ts";
import definition from "../../nightcap/mini_games/battle-of-wits/definitions/0.1.0.json";
import type {
  MiniGameContext,
  MiniGameDefinition,
} from "../src/mini-game-kit/index.js";
import type {
  ContentEvent,
  MiniGameState,
} from "../src/mini-game-kit/wire-types.js";
import { gameReports } from "./helpers/game-reports.js";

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
};
const sorting = {
  ...question,
  index: 1,
  kind: "sort",
  prompt: "Put these in order",
  options: ["A", "C", "B", "D"].map((label) => ({
    id: label.toLowerCase(),
    label,
  })),
};

test("Vite allows the renderer but protects the private question file in either config", async () => {
  const dashboard = resolve(process.env.DASHBOARD_DIR ?? "dashboard");
  const packagePath = resolve(
    dashboard,
    "../nightcap/mini_games/battle-of-wits",
  );
  for (const extension of ["ts", "js"]) {
    const server = await createServer({
      root: dashboard,
      configFile: resolve(dashboard, `vite.config.${extension}`),
      server: { middlewareMode: true, hmr: false, watch: null },
    });
    try {
      const allowed = (path: string) =>
        isFileLoadingAllowed(server, normalizePath(resolve(packagePath, path)));
      assert.equal(allowed("client/renderer.ts"), true);
      assert.equal(allowed("definitions/0.1.0.json"), true);
      assert.equal(allowed("server/questions-0.1.0.json"), false);
      assert.equal(
        allowed("../../../engine/tests/test_battle_of_wits.py"),
        false,
      );
      assert.equal(
        allowed(
          "../../../engine/tests/__pycache__/test_battle_of_wits.cpython-311.pyc",
        ),
        false,
      );
    } finally {
      await server.close();
    }
  }
});

function mount(
  surface: MiniGameContext["surface"],
  runtimeState: Record<string, unknown>,
  overrides: Partial<MiniGameState> = {},
  submit?: MiniGameContext["submit"],
) {
  const window = new HappyWindow();
  const root = window.document.createElement("section");
  const sent: unknown[] = [];
  const state: MiniGameState = {
    runId: "current-run",
    gameId: "battle-of-wits",
    status: "active",
    deadlineAt: new Date(Date.now() + 12000).toISOString(),
    runtimeState,
    mySubmissions: [],
    playerNames: {
      "char-1": "River",
      "seat-1": "River",
      "seat-2": "Kit",
      "seat-3": "Pat",
    },
    ...overrides,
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
      return (
        submit?.(payload, submissionId) ?? {
          submissionId: "saved",
          isAccepted: true,
        }
      );
    },
    onEvent: () => () => {},
    reportPerf: () => {},
  });
  return {
    root,
    lifecycle,
    sent,
    state,
    button(label: string) {
      const found = [...root.querySelectorAll("button")].find(
        (item) =>
          item.textContent === label ||
          item.getAttribute("aria-label") === label,
      );
      assert.ok(found, `missing button: ${label}`);
      return found;
    },
    async close() {
      lifecycle.unmount();
      await window.happyDOM.close();
    },
  };
}

function stageEvent(stage: object, runId: string): ContentEvent {
  return {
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
    event_type: "battle_of_wits_stage",
    payload: {
      run_id: runId,
      stage,
      deadline_at: new Date(Date.now() + 5000).toISOString(),
    },
  };
}

test("only the helped phone disables answers and a rejoin restores its lock", async () => {
  const phone = mount("phone", {
    stage: question,
    player: { "char-1": { locked: false, disabled: ["one", "two"] } },
  });
  try {
    assert.equal(phone.button("One").disabled, true);
    assert.equal(phone.button("Four").disabled, false);
    phone.button("Four").click();
    await new Promise<void>((resolve) => setImmediate(resolve));
    assert.deepEqual(phone.sent, [
      { action: "choice", question_index: 0, option_id: "four" },
    ]);
    assert.match(phone.root.textContent, /Locked in/);
    phone.lifecycle.update({
      ...phone.state,
      runtimeState: { stage: question, player: { "char-1": { locked: true } } },
    });
    assert.match(phone.root.textContent, /Locked in/);
  } finally {
    await phone.close();
  }
});

test("keyboard-accessible sorting preserves the pre-placed card and submits the displayed order", async () => {
  const phone = mount("phone", {
    stage: sorting,
    player: { "char-1": { locked: false, pinned: { id: "a", position: 0 } } },
  });
  try {
    assert.equal(phone.button("Move A down").disabled, true);
    phone.button("Move B up").click();
    phone.button("Lock this order").click();
    await Promise.resolve();
    assert.deepEqual(phone.sent, [
      { action: "sort", question_index: 1, order: ["a", "b", "c", "d"] },
    ]);
  } finally {
    await phone.close();
  }
});

test("a lost reply retries the same answer and ID on an HTTP phone", async () => {
  const originalCrypto = Object.getOwnPropertyDescriptor(globalThis, "crypto");
  Object.defineProperty(globalThis, "crypto", {
    configurable: true,
    value: { getRandomValues: (bytes: Uint8Array) => bytes.fill(16) },
  });
  const ids: Array<string | undefined> = [];
  const phone = mount(
    "phone",
    {
      stage: question,
      player: { "char-1": { locked: false } },
    },
    {},
    async (_payload, id) => {
      ids.push(id);
      if (ids.length === 1) throw new TypeError("network response lost");
      return { submissionId: id ?? "missing", isAccepted: true };
    },
  );
  try {
    phone.button("Four").click();
    await new Promise<void>((resolve) => setImmediate(resolve));
    assert.equal(
      phone.root.querySelectorAll("button:not(.mgk-mute)").length,
      1,
    );
    phone.button("Retry answer").click();
    await new Promise<void>((resolve) => setImmediate(resolve));
    assert.ok(ids[0]);
    assert.deepEqual(ids, [ids[0], ids[0]]);
    assert.deepEqual(
      phone.sent,
      Array(2).fill({
        action: "choice",
        question_index: 0,
        option_id: "four",
      }),
    );
    assert.match(phone.root.textContent, /Locked in/);
  } finally {
    if (originalCrypto)
      Object.defineProperty(globalThis, "crypto", originalCrypto);
    await phone.close();
  }
});

test("TV ignores stale runs and shows correctness and ranking only at the current reveal", async () => {
  const display = mount("shared_display", { stage: question });
  const told = gameReports(display.root);
  const reveal = {
    ...question,
    phase: "reveal",
    answer: ["four"],
    correct: ["char-1"],
    scores: { "char-1": 4 },
    standing: [["char-1"]],
    lives: { "char-1": 2 },
  };
  try {
    display.lifecycle.handleEvent(stageEvent(reveal, "past-run"));
    assert.doesNotMatch(display.root.textContent, /Correct answer/);
    assert.equal(display.root.querySelectorAll("button").length, 0);
    display.lifecycle.handleEvent(stageEvent(reveal, "current-run"));
    // The answer is held for a beat, then lands.
    assert.equal(display.root.querySelector(".bow-right"), null);
    await new Promise((done) => setTimeout(done, 900));
    assert.equal(
      display.root.querySelector(".bow-right")?.textContent,
      "✓ Four",
    );
    assert.deepEqual(told.scores[0], {
      id: "char-1",
      score: 4,
      note: "♥♥ ✓ Right",
      // Alone in the standing: nobody to be ahead of.
      lead: false,
    });
    display.lifecycle.handleEvent(stageEvent(question, "current-run"));
    assert.ok(display.root.querySelector(".bow-right"), "still the reveal");
  } finally {
    await display.close();
  }
});

test("result hold reads the saved standing from last to first and pays no tied winner", async () => {
  const display = mount(
    "shared_display",
    {},
    {
      status: "completed",
      deadlineAt: null,
      resultHold: {
        phaseEntry: 3,
        standing: [["seat-1", "seat-2"], ["seat-3"]],
      },
    },
  );
  try {
    const text = display.root.textContent;
    assert.match(
      text,
      /2\. Pat.*1\. River, Kit.*A tie\. Nobody gets the sleuth/s,
    );
    assert.match(text, /Tap I'm ready on your phones/);
    assert.doesNotMatch(JSON.stringify(definition), /correct_order|answer_key/);
    const winnerIsHidden = () =>
      [...display.root.querySelectorAll("p")].find((line) =>
        line.textContent.startsWith("A tie."),
      )?.hidden;
    assert.equal(winnerIsHidden(), true);
    display.lifecycle.update({
      ...display.state,
      playerNames: { "seat-1": "River", "seat-2": "Kit", "seat-3": "Pat II" },
    });
    assert.equal(winnerIsHidden(), true);
    assert.match(display.root.textContent, /2\. Pat II/);
  } finally {
    await display.close();
  }
});

test("a phone shows its hearts, and a player with none answers from the van", async () => {
  const phone = mount("phone", {
    stage: { ...question, lives: { "char-1": 1 } },
    player: { "char-1": { locked: false } },
  });
  try {
    assert.match(phone.root.textContent, /You have 1 heart/);
    phone.lifecycle.update({
      ...phone.state,
      runtimeState: {
        stage: { ...question, index: 1, lives: { "char-1": 0 } },
        player: { "char-1": { locked: false, out: true } },
      },
    });
    assert.match(phone.root.textContent, /You're in the van\./);
    assert.match(phone.root.textContent, /Keep feeding us answers\./);
    assert.equal(phone.root.querySelectorAll("button.bow-answer").length, 4);
  } finally {
    await phone.close();
  }
});

test("the TV shows who is still in, their hearts and who just went out", async () => {
  const lives = { "seat-1": 2, "seat-2": 0 };
  const display = mount("shared_display", {
    stage: { ...question, lives },
  });
  const told = gameReports(display.root);
  display.lifecycle.update({
    ...display.state,
    runtimeState: { stage: { ...question, lives, locked: [] } },
  });
  try {
    const card = (id: string) => {
      const entry = told.scores.find((score) => score.id === id);
      return [entry?.score, entry?.note, entry?.lead];
    };
    assert.deepEqual(card("seat-1"), [0, "♥♥ Thinking", false]);
    assert.deepEqual(card("seat-2"), [0, "🎧 In the van", undefined]);
    display.lifecycle.handleEvent(
      stageEvent(
        {
          ...question,
          phase: "reveal",
          answer: ["four"],
          correct: ["seat-1"],
          scores: { "seat-1": 4, "seat-2": 0 },
          standing: [["seat-1"], ["seat-2"]],
          lives,
          out: ["seat-2"],
        },
        "current-run",
      ),
    );
    await new Promise((done) => setTimeout(done, 900));
    assert.deepEqual(card("seat-1"), [4, "♥♥ ✓ Right", true]);
    assert.deepEqual(card("seat-2"), [0, "🎧 To the van", undefined]);
  } finally {
    await display.close();
  }
});

test("a quiz that separated nobody names no winner, on the TV and the phones", async () => {
  for (const surface of ["shared_display", "phone"] as const) {
    const display = mount(
      surface,
      {},
      {
        status: "completed",
        deadlineAt: null,
        resultHold: { phaseEntry: 4, standing: [["seat-1", "seat-2"]] },
      },
    );
    try {
      const text = display.root.textContent;
      assert.match(text, /A tie\. Nobody gets the sleuth/);
      assert.doesNotMatch(text, /Winners?:/);
    } finally {
      await display.close();
    }
  }
});

function heard(root: unknown) {
  const cues: string[] = [];
  const lines: string[] = [];
  const at = root as EventTarget;
  at.addEventListener("mini-game-cue", (event) =>
    cues.push((event as CustomEvent<string>).detail),
  );
  at.addEventListener("mini-game-say", (event) =>
    lines.push((event as CustomEvent<string>).detail),
  );
  return { cues, lines };
}

const lives = { "seat-1": 2, "seat-2": 2 };
const timed = { ...question, index: 1, lives, answer_seconds: 15 };
const inMs = (ms: number) => new Date(Date.now() + ms).toISOString();
const wait = (ms: number) => new Promise((done) => setTimeout(done, ms));

test("the TV sounds each moment of a question once, with a line from the host", async () => {
  const tv = mount("shared_display", {});
  const { cues, lines } = heard(tv.root);
  const show = (stage: object, left: number) =>
    tv.lifecycle.update({
      ...tv.state,
      runtimeState: { stage },
      deadlineAt: inMs(left),
    });
  try {
    // Three seconds to go before answers open: the question is not yet shown.
    show(timed, 17_900);
    assert.deepEqual(cues, ["tick"]);
    assert.doesNotMatch(tv.root.textContent, /How many\?/);
    assert.equal(tv.root.querySelector(".bow-digit")?.textContent, "3");
    await wait(3000);
    assert.deepEqual(cues, ["tick", "tick", "tick", "question"]);
    assert.match(tv.root.textContent, /How many\?/);

    cues.length = 0;
    show({ ...timed, locked: ["seat-1"] }, 4_500);
    assert.deepEqual(cues, ["lock", "urgent"]);

    cues.length = 0;
    const reveal = {
      ...timed,
      phase: "reveal",
      answer: ["four"],
      correct: ["seat-1"],
      locked: ["seat-1"],
      standing: [["seat-1"], ["seat-2"]],
      lost: ["seat-2"],
    };
    show(reveal, 7_000);
    show(reveal, 7_000);
    await wait(900);
    assert.deepEqual(cues, ["reveal", "right"]);
    // What the answer cost is heard after the verdict, and once.
    show(reveal, 6_000);
    await wait(750);
    assert.deepEqual(cues, ["reveal", "right", "heart"]);
    // Any of the host's lines for this moment: none is said twice a session.
    assert.match(lines.at(-1) ?? "", /River/);
  } finally {
    await tv.close();
  }
});

test("the race shows who is ahead and hurries the last seconds", async () => {
  const tv = mount("shared_display", {});
  const stage = {
    ...timed,
    lives: { "seat-1": 2, "seat-2": 2 },
    scores: { "seat-1": 0, "seat-2": 4 },
    standing: [["seat-2"], ["seat-1"]],
    locked: ["seat-2"],
  };
  const told = gameReports(tv.root);
  try {
    tv.lifecycle.update({
      ...tv.state,
      runtimeState: { stage },
      deadlineAt: inMs(4_500),
    });
    assert.deepEqual(told.scores, [
      { id: "seat-1", score: 0, note: "♥♥ Hurry!", lead: false },
      { id: "seat-2", score: 4, note: "♥♥ ✓ Locked in", lead: true },
    ]);
    assert.equal(told.clock, "0:05");
    assert.equal(told.hurry, true);
    assert.ok(tv.root.querySelector(".bow.bow-urgent .bow-fuse"));
    // Time is up, so nobody is hurried while the answer is held back.
    tv.lifecycle.update({
      ...tv.state,
      runtimeState: { stage: { ...stage, phase: "reveal" } },
      deadlineAt: inMs(4_500),
    });
    assert.equal(told.scores[0]?.note, "♥♥ Thinking");
  } finally {
    await tv.close();
  }
});

test("a pause during the countdown resumes the countdown", async () => {
  const tv = mount("shared_display", {});
  const show = (status: string, left: number) =>
    tv.lifecycle.update({
      ...tv.state,
      status: status as "active",
      runtimeState: { stage: timed },
      deadlineAt: inMs(left),
    });
  const digit = () => tv.root.querySelector(".bow-digit")?.textContent;
  try {
    show("active", 17_000);
    assert.equal(digit(), "2");
    show("paused", 17_000);
    assert.equal(digit(), "2");
    // The resume moves the deadline on, so the count picks up where it was.
    show("active", 17_000);
    assert.equal(digit(), "2");
    assert.doesNotMatch(tv.root.textContent, /How many\?/);
  } finally {
    await tv.close();
  }
});

test("a phone's verdict is the engine's, also after a reload", () => {
  const reveal = {
    ...timed,
    phase: "reveal",
    kind: "sort",
    answer: ["four"],
    correct: [],
    lives: { "char-1": 1, "seat-2": 1 },
  };
  for (const [fields, word] of [
    [
      { locked: ["char-1"], half: ["char-1"], lost: [] },
      "Half right. Heart kept.",
    ],
    [{ locked: ["char-1"], half: [], lost: [] }, "Wrong. Nobody pays."],
    [{ locked: [], half: [], lost: [] }, "No answer. Nobody pays."],
    [{ locked: ["char-1"], half: [], lost: ["char-1"] }, "Wrong."],
    [{ locked: [], half: [], lost: ["char-1"] }, "No answer."],
  ] as const) {
    // A fresh screen, as after a reload, knows nothing from before the reveal.
    const phone = mount("phone", {});
    phone.lifecycle.update({
      ...phone.state,
      runtimeState: {
        stage: { ...reveal, ...fields },
        player: { "char-1": { locked: false } },
      },
      deadlineAt: inMs(7_000),
    });
    assert.equal(phone.root.querySelector(".bow-flash")?.textContent, word);
    void phone.close();
  }
});

test("the host says no line twice in a session", async () => {
  const tv = mount("shared_display", {});
  const { lines } = heard(tv.root);
  try {
    for (const index of [0, 1, 2]) {
      tv.lifecycle.update({
        ...tv.state,
        runtimeState: {
          stage: {
            ...timed,
            index,
            phase: "reveal",
            answer: ["four"],
            correct: [],
            lives: { "seat-1": 2 - Math.min(index, 1), "seat-2": 2 },
          },
        },
        deadlineAt: inMs(7_000),
      });
      await wait(900);
    }
    const said = lines.filter(Boolean);
    // Earlier tests in this session may have used a line up; none comes back.
    assert.ok(said.length >= 2);
    assert.equal(new Set(said).size, said.length);
  } finally {
    await tv.close();
  }
});

test("a phone waits out the countdown, then flashes its verdict", async () => {
  const phone = mount("phone", {});
  const { cues } = heard(phone.root);
  const mine = { "char-1": 2, "seat-2": 2 };
  const stage = { ...timed, lives: mine };
  const show = (next: object, left: number) =>
    phone.lifecycle.update({
      ...phone.state,
      runtimeState: {
        stage: next,
        player: { "char-1": { locked: false } },
      },
      deadlineAt: inMs(left),
    });
  const answers = () => phone.root.querySelectorAll("button.bow-answer").length;
  try {
    show(stage, 17_000);
    assert.equal(answers(), 0);
    show(stage, 14_000);
    assert.equal(answers(), 4);
    for (const [correct, word] of [
      [["char-1"], "Right!"],
      [[], "Wrong."],
    ] as const) {
      const index = correct.length ? 1 : 2;
      show({ ...stage, index }, 14_000);
      show(
        {
          ...stage,
          index,
          phase: "reveal",
          answer: ["four"],
          correct,
          locked: ["char-1"],
        },
        7_000,
      );
      assert.equal(
        phone.root.querySelector(".bow-flash")?.textContent,
        word,
        "at the reveal",
      );
    }
    // Only the TV is the speaker.
    assert.deepEqual(cues, []);
  } finally {
    await phone.close();
  }
});
