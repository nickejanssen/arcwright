// The one map drawn by the real screens, for map-plate.test.tsx to measure in a
// browser: the TV's thinking screen or the phone's investigate screen, with a
// round made from the manifest the page is served. Served over http, because
// the map loads its manifest and picture by address.
//
// The address says what to draw: #tv, #phone, or #touch (the phone, left alone
// for the test to put real fingers on). The page reports
// to window.__report and, inside the test's frame, to the parent page.

import "../../src/index.css";

import { createElement } from "react";
import { createRoot } from "react-dom/client";
import { TvView } from "../../src/screens/DisplayScreen.js";
import InvestigatePhone from "../../src/screens/round/InvestigatePhone.js";
import type { MapManifest } from "../../src/art/sitePlan.js";
import {
  ME,
  fakeEngine,
  lobby,
  round,
  withFetch,
} from "../helpers/round-fixtures.js";
import type { FixtureItem } from "../helpers/round-fixtures.js";

interface Config {
  manifest: string;
  // Short names for subjects, when the manifest has none.
  names?: Record<string, string>;
  // A subject the round has and the manifest does not pin.
  unpinned?: string;
}

const sleep = (ms: number) => new Promise((done) => setTimeout(done, ms));
const until = async (ready: () => unknown) => {
  for (let i = 0; i < 100 && !ready(); i += 1) await sleep(50);
};

const rect = (el: Element) => {
  const r = el.getBoundingClientRect();
  return { left: r.left, top: r.top, width: r.width, height: r.height };
};

function measure(manifest: MapManifest) {
  const image = document.querySelector(".sp-image");
  if (!image) return null;
  const img = rect(image);
  const spots = [...document.querySelectorAll(".rd-pin-spot")].map((spot) => {
    const ring = rect(spot.querySelector(".rd-pin")!);
    const name = spot.querySelector(".rd-pin-name");
    const shown = name && name.getClientRects().length > 0 ? name : null;
    return {
      name: name?.textContent ?? "",
      x: (ring.left + ring.width / 2 - img.left) / img.width,
      y: (ring.top + ring.height / 2 - img.top) / img.height,
      ring,
      label: shown ? rect(shown) : null,
      fontPx: shown ? parseFloat(getComputedStyle(shown).fontSize) : 0,
    };
  });
  return {
    image: img,
    frame: rect(document.querySelector(".cf-map-frame")!),
    spots,
    pins: manifest.pins,
  };
}

async function run() {
  const config = (window as unknown as { __cfg: Config }).__cfg;
  const manifest = (await (await fetch(config.manifest)).json()) as MapManifest;
  const nameOf = (subject: string) => config.names?.[subject] ?? subject;
  const places = manifest.pins.filter((pin) => pin.kind !== "person");
  const mode = window.location.hash.slice(1);
  const report: Record<string, unknown> = { mode };
  document.documentElement.setAttribute("data-reduce-motion", "always");

  if (mode === "tv") {
    const style = document.createElement("style");
    style.textContent = "html:has(.tv-root){font-size:calc(100vh / 67.5)}";
    document.head.append(style);
    const host = document.createElement("div");
    document.body.append(host);
    createRoot(host).render(
      createElement(TvView, {
        sessionId: "game-uuid-1111",
        feed: {
          lobby: lobby({ status: "active" }),
          round: round({
            phase: "choices",
            plan: {
              places: [
                ...places.map((pin) => ({
                  subject: pin.subject,
                  kind: pin.kind,
                  name: nameOf(pin.subject),
                })),
                ...(config.unpinned
                  ? [
                      {
                        subject: "practice_unpinned",
                        kind: "place" as const,
                        name: config.unpinned,
                      },
                    ]
                  : []),
              ].map((place, i) => ({
                subjectId: place.subject,
                number: i + 1,
                kind: place.kind,
                label: place.name,
                name: place.name,
                x: 50,
                y: 50,
                visitors: [],
              })),
              cards: [],
            },
          }),
          unreachable: false,
          gone: false,
        },
        joinBaseUrl: "https://app.test",
      }),
    );
    await until(
      () =>
        document.querySelector<HTMLImageElement>(".sp-image")?.complete &&
        document.querySelector(".rd-pin-spot"),
    );
    await document.fonts.ready;
    await sleep(600);
    report.whole = measure(manifest);
    // Text counts as visible only inside the screen and inside every box
    // around it that clips.
    report.also = [
      ...document.querySelectorAll(".sp-list-head, .sp-list-name"),
    ].map((text) => {
      const at = text.getBoundingClientRect();
      let visible =
        at.height > 0 &&
        at.left >= 0 &&
        at.top >= 0 &&
        at.right <= window.innerWidth + 1 &&
        at.bottom <= window.innerHeight + 1;
      for (let box = text.parentElement; box; box = box.parentElement) {
        if (getComputedStyle(box).overflowY === "visible") continue;
        const clip = box.getBoundingClientRect();
        if (at.top < clip.top - 1 || at.bottom > clip.bottom + 1) {
          visible = false;
        }
      }
      return { text: text.textContent, visible };
    });
  } else {
    const items: FixtureItem[] = places.map((pin, i) => ({
      opportunity_id: `opp-${i}`,
      subject_id: pin.subject,
      subject_kind: pin.kind,
      subject_label: nameOf(pin.subject),
      subject_name: nameOf(pin.subject),
      label: "Look around",
      cost: 1,
      taken: false,
      content: "Words.",
      gives: [],
      plan: { x: 50, y: 50, number: i + 1 },
      found: [],
    }));
    const engine = fakeEngine({ budget: 3, items });
    const served = window.fetch.bind(window);
    const api = engine.fetch;
    engine.fetch = ((input: RequestInfo | URL, init?: RequestInit) =>
      String(input).startsWith("/assets/")
        ? served(input, init)
        : api(input, init)) as typeof fetch;
    await withFetch(engine, async () => {
      const host = document.createElement("div");
      host.className = "sh-phone";
      document.body.style.margin = "0";
      document.body.append(host);
      createRoot(host).render(
        createElement(InvestigatePhone, {
          sessionId: "game-uuid-1111",
          lobby: lobby(),
          round: round({ phase: "choices" }),
          seat: { participantId: ME, displayName: "Jordan" },
          getToken: async () => "player-sign-in",
        }),
      );
      await until(
        () =>
          document.querySelector<HTMLImageElement>(".sp-image")?.complete &&
          document.querySelector(".rd-pin-spot"),
      );
      await document.fonts.ready;
      await sleep(600);
      report.whole = measure(manifest);
      if (mode === "touch") {
        // Room to scroll, so a finger the map lets through can be seen to.
        const below = document.createElement("div");
        below.style.height = "2000px";
        document.body.append(below);
        // The fake engine answers for as long as the test is touching.
        (window as unknown as { __report: unknown }).__report = report;
        await new Promise<never>(() => {});
      }
      report.sideways =
        document.documentElement.scrollWidth > window.innerWidth + 1;
      const zoomIn = () =>
        document.querySelector<HTMLButtonElement>('[aria-label="Zoom in"]');
      const steps: Record<string, unknown> = {};
      for (const scale of ["1.5", "2", "2.5", "3"]) {
        zoomIn()?.click();
        await sleep(250);
        steps[scale] = measure(manifest);
      }
      report.zoomed = steps;
      report.stopsAt3 = zoomIn()?.disabled ?? false;

      // At 3x most pins are outside the frame. Focus reaches each one.
      const focused: unknown[] = [];
      for (const target of document.querySelectorAll<HTMLElement>(
        ".rd-pin-spot button.rd-pin",
      )) {
        target.focus();
        await sleep(250);
        const outer = document.querySelector(".cf-map-frame")!;
        const view = document.querySelector(".sp-view")!;
        const box = view.getBoundingClientRect();
        const at = target.getBoundingClientRect();
        const [x, y] = [at.left + at.width / 2, at.top + at.height / 2];
        focused.push({
          scroll: [
            outer.scrollLeft,
            outer.scrollTop,
            view.scrollLeft,
            view.scrollTop,
          ],
          inside:
            x > box.left && x < box.right && y > box.top && y < box.bottom,
        });
        target.blur();
      }
      report.focused = focused;

      // A finger that drags across a pin pans the map and opens nothing.
      const pin = document.querySelector<HTMLElement>("button.rd-pin");
      if (pin) {
        const at = pin.getBoundingClientRect();
        const send = (type: string, dx: number) =>
          pin.dispatchEvent(
            new PointerEvent(type, {
              bubbles: true,
              pointerId: 7,
              clientX: at.left + dx,
              clientY: at.top,
            }),
          );
        const click = () =>
          pin.dispatchEvent(
            new MouseEvent("click", { bubbles: true, detail: 1 }),
          );
        send("pointerdown", 0);
        send("pointermove", -40);
        await sleep(150);
        send("pointerup", -40);
        click();
        await sleep(300);
        report.panOpened = document.querySelector(".rd-place") !== null;
        send("pointerdown", 0);
        send("pointerup", 0);
        click();
        await sleep(300);
        report.tapOpened = document.querySelector(".rd-place") !== null;
      }
    });
  }
  (window as unknown as { __report: unknown }).__report = report;
  if (window.parent !== window) window.parent.postMessage(report, "*");
}

void run();
