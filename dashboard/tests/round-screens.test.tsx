// Screens 4 to 9 (AW-332, pull request A) from fixture data: the key words
// show, each screen is chosen by the phase table, and the round route the feed
// reads is the room view. Screens 10 to 12 have fixture coverage in their own
// tests.

import assert from "node:assert/strict";
import test, { mock } from "node:test";

import { act, createElement } from "react";
import { fetchRound, type RoundState } from "../src/api/round.js";
import { TvView } from "../src/screens/DisplayScreen.js";
import EyesUpPhone from "../src/screens/round/EyesUpPhone.js";
import InvestigatePhone, {
  clearHeldFinding,
} from "../src/screens/round/InvestigatePhone.js";
import StoryTv from "../src/screens/round/StoryTv.js";
import TimedResponsePanel from "../src/screens/round/TimedResponsePanel.js";
import ThinkingTv from "../src/screens/round/ThinkingTv.js";
import {
  LINE_MAX_CHARS,
  dwellMs,
  paginate,
  splitLong,
} from "../src/screens/round/pages.js";
import { scheduleLines } from "../src/screens/round/staging.js";
import { PhoneView } from "../src/screens/WaitingScreen.js";
import { DEFAULT_SLOTS, resolveScreen } from "../src/shell/phaseScreens.js";
import { DEFAULT_SETTINGS } from "../src/shell/settings.js";
import { finishUndo, gameButtons, mount, settle } from "./helpers/dom.js";
import {
  ME,
  fakeEngine,
  lobby,
  round,
  withFetch,
} from "./helpers/round-fixtures.js";

const getToken = async () => "player-sign-in";
const seat = { participantId: ME, displayName: "Jordan" };

test("later round cards display the latest shared findings and the remaining count", async () => {
  const original = globalThis.fetch;
  globalThis.fetch = (async (input: RequestInfo | URL) =>
    String(input).endsWith("/case-brief")
      ? Response.json({
          shared: ["Recent find", "Another find", "Third find"],
          shared_count: 7,
        })
      : new Response("", { status: 404 })) as typeof fetch;
  const page = await mount(
    createElement(
      StoryTv,
      slotProps({
        round: round({
          phase: "scene",
          beatName: "Round 2",
          secondsLeft: 8,
          phaseEntry: 41,
        }),
      }),
    ),
  );
  try {
    assert.ok(page.text().includes("Latest on the table"));
    assert.ok(page.text().includes("Recent find"));
    assert.ok(page.text().includes("+4 more in Brief"));
  } finally {
    await page.unmount();
    globalThis.fetch = original;
  }
});

test("a delayed purchase survives a reload and a lost reply without charging twice", async () => {
  const engine = fakeEngine({ budget: 4 });
  const phone = () =>
    createElement(InvestigatePhone, {
      ...slotProps({ round: round({ phase: "choices", phaseEntry: 23 }) }),
      sessionId: "undo-reconnect-fixture",
    });
  await withFetch(engine, async () => {
    const originalNow = Date.now;
    let now = 20_000;
    Date.now = () => now;
    mock.timers.enable({ apis: ["setTimeout"] });
    let page = await mount(phone());
    try {
      await page.clickContaining("Search the desk");
      now += 1500;
      await act(async () => {
        mock.timers.tick(1500);
      });
      await page.unmount();
      page = await mount(phone());
      assert.ok(page.text().includes("Sleuthing…"));
      now += 1499;
      await act(async () => {
        mock.timers.tick(1499);
      });
      assert.equal(engine.effects.length, 0);
      engine.dropAnswerOnce = true;
      now += 1;
      await act(async () => {
        mock.timers.tick(1);
      });
      await settle();
      assert.equal(engine.effects.length, 1);
      assert.equal(engine.budget, 3);
      await page.unmount();
      page = await mount(phone());
      await act(async () => {
        mock.timers.tick(1);
      });
      await settle();
      const sends = engine.calls.filter((call) =>
        call.path.endsWith("/me/choices"),
      );
      assert.equal(sends.length, 2);
      assert.equal(sends[0].body?.choice_id, sends[1].body?.choice_id);
      assert.equal(engine.effects.length, 1);
      assert.equal(engine.budget, 3);
      assert.ok(
        page.text().includes("A torn page is wedged behind the drawer."),
      );
    } finally {
      await page.unmount();
      clearHeldFinding();
      mock.timers.reset();
      Date.now = originalNow;
    }
  });
});

for (const [secondsLeft, delay] of [
  [4, 3000],
  [2, 1000],
  [0.5, 0],
]) {
  test(`an investigation tapped with ${secondsLeft}s left is sent before the deadline`, async () => {
    const engine = fakeEngine({ budget: 4 });
    const originalNow = Date.now;
    let now = 20_000;
    Date.now = () => now;
    mock.timers.enable({ apis: ["setTimeout"] });
    await withFetch(engine, async () => {
      const page = await mount(
        createElement(InvestigatePhone, {
          ...slotProps({
            round: round({ phase: "choices", phaseEntry: 11, secondsLeft }),
          }),
          sessionId: `late-choice-${secondsLeft}`,
        }),
      );
      try {
        await page.clickContaining("Search the desk");
        if (delay > 0) {
          now += delay - 1;
          await act(async () => {
            mock.timers.tick(delay - 1);
          });
          assert.equal(engine.effects.length, 0);
          now += 1;
          await act(async () => {
            mock.timers.tick(1);
          });
        }
        await settle();
        assert.equal(engine.effects.length, 1);
        assert.equal(engine.budget, 3);
        assert.ok(now < 20_000 + secondsLeft * 1000);
      } finally {
        await page.unmount();
        clearHeldFinding();
        mock.timers.reset();
        Date.now = originalNow;
      }
    });
  });
}

test("a delayed browser timer never sends a new investigation after the deadline", async () => {
  const engine = fakeEngine({ budget: 4 });
  const originalNow = Date.now;
  let now = 20_000;
  Date.now = () => now;
  mock.timers.enable({ apis: ["setTimeout"] });
  await withFetch(engine, async () => {
    const page = await mount(
      createElement(InvestigatePhone, {
        ...slotProps({
          round: round({ phase: "choices", phaseEntry: 11, secondsLeft: 2 }),
        }),
        sessionId: "late-browser-timer",
      }),
    );
    try {
      await page.clickContaining("Search the desk");
      now += 2500;
      await act(async () => {
        mock.timers.tick(1000);
      });
      await settle();
      assert.equal(
        engine.calls.filter((c) => c.path.endsWith("/me/choices")).length,
        0,
      );
      assert.equal(engine.budget, 4);
    } finally {
      await page.unmount();
      mock.timers.reset();
      Date.now = originalNow;
    }
  });
});

test("a lost final search response directs the player to saved findings without a late retry", async () => {
  const engine = fakeEngine({ budget: 4 });
  engine.dropAnswerOnce = true;
  const originalNow = Date.now;
  let now = 20_000;
  Date.now = () => now;
  await withFetch(engine, async () => {
    const page = await mount(
      createElement(InvestigatePhone, {
        ...slotProps({
          round: round({ phase: "choices", phaseEntry: 11, secondsLeft: 0.5 }),
        }),
        sessionId: "late-lost-reply",
      }),
    );
    try {
      await page.clickContaining("Search the desk");
      await settle();
      assert.equal(engine.effects.length, 1);
      assert.equal(engine.budget, 3);
      now += 600;
      await page.click("Retry");
      assert.equal(
        engine.calls.filter((c) => c.path.endsWith("/me/choices")).length,
        1,
      );
      assert.ok(
        page.text().includes("Check your notebook for any saved findings."),
      );
      assert.ok(!page.buttons().some((b) => b.textContent?.trim() === "Retry"));
    } finally {
      await page.unmount();
      Date.now = originalNow;
    }
  });
});

test("a new detective has three tabs, no dismissals, and Undo cancels before any choice request", async () => {
  const engine = fakeEngine({ budget: 4 });
  await withFetch(engine, async () => {
    const page = await mount(
      createElement(
        InvestigatePhone,
        slotProps({ round: round({ phase: "choices", phaseEntry: 22 }) }),
      ),
    );
    mock.timers.enable({ apis: ["setTimeout"] });
    try {
      assert.deepEqual(
        [...page.container.querySelectorAll('[role="tab"]')].map(
          (tab) => tab.textContent,
        ),
        ["Map", "Brief", "Notebook"],
      );
      assert.equal(page.container.querySelector(".rd-help"), null);
      await page.click("Brief");
      assert.equal(page.container.querySelector(".rd-help"), null);
      await page.click("Notebook");
      assert.equal(page.container.querySelector(".rd-help"), null);
      await page.click("Map");
      await page.clickContaining("Search the desk");
      await act(async () => {
        mock.timers.tick(2999);
      });
      assert.equal(engine.effects.length, 0);
      assert.equal(engine.budget, 4);
      assert.ok(
        !page.text().includes("A torn page is wedged behind the drawer."),
      );
      await page.click("Undo");
      await act(async () => {
        mock.timers.tick(1);
      });
      assert.equal(engine.effects.length, 0);
      await page.clickContaining("Search the desk");
      await act(async () => {
        mock.timers.tick(3000);
      });
      await settle();
      assert.equal(engine.effects.length, 1);
      assert.equal(engine.budget, 3);
      assert.equal(
        engine.calls.find((call) => call.path.endsWith("/me/choices"))?.body
          ?.phase_entry,
        22,
      );
      assert.ok(
        page.text().includes("A torn page is wedged behind the drawer."),
      );
    } finally {
      await page.unmount();
      clearHeldFinding();
      mock.timers.reset();
    }
  });
});

test("the practice phone sends its authored hunch and displays the saved response", async () => {
  const original = globalThis.fetch;
  const descriptor = Object.getOwnPropertyDescriptor(
    globalThis.crypto,
    "randomUUID",
  );
  Object.defineProperty(globalThis.crypto, "randomUUID", {
    value: undefined,
    configurable: true,
  });
  const sent: Array<Record<string, unknown>> = [];
  const view = (selected: string | null) => ({
    responses: [
      {
        id: "hunch",
        label: "Your first hunch",
        options: { yes: "Suspicious", no: "Not them" },
        selected,
        count: selected ? 1 : 0,
        cost: 0,
        open: !selected,
      },
    ],
    findings: [],
    balance: 2,
  });
  let selected: string | null = null;
  globalThis.fetch = (async (_input, init) => {
    if (init?.method === "POST") {
      const body = JSON.parse(String(init.body));
      sent.push(body);
      selected = body.option;
    }
    return new Response(JSON.stringify(view(selected)), { status: 200 });
  }) as typeof fetch;
  try {
    const page = await mount(
      createElement(TimedResponsePanel, {
        sessionId: "fixture",
        phaseEntry: 3,
        getToken,
      }),
    );
    await settle();
    await page.click("Suspicious");
    assert.equal(sent[0].phase_entry, 3);
    assert.equal(sent[0].option, "yes");
    assert.match(String(sent[0].request_id), /^[0-9a-f-]{36}$/);
    assert.equal(page.button("Suspicious").disabled, true);
    assert.ok(page.text().includes("Recorded"));
    await page.unmount();
    const reload = await mount(
      createElement(TimedResponsePanel, {
        sessionId: "fixture",
        phaseEntry: 3,
        getToken,
      }),
    );
    await settle();
    assert.equal(reload.button("Suspicious").disabled, true);
    assert.ok(reload.text().includes("Recorded"));
    await reload.unmount();
  } finally {
    globalThis.fetch = original;
    if (descriptor)
      Object.defineProperty(globalThis.crypto, "randomUUID", descriptor);
    else Reflect.deleteProperty(globalThis.crypto, "randomUUID");
  }
});

function slotProps(over: Record<string, unknown> = {}) {
  return {
    sessionId: "game-uuid-1111",
    lobby: lobby(),
    round: round(),
    seat,
    getToken,
    ...over,
  };
}

function reduceMotion(on: boolean) {
  document.documentElement.setAttribute(
    "data-reduce-motion",
    on ? "always" : "system",
  );
}

test("the round read is the room view, with the phase entry and who is ready", async () => {
  const seen: string[] = [];
  const answer =
    (body: unknown, status = 200) =>
    async (input: RequestInfo | URL) => {
      seen.push(String(input));
      return new Response(JSON.stringify(body), { status });
    };

  const state = await fetchRound(
    "g1",
    answer({
      session_status: "active",
      round_title: "The Study",
      phase: "choices",
      phase_entry: 9,
      seconds_left: 61.5,
      paused: false,
      lines: [],
      players: [
        {
          participant_id: "p1",
          display_name: "Jordan",
          ready: true,
          locked: false,
        },
        {
          participant_id: "p2",
          display_name: null,
          ready: false,
          locked: false,
        },
      ],
      ready_count: 1,
      player_count: 2,
      over: false,
    }) as typeof fetch,
  );
  assert.deepEqual(seen, ["/v1/sessions/g1/room"]);
  assert.equal(state?.beatName, "The Study");
  assert.equal(state?.phase, "choices");
  assert.equal(state?.phaseEntry, 9);
  assert.equal(state?.status, "running");
  assert.equal(state?.secondsLeft, 61.5);
  assert.deepEqual(
    state?.players.map((p) => [p.participantId, p.name, p.ready]),
    [
      ["p1", "Jordan", true],
      ["p2", null, false],
    ],
  );

  const paused = await fetchRound(
    "g1",
    answer({
      session_status: "active",
      paused: true,
      players: [],
      over: false,
    }) as typeof fetch,
  );
  assert.equal(paused?.status, "paused");
  const over = await fetchRound(
    "g1",
    answer({
      session_status: "completed",
      paused: false,
      players: [],
      over: true,
    }) as typeof fetch,
  );
  assert.equal(over?.status, "ended");
  const none = await fetchRound("g1", answer({}, 404) as typeof fetch);
  assert.equal(none, null);
});

test("the phase table names the story, thinking time, eyes up and investigate screens", () => {
  const l = lobby();
  for (const phase of ["scene", "bridge", "choices"]) {
    const r = round({ phase });
    assert.equal(
      resolveScreen("tv", l, r, DEFAULT_SLOTS).kind,
      "phase",
      `tv ${phase}`,
    );
    assert.equal(
      resolveScreen("phone", l, r, DEFAULT_SLOTS).kind,
      "phase",
      `phone ${phase}`,
    );
  }
  const scene = round({ phase: "scene" });
  const choices = round({ phase: "choices" });
  const tvScene = resolveScreen("tv", l, scene, DEFAULT_SLOTS);
  const tvBridge = resolveScreen(
    "tv",
    l,
    round({ phase: "bridge" }),
    DEFAULT_SLOTS,
  );
  assert.ok(tvScene.kind === "phase" && tvBridge.kind === "phase");
  assert.equal(tvScene.kind === "phase" && tvScene.Slot, StoryTv);
  assert.equal(tvBridge.kind === "phase" && tvBridge.Slot, StoryTv);
  const phoneScene = resolveScreen("phone", l, scene, DEFAULT_SLOTS);
  const tvChoices = resolveScreen("tv", l, choices, DEFAULT_SLOTS);
  const phoneChoices = resolveScreen("phone", l, choices, DEFAULT_SLOTS);
  assert.equal(phoneScene.kind === "phase" && phoneScene.Slot, EyesUpPhone);
  assert.equal(tvChoices.kind === "phase" && tvChoices.Slot, ThinkingTv);
  assert.equal(
    phoneChoices.kind === "phase" && phoneChoices.Slot,
    InvestigatePhone,
  );

  // Last Call is supplied by the endgame screen table.
  for (const phase of ["commit"]) {
    const r = round({ phase });
    assert.equal(resolveScreen("tv", l, r, DEFAULT_SLOTS).kind, "phase", phase);
    assert.equal(
      resolveScreen("phone", l, r, DEFAULT_SLOTS).kind,
      "phase",
      phase,
    );
  }
  const miniGame = round({ phase: "mini_game" });
  const tvMiniGame = resolveScreen("tv", l, miniGame, DEFAULT_SLOTS);
  const phoneMiniGame = resolveScreen("phone", l, miniGame, DEFAULT_SLOTS);
  assert.ok(tvMiniGame.kind === "phase");
  assert.ok(phoneMiniGame.kind === "phase");
  assert.equal(tvMiniGame.Slot.name, "MiniGameTv");
  assert.equal(phoneMiniGame.Slot.name, "MiniGamePhone");
});

test("screen 4, the TV story: title, speaker and line, clock, and who is ready by word and mark", async () => {
  reduceMotion(true);
  const lines = [
    {
      text: "Welcome to the house.",
      speaker: "Host",
      hints: { pause_before_ms: 0 },
    },
    {
      text: "Nobody leaves tonight.",
      speaker: null,
      hints: { pause_before_ms: 3000 },
    },
  ];
  const page = await mount(
    createElement(StoryTv, {
      sessionId: "g",
      lobby: lobby(),
      round: round({ lines }),
    }),
  );
  const text = page.text();
  assert.ok(text.includes("A Quiet Evening"));
  assert.ok(text.includes("Host:"), "the speaker's name before a spoken line");
  assert.ok(text.includes("Welcome to the house."));
  assert.ok(
    text.includes("Nobody leaves tonight."),
    "reduced motion shows every line at once",
  );
  assert.ok(text.includes("1:42"), "the clock is the route's seconds");
  assert.ok(text.includes("Tap I'm ready:"));
  assert.ok(
    /Avery\s*ready/.test(text.replace(/[^\w\s]/g, "")),
    "a ready player has the word ready",
  );
  assert.ok(
    text.includes("not yet"),
    "a player not ready has the words not yet",
  );
  assert.ok(text.includes("Guest"), "an unnamed player is not shown as an ID");
  assert.equal(gameButtons(page).length, 0, "the TV has no game controls");
  await page.unmount();
  reduceMotion(false);
});

test("screen 4 shows the first line at once and holds the next until its authored pause (floor 2 s)", async () => {
  reduceMotion(false);
  const lines = [
    { text: "First line.", speaker: null, hints: { pause_before_ms: 0 } },
    { text: "Second line.", speaker: null, hints: { pause_before_ms: 500 } },
  ];
  const page = await mount(
    createElement(StoryTv, {
      sessionId: "g",
      lobby: lobby(),
      round: round({ lines }),
    }),
  );
  assert.ok(page.text().includes("First line."));
  assert.ok(!page.text().includes("Second line."), "the second line waits");
  await page.unmount();

  assert.deepEqual(
    scheduleLines(
      [
        { text: "a", speaker: null, pauseBeforeMs: 0 },
        { text: "b", speaker: null, pauseBeforeMs: 500 },
        { text: "c", speaker: null, pauseBeforeMs: 4000 },
      ],
      2000,
    ),
    [0, 2000, 6000],
    "authored pause, with a floor between lines",
  );
});

test("eyes up points to no Brief when the case starts a player with nothing", async () => {
  const engine = fakeEngine({ holdings: [] });
  await withFetch(engine, async () => {
    const page = await mount(createElement(EyesUpPhone, slotProps()));
    assert.ok(page.text().includes("Eyes on the TV."));
    assert.ok(!page.text().includes("Open the Notebook to reread your brief."));
    await page.unmount();
  });
});

test("screen 5, phone eyes up: name, round, clock, ready button, and the opening left to the Notebook", async () => {
  const engine = fakeEngine();
  await withFetch(engine, async () => {
    const page = await mount(createElement(EyesUpPhone, slotProps()));
    const text = page.text();
    assert.ok(text.includes("Jordan"));
    assert.ok(text.includes("A Quiet Evening"));
    assert.ok(text.includes("1:42"));
    assert.ok(text.includes("Eyes on the TV."));
    // One home for what a player starts with: the Notebook's Brief (AW-406).
    assert.ok(text.includes("Open the Notebook to reread your brief."));
    assert.ok(!text.includes("Who you are"));
    assert.ok(!text.includes("You are the host's old friend"));
    assert.ok(
      text.includes("Now") && text.includes("Notebook"),
      "the two tabs",
    );

    await page.click("I'm ready");
    const ready = engine.calls.find((c) => c.path.endsWith("/me/ready"));
    assert.equal(
      ready?.body?.phase_entry,
      7,
      "ready names the phase entry the room view gave",
    );
    assert.equal(ready?.authorization, "Bearer player-sign-in");
    assert.ok(page.text().includes("You're ready."));
    assert.ok(
      !page.buttons().some((b) => b.textContent?.trim() === "I'm ready"),
      "the button is replaced",
    );
    await page.unmount();
  });
});

test("screen 5: a player the room view shows as ready keeps that after a reload, and a moved-on phase is not marked", async () => {
  const engine = fakeEngine();
  await withFetch(engine, async () => {
    const already = round({
      players: [{ participantId: ME, name: "Jordan", ready: true }],
    });
    const page = await mount(
      createElement(EyesUpPhone, slotProps({ round: already })),
    );
    assert.ok(page.text().includes("You're ready."));
    await page.unmount();

    engine.entryNow = 8; // the round moved on since this phone looked
    const stale = await mount(createElement(EyesUpPhone, slotProps()));
    await stale.click("I'm ready");
    assert.ok(
      !stale.text().includes("You're ready."),
      "the engine changed nothing, so the phone does not claim ready",
    );
    await stale.unmount();
  });
});

test("screen 5: when the engine refuses ready the phone says so in the approved words", async () => {
  const failing = (async () =>
    new Response("{}", { status: 409 })) as typeof fetch;
  const globals = globalThis as Record<string, unknown>;
  const real = globals.fetch;
  globals.fetch = failing;
  try {
    const page = await mount(createElement(EyesUpPhone, slotProps()));
    await page.click("I'm ready");
    assert.ok(page.text().includes("That did not work. Try again."));
    await page.unmount();
  } finally {
    globals.fetch = real;
  }
});

test("screen 6, the TV thinking time: title, line, clock and ready list", async () => {
  const page = await mount(
    createElement(ThinkingTv, {
      sessionId: "g",
      lobby: lobby(),
      round: round({ phase: "choices" }),
    }),
  );
  const text = page.text();
  assert.ok(text.includes("A Quiet Evening"));
  assert.ok(text.includes("Sleuth on your phones."));
  assert.ok(text.includes("1:42"));
  assert.ok(text.includes("Tap I'm ready:"));
  assert.ok(text.includes("Avery") && text.includes("Jordan"));
  await page.unmount();
});

test("screens 7 and 8, the investigate menu and a finding", async () => {
  const engine = fakeEngine();
  await withFetch(engine, async () => {
    const page = await mount(
      createElement(
        InvestigatePhone,
        slotProps({ round: round({ phase: "choices" }) }),
      ),
    );
    const text = page.text();
    assert.ok(text.includes("Sleuth where?"));
    assert.ok(text.includes("4 sleuths left"));
    for (const word of [
      "The Butler",
      "Ask about the evening",
      "The Study",
      "Search the desk",
      "The Ledger",
    ]) {
      assert.ok(text.includes(word), word);
    }
    assert.ok(
      text.includes("Person") &&
        text.includes("Place") &&
        text.includes("Record"),
    );
    assert.ok(text.includes("costs 1 sleuth"), "the price is on the option");
    assert.ok(text.includes("done, free to reread"), "a taken option says so");
    assert.ok(text.includes("Choose a priced action."));
    assert.ok(
      page.buttons().some((b) => b.textContent?.trim() === "I'm ready"),
    );

    // A new item confirms with the route's numbers, then shows the finding.
    await page.clickContaining("Search the desk");
    assert.ok(page.text().includes("Sleuthing…"));
    await page.click("Undo");
    assert.ok(
      page.text().includes("Sleuth where?"),
      "Undo goes back to the list",
    );
    await page.clickContaining("Search the desk");
    await finishUndo();
    assert.ok(page.text().includes("A torn page is wedged behind the drawer."));
    assert.ok(page.text().includes("Saved to your notebook."));
    assert.ok(
      page.text().includes("The Study"),
      "the subject label heads the finding",
    );
    await page.click("Back to the list");
    assert.ok(page.text().includes("Sleuth where?"));
    await page.unmount();
  });
});

test("screen 7: a closed menu and a refused choice use the approved sentences", async () => {
  const engine = fakeEngine();
  engine.open = false;
  await withFetch(engine, async () => {
    const closed = await mount(
      createElement(
        InvestigatePhone,
        slotProps({ round: round({ phase: "choices" }) }),
      ),
    );
    assert.ok(closed.text().includes("Time's up. It's in your notebook."));
    assert.ok(!closed.text().includes("Sleuth where?"));
    await closed.unmount();

    engine.open = true;
    engine.refuseNextChoice = true;
    const page = await mount(
      createElement(
        InvestigatePhone,
        slotProps({ round: round({ phase: "choices" }) }),
      ),
    );
    await page.clickContaining("Search the desk");
    await finishUndo();
    assert.ok(page.text().includes("That did not work. Try again."));
    await page.unmount();
  });
});

test("the phone page hands the slot its seat and sign-in, and the TV page hands it none", async () => {
  const engine = fakeEngine();
  await withFetch(engine, async () => {
    const noop = async () => undefined;
    const phone = await mount(
      createElement(PhoneView, {
        sessionId: "game-uuid-1111",
        displayName: "Jordan",
        participantId: ME,
        getToken,
        joinCode: "K7QP",
        joinUrl: "https://app.test/join?code=K7QP",
        feed: {
          lobby: lobby(),
          round: round({ phase: "scene" }),
          unreachable: false,
          gone: false,
        },
        role: "player",
        controls: {
          start: noop,
          pause: noop,
          resume: noop,
          moveOn: noop,
          nextPage: noop,
          end: noop,
          resolveMiniGame: noop,
          cancelMiniGame: noop,
        },
        settings: DEFAULT_SETTINGS,
        onSettingsChange: () => undefined,
      }),
    );
    assert.ok(phone.text().includes("Eyes on the TV."));
    assert.ok(phone.text().includes("Jordan"));
    await phone.click("I'm ready");
    assert.equal(engine.readyEntries.length, 1);
    await phone.unmount();

    const calls = engine.calls.length;
    const tv = await mount(
      createElement(TvView, {
        sessionId: "game-uuid-1111",
        feed: {
          lobby: lobby(),
          round: round({ phase: "choices" }),
          unreachable: false,
          gone: false,
        },
        joinBaseUrl: "https://app.test",
      }),
    );
    assert.ok(tv.text().includes("Sleuth on your phones."));
    assert.equal(engine.calls.length, calls, "the TV called no route");
    await tv.unmount();
  });
});

test("a finding on screen when thinking time ends stays, with the time's-up words, on the next eyes-up screen", async () => {
  const engine = fakeEngine();
  await withFetch(engine, async () => {
    const investigate = await mount(
      createElement(
        InvestigatePhone,
        slotProps({ round: round({ phase: "choices" }) }),
      ),
    );
    await investigate.clickContaining("Search the desk");
    await finishUndo();
    assert.ok(
      investigate.text().includes("A torn page is wedged behind the drawer."),
    );
    // The phase ends: the phone's screen is replaced by the next phase's.
    await investigate.unmount();

    const eyes = await mount(createElement(EyesUpPhone, slotProps()));
    assert.ok(eyes.text().includes("A torn page is wedged behind the drawer."));
    assert.ok(eyes.text().includes("Time's up. It's in your notebook."));
    await eyes.click("OK");
    assert.ok(eyes.text().includes("Eyes on the TV."));
    assert.ok(!eyes.text().includes("A torn page"));
    await eyes.unmount();

    // It is shown once: a later eyes-up screen starts clean.
    const later = await mount(createElement(EyesUpPhone, slotProps()));
    assert.ok(!later.text().includes("A torn page"));
    await later.unmount();
  });
});

test("a long story is paged in whole lines", () => {
  const rows = (...heights: number[]) => {
    let top = 0;
    return heights.map((height) => {
      const row = { top, bottom: top + height };
      top += height + 10;
      return row;
    });
  };
  assert.deepEqual(paginate(rows(100, 100, 100), 400), [0], "all of it fits");
  assert.deepEqual(paginate(rows(100, 100, 100), 210), [0, 2]);
  assert.deepEqual(paginate(rows(300, 100, 100), 210), [0, 1]);
  assert.deepEqual(paginate(rows(100, 100), 0), [0], "nothing to measure");
  assert.ok(dwellMs(10) >= 8000 && dwellMs(800) > dwellMs(400));

  const sentence = "A harbour sentence of a fair length goes here. ";
  const long = sentence.repeat(20).trim();
  const parts = splitLong(long);
  assert.ok(parts.length > 1);
  assert.ok(parts.every((p) => p.length <= LINE_MAX_CHARS && p.endsWith(".")));
  assert.equal(parts.join(" "), long, "not a word is lost");
  assert.deepEqual(splitLong("Short."), ["Short."]);
  assert.equal(splitLong("a".repeat(800)).join(""), "a".repeat(800));
});

for (const [name, over, again] of [
  ["the pages come round again", { phase: "bridge" }, true],
  [
    "the truth is told once, ending on its last page",
    {
      phase: "scene",
      closing: { reveal: { slots: [] } } as unknown as RoundState["closing"],
    },
    false,
  ],
] as Array<[string, Partial<RoundState>, boolean]>)
  test(`a page turns once it has been read, and ${name}`, async () => {
    reduceMotion(true);
    // A box that holds two lines, in a browser that cannot lay out, and page
    // turns that wait to be called.
    const proto = (globalThis as unknown as { HTMLElement: typeof HTMLElement })
      .HTMLElement.prototype;
    const rect = proto.getBoundingClientRect;
    const height = Object.getOwnPropertyDescriptor(proto, "clientHeight");
    proto.getBoundingClientRect = function (this: HTMLElement) {
      const at = Array.from(this.parentElement?.children ?? []).indexOf(this);
      return { top: at * 100, bottom: at * 100 + 90 } as DOMRect;
    };
    Object.defineProperty(proto, "clientHeight", {
      configurable: true,
      get: () => 200,
    });
    const real = globalThis.setTimeout;
    const turns: Array<() => void> = [];
    globalThis.setTimeout = ((run: () => void, ms?: number) => {
      if ((ms ?? 0) < 8000) return real(run, ms);
      turns.push(run);
      return 0;
    }) as typeof setTimeout;
    try {
      const lines = ["First.", "Second.", "Third."].map((text) => ({
        text,
        speaker: null,
        hints: {},
      }));
      const page = await mount(
        createElement(StoryTv, {
          sessionId: "g",
          lobby: lobby(),
          round: round({ lines, ...over }),
        }),
      );
      const turn = async () => {
        turns.pop()!();
        await settle();
      };
      assert.match(page.text(), /First\.Second\.Page 1 of 2/);
      assert.doesNotMatch(page.text(), /Third/);
      await turn();
      assert.match(page.text(), /Third\.Page 2 of 2/);
      assert.doesNotMatch(page.text(), /First/);
      if (again) {
        await turn();
        assert.match(page.text(), /First\.Second\.Page 1 of 2/);
      } else {
        turns.splice(0).forEach((run) => run());
        await settle();
        assert.match(page.text(), /Third\.Page 2 of 2/);
      }
      await page.unmount();
    } finally {
      globalThis.setTimeout = real;
      proto.getBoundingClientRect = rect;
      if (height) Object.defineProperty(proto, "clientHeight", height);
      else delete (proto as unknown as Record<string, unknown>).clientHeight;
      reduceMotion(false);
    }
  });
