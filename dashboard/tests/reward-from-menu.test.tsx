// AW-343/AW-332: a reward survives a missed live message because the phone
// reads it from the authenticated menu route after phase changes.

import assert from "node:assert/strict";
import test, { mock } from "node:test";
import { act, createElement } from "react";

import { defineRenderer } from "../src/mini-game-kit/index.js";
import { RendererRegistry } from "../src/mini-games/registry.js";
import { TvView } from "../src/screens/DisplayScreen.js";
import { PhoneView } from "../src/screens/WaitingScreen.js";
import { clearHeldFinding } from "../src/screens/round/InvestigatePhone.js";
import MiniGamePhone from "../src/screens/round/MiniGamePhone.js";
import { DEFAULT_SLOTS, type SlotProps } from "../src/shell/phaseScreens.js";
import { DEFAULT_SETTINGS } from "../src/shell/settings.js";
import { finishUndo, mount, settle } from "./helpers/dom.js";
import { fixtureServices } from "./helpers/mini-game-fixture.js";
import {
  ME,
  fakeEngine,
  lobby,
  round,
  withFetch,
} from "./helpers/round-fixtures.js";

const noop = async () => undefined;
const earned = "You earned an extra sleuth. Don't waste it.";
const grant = {
  grant_id: "grant_internal_1",
  run_id: "run_internal_1",
  beat_id: "beat_internal_1",
  amount: 1,
  kind: "investigation",
};
const feed = (phaseEntry: number, phase = "bridge") => ({
  lobby: lobby(),
  round: round({ phase, phaseEntry, secondsLeft: 2 }),
  unreachable: false,
  gone: false,
});
const screen = (
  phaseEntry: number,
  phase = "bridge",
  overrides: Partial<Parameters<typeof PhoneView>[0]> = {},
) =>
  createElement(PhoneView, {
    sessionId: "game-uuid-1111",
    displayName: "Jordan",
    participantId: ME,
    characterId: "character-internal",
    getToken: async () => "player-sign-in",
    joinCode: "K7QP",
    joinUrl: "https://app.test/join?code=K7QP",
    feed: feed(phaseEntry, phase),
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
    ...overrides,
  });

test("an unread reward leaves investigation, mini-game and Last Call controls usable", async () => {
  window.localStorage.clear();
  const engine = fakeEngine({ budget: 5 });
  const services = fixtureServices();
  services.registry = new RendererRegistry();
  let submissions = 0;
  services.registry.register(
    defineRenderer({
      gameId: "fixture-game",
      phone: {
        mount(root, context) {
          const button = document.createElement("button");
          button.textContent = "Submit fixture answer";
          button.onclick = () => void context.submit({ answer: "A" }, "pick-a");
          root.append(button);
          return { update() {}, handleEvent() {}, unmount() {} };
        },
      },
    }),
  );
  const fetchGame = services.fetcher!;
  services.fetcher = async (input, init) => {
    if (String(input).endsWith("/submissions")) {
      submissions += 1;
      assert.equal(init?.method, "POST");
      return Response.json({ submission_id: "pick-a", is_accepted: true });
    }
    return fetchGame(input, init);
  };
  const slots = {
    ...DEFAULT_SLOTS,
    mini_game: {
      phone: (props: SlotProps) =>
        createElement(MiniGamePhone, { ...props, stageServices: services }),
    },
  };
  const draft = {
    state: "drafting",
    answers: { who: "fixture-suspect" },
    proof: null,
    revision: 1,
  };
  let locks = 0;
  const fetchEngine = engine.fetch;
  engine.fetch = async (input, init) => {
    const url = String(input);
    if (url.endsWith("/me/theory")) {
      return Response.json({
        open: true,
        slots: [
          {
            slot_id: "who",
            label: "Who",
            options: [{ value: "fixture-suspect", label: "Avery", text: null }],
          },
        ],
        account: [],
        proof_options: [],
        theory: draft,
      });
    }
    if (url.endsWith("/me/theory/lock")) {
      assert.equal(init?.method, "POST");
      locks += 1;
      return Response.json({ ...draft, state: "locked" });
    }
    return fetchEngine(input, init);
  };

  await withFetch(engine, async () => {
    const page = await mount(screen(12));
    try {
      engine.rewards = [grant];
      await page.rerender(screen(13, "choices"));
      assert.ok(page.text().includes(earned));
      await page.click("I'm ready");
      assert.ok(engine.calls.some((call) => call.path.endsWith("/me/ready")));

      await page.rerender(screen(14, "mini_game", { slots }));
      await page.click("Submit fixture answer");
      assert.equal(submissions, 1);
      assert.ok(!page.text().includes(earned));

      engine.rewards.push({ ...grant, grant_id: "grant_internal_2" });
      await page.rerender(screen(15, "commit"));
      await page.click("Seal my report");
      const confirm = page.button("Seal my report");
      assert.ok(page.text().includes(earned));
      await page.click("OK");
      assert.equal(page.button("Seal my report"), confirm);
      assert.ok(!page.text().includes(earned));
      await page.click("Seal my report");
      assert.equal(locks, 1);
    } finally {
      await page.unmount();
    }
  });
});

test("an unread reward shows the new balance after an investigation is spent", async () => {
  window.localStorage.clear();
  const engine = fakeEngine({ budget: 1 });
  engine.rewards = [grant];

  await withFetch(engine, async () => {
    const page = await mount(screen(12, "choices"));
    const headerBalance = () =>
      page.container.querySelector(".rd-left")?.textContent;
    const rewardBalance = () =>
      page.container.querySelector(".rd-reward-card .sh-line")?.textContent;
    try {
      assert.equal(headerBalance(), "1 sleuth left");
      assert.equal(rewardBalance(), headerBalance());
      await page.clickContaining("Search the desk");
      await finishUndo();
      assert.equal(headerBalance(), "0 sleuths left");
      assert.equal(rewardBalance(), headerBalance());
    } finally {
      await page.unmount();
      clearHeldFinding();
    }
  });
});

test("the authenticated reward stays on the winning phone", async () => {
  window.localStorage.clear();
  const winner = fakeEngine({ budget: 5 });
  const other = fakeEngine({ budget: 3 });
  winner.rewards = [grant];
  const fetchWinner = winner.fetch;
  winner.fetch = (input, init) =>
    (init?.headers as Record<string, string>)?.Authorization ===
    "Bearer other-sign-in"
      ? other.fetch(input, init)
      : fetchWinner(input, init);

  await withFetch(winner, async () => {
    const winningPhone = await mount(screen(12));
    const otherPhone = await mount(
      screen(12, "bridge", {
        participantId: "participant-uuid-3333",
        getToken: async () => "other-sign-in",
      }),
    );
    assert.ok(winningPhone.text().includes(earned));
    assert.ok(!otherPhone.text().includes(earned));
    assert.ok(other.calls.some((call) => call.path.endsWith("/me/menu")));

    const requests = winner.calls.length + other.calls.length;
    const tv = await mount(
      createElement(TvView, {
        sessionId: "game-uuid-1111",
        feed: feed(12),
        joinBaseUrl: "https://app.test",
      }),
    );
    assert.ok(!tv.text().includes(earned));
    assert.equal(winner.calls.length + other.calls.length, requests);
    await tv.unmount();
    await otherPhone.unmount();
    await winningPhone.unmount();
  });
});

test("rewards arrive from menu reads, acknowledge once, persist across remounts, and show a second grant", async () => {
  window.localStorage.clear();
  const engine = fakeEngine({ budget: 5 });
  engine.rewards = [grant];

  await withFetch(engine, async () => {
    const first = await mount(screen(12));
    await settle();
    assert.ok(
      first.text().includes("You earned an extra sleuth. Don't waste it."),
    );
    assert.ok(first.text().includes("5 sleuths left"));
    assert.ok(engine.calls.some((call) => call.path.endsWith("/me/menu")));
    assert.ok(!engine.calls.some((call) => call.path.includes("events")));
    await first.unmount();

    const refreshed = await mount(screen(12));
    assert.ok(refreshed.text().includes(earned));
    await refreshed.click("OK");
    assert.ok(!refreshed.text().includes(earned));
    await refreshed.unmount();

    const rejoined = await mount(
      screen(12, "bridge", { getToken: async () => "renewed-sign-in" }),
    );
    assert.ok(!rejoined.text().includes(earned));
    assert.ok(
      engine.calls.some(
        (call) =>
          call.path.endsWith("/me/menu") &&
          call.authorization === "Bearer renewed-sign-in",
      ),
    );
    await rejoined.unmount();

    engine.budget = 6;
    engine.rewards.push({
      grant_id: "grant_internal_2",
      run_id: "run_internal_2",
      beat_id: "beat_internal_2",
      amount: 1,
      kind: "investigation",
    });
    const secondGrant = await mount(screen(13));
    await settle();
    assert.ok(
      secondGrant
        .text()
        .includes("You earned an extra sleuth. Don't waste it."),
    );
    assert.ok(secondGrant.text().includes("6 sleuths left"));
    assert.equal(
      secondGrant.buttons().filter((button) => button.textContent === "OK")
        .length,
      1,
    );
    await secondGrant.click("OK");
    assert.ok(!secondGrant.text().includes(earned));
    await secondGrant.unmount();
  });
});

test("the reward notice closes on its own after the reading time", async () => {
  window.localStorage.clear();
  const engine = fakeEngine({ budget: 5 });
  engine.rewards = [grant];
  mock.timers.enable({ apis: ["setTimeout"] });

  try {
    await withFetch(engine, async () => {
      const tick = async (ms: number) => {
        await act(async () => mock.timers.tick(ms));
        await settle();
      };
      const page = await mount(screen(12));
      await tick(7999);
      assert.ok(page.text().includes(earned));
      await tick(1);
      assert.ok(!page.text().includes(earned));
      await page.unmount();

      const reloaded = await mount(screen(12));
      assert.ok(!reloaded.text().includes(earned));
      await reloaded.unmount();
    });
  } finally {
    mock.timers.reset();
  }
});

test("a new phase clears the reward notice, even if the phone was away", async () => {
  window.localStorage.clear();
  const engine = fakeEngine({ budget: 5 });
  engine.rewards = [grant];

  await withFetch(engine, async () => {
    const page = await mount(screen(12));
    assert.ok(page.text().includes(earned));
    await page.rerender(screen(13, "commit"));
    assert.ok(!page.text().includes(earned));
    await page.unmount();

    window.localStorage.clear();
    const before = await mount(screen(12));
    await before.unmount();
    const after = await mount(screen(13, "commit"));
    assert.ok(!after.text().includes(earned));
    await after.unmount();
  });
});

test("a failed reward menu read retries during the same phase", async () => {
  window.localStorage.clear();
  const engine = fakeEngine({ budget: 5 });
  engine.dropMenus = 1;
  engine.rewards = [grant];

  await withFetch(engine, async () => {
    const page = await mount(screen(12));
    await act(async () => {
      await new Promise((done) => setTimeout(done, 1100));
    });
    await settle();

    assert.ok(
      engine.calls.filter((call) => call.path.endsWith("/me/menu")).length >= 2,
    );
    assert.ok(
      page.text().includes("You earned an extra sleuth. Don't waste it."),
    );
    await page.unmount();
  });
});
