import { mount, setUrl } from "./helpers/dom.js";
import assert from "node:assert/strict";
import test from "node:test";
import { act } from "react";
import { Backdrop, Video } from "../src/tv/Media.js";
import { fits, lobbyTest, readTakes, take } from "../src/tv/takes.js";
import { shotArt } from "../src/tv/slots.js";
import Portrait, { portraitPaths } from "../src/screens/round/Portrait.js";

test("one alternative, two new cards and the original door", async () => {
  const shots = Array.from({ length: 24 }, (_, index) => ({
    sceneId: index === 1 ? "flush" : index === 2 ? "door" : "card",
  }));
  const file = "a".repeat(64) + ".jpg";
  const real = globalThis.fetch;
  try {
    globalThis.fetch = async () =>
      Response.json({
        owner: "AW-460",
        takes: { "T-10": { file }, "V-02": { file: "../bad.png" } },
      });
    await readTakes();
    assert.equal(take("V-02"), null);
    assert.equal(shotArt(shots, 1)[0], "/assets/local-case/takes/" + file);
    assert.equal(shotArt(shots, 1).at(-3), "/assets/images/T-02.png");
    assert.equal(shotArt(shots, 2)[0], "/assets/images/T-02.png");
    assert.equal(shotArt(shots, 5)[0], "/assets/images/T-09.png");
    assert.equal(shotArt(shots, 23)[0], "/assets/images/T-11.png");
    setUrl("https://app.test/?shot2=T-02");
    assert.equal(shotArt(shots, 1)[0], "/assets/images/T-02.png");
  } finally {
    globalThis.fetch = real;
    setUrl("https://app.test/");
  }
});
test("a rattled portrait falls back to calm in all formats", () => {
  const paths = portraitPaths("sample", "rattled");
  assert.ok(paths[0].endsWith("sample-rattled.webp"));
  assert.ok(paths.some((p) => p.endsWith("sample-rattled.png")));
  assert.ok(paths.at(-2)?.endsWith("sample.jpg"));
  assert.deepEqual(portraitPaths("../bad", "neutral"), []);
});
test("test lobby only, and recordings must fit the existing shot", () => {
  assert.ok(lobbyTest("?voiceTest=LOB-06"));
  assert.ok(!lobbyTest("") && !lobbyTest("?voiceTest=SNF-03"));
  assert.ok(fits(500, 500));
  assert.ok(!fits(501, 500) && !fits(0, 500) && !fits(undefined, 500));
});
test("muted video only appears while playing and fails back to its still", async () => {
  const view = await mount(<Video src="/fake.mp4" loop />);
  try {
    const video = view.container.querySelector("video")!;
    assert.ok(video.muted);
    assert.ok(video.hasAttribute("loop"));
    assert.ok(video.hasAttribute("playsinline"));
    assert.equal(video.style.opacity, "0");
    await act(async () => {
      video.dispatchEvent(new Event("playing"));
    });
    assert.equal(video.style.opacity, "1");
    await act(async () => {
      video.dispatchEvent(new Event("error"));
    });
    assert.equal(view.container.querySelector("video"), null);
  } finally {
    await view.unmount();
  }
});
test("reduced motion never starts video", async () => {
  document.documentElement.setAttribute("data-reduce-motion", "always");
  const view = await mount(<Video src="/fake.mp4" />);
  try {
    assert.equal(view.container.querySelector("video"), null);
  } finally {
    await view.unmount();
    document.documentElement.removeAttribute("data-reduce-motion");
  }
});
test("a portrait stays while a player is still reading", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const view = await mount(<Portrait seed="sample" />);
  try {
    await act(async () => t.mock.timers.tick(5 * 60_000));
    assert.ok(view.container.querySelector(".rd-portrait"));
  } finally {
    await view.unmount();
  }
});
test("a case picture stands in until the one asked for is made", async () => {
  const real = window.Image;
  const asked: string[] = [];
  window.Image = class {
    onload?: () => void;
    onerror?: () => void;
    set src(url: string) {
      asked.push(url);
      queueMicrotask(() =>
        url.includes("V-03") ? this.onerror?.() : this.onload?.(),
      );
    }
  } as unknown as typeof Image;
  const view = await mount(<Backdrop code="V-03" spare="B-02" />);
  try {
    await act(async () => undefined);
    assert.ok(asked[0].includes("V-03"), "the real one is tried first");
    assert.match(
      view.container.querySelector("img")?.getAttribute("src") ?? "",
      /local-case\/B-02/,
    );
  } finally {
    await view.unmount();
    window.Image = real;
  }
});
test("a video plays without its still, over the drawing", async () => {
  const real = globalThis.fetch;
  const file = "b".repeat(64) + ".mp4";
  try {
    globalThis.fetch = async () =>
      Response.json({ owner: "AW-460", takes: { "VID-02": { file } } });
    await readTakes();
    const view = await mount(
      <Backdrop
        code="L-01"
        still={null}
        video="VID-02"
        drawing={<i className="drawn" />}
      />,
    );
    try {
      assert.ok(view.container.querySelector("video"));
      assert.ok(view.container.querySelector(".drawn"));
    } finally {
      await view.unmount();
    }
  } finally {
    globalThis.fetch = async () =>
      Response.json({ owner: "AW-460", takes: {} });
    await readTakes();
    globalThis.fetch = real;
  }
});
