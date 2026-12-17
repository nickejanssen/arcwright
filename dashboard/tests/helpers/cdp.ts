// A headless Chrome driven over the DevTools protocol, for the tests that need
// real touch input. The socket is spoken by hand: Node 20, which CI runs, has no
// WebSocket, and a dozen lines of framing are cheaper than a dependency.

import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { mkdtempSync, rmSync } from "node:fs";
import { get, request } from "node:http";
import type { Socket } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";

export interface Page {
  send(method: string, params?: object): Promise<unknown>;
  run<T>(expression: string): Promise<T>;
  close(): Promise<void>;
}

function frame(text: string): Buffer {
  const body = Buffer.from(text);
  const size =
    body.length < 126
      ? Buffer.from([0x81, 0x80 | body.length])
      : Buffer.from([0x81, 0xfe, body.length >> 8, body.length & 0xff]);
  const mask = randomBytes(4);
  for (let i = 0; i < body.length; i += 1) body[i] ^= mask[i % 4];
  return Buffer.concat([size, mask, body]);
}

function listen(socket: Socket, first: Buffer, onText: (text: string) => void) {
  let waiting = Buffer.alloc(0);
  let message: Buffer[] = [];
  const take = (chunk: Buffer) => {
    waiting = Buffer.concat([waiting, chunk]);
    for (;;) {
      if (waiting.length < 2) return;
      let length = waiting[1] & 0x7f;
      let at = 2;
      if (length === 126) {
        if (waiting.length < 4) return;
        length = waiting.readUInt16BE(2);
        at = 4;
      } else if (length === 127) {
        if (waiting.length < 10) return;
        length = Number(waiting.readBigUInt64BE(2));
        at = 10;
      }
      if (waiting.length < at + length) return;
      const [head, opcode] = [waiting[0], waiting[0] & 0x0f];
      const payload = waiting.subarray(at, at + length);
      waiting = waiting.subarray(at + length);
      if (opcode > 1) continue;
      message.push(payload);
      if (head & 0x80) {
        onText(Buffer.concat(message).toString());
        message = [];
      }
    }
  };
  socket.on("data", take);
  if (first.length) take(first);
}

function pageSocketUrl(port: string): Promise<string> {
  return new Promise((done, fail) => {
    get(`http://127.0.0.1:${port}/json`, (response) => {
      let text = "";
      response.on("data", (chunk) => (text += String(chunk)));
      response.on("end", () => {
        const targets = JSON.parse(text) as Array<{
          type: string;
          webSocketDebuggerUrl: string;
        }>;
        const page = targets.find((t) => t.type === "page");
        if (page) done(page.webSocketDebuggerUrl);
        else fail(new Error("Chrome has no page"));
      });
    }).on("error", fail);
  });
}

export async function openChrome(browser: string): Promise<Page> {
  const profile = mkdtempSync(join(tmpdir(), "map-touch-"));
  const chrome = spawn(
    browser,
    [
      "--headless=new",
      "--disable-gpu",
      "--hide-scrollbars",
      "--no-first-run",
      ...(process.env.CI ? ["--no-sandbox"] : []),
      "--remote-debugging-port=0",
      `--user-data-dir=${profile}`,
      "about:blank",
    ],
    { stdio: ["ignore", "ignore", "pipe"] },
  );
  const gone = new Promise<void>((done) => chrome.on("close", () => done()));
  const stop = async () => {
    chrome.kill();
    await gone;
    rmSync(profile, { recursive: true, force: true, maxRetries: 10 });
  };
  try {
    const port = await new Promise<string>((done, fail) => {
      const late = setTimeout(
        () => fail(new Error("Chrome said no port")),
        60_000,
      );
      let text = "";
      chrome.stderr.on("data", (chunk) => {
        text += String(chunk);
        const found = /ws:\/\/127\.0\.0\.1:(\d+)\//.exec(text);
        if (found) {
          clearTimeout(late);
          done(found[1]);
        }
      });
    });
    const url = new URL(await pageSocketUrl(port));
    const socket = await new Promise<{ socket: Socket; head: Buffer }>(
      (done, fail) => {
        const ask = request({
          host: url.hostname,
          port: url.port,
          path: url.pathname,
          headers: {
            Connection: "Upgrade",
            Upgrade: "websocket",
            "Sec-WebSocket-Key": randomBytes(16).toString("base64"),
            "Sec-WebSocket-Version": "13",
          },
        });
        ask.on("upgrade", (_response, socket, head) =>
          done({ socket: socket as Socket, head }),
        );
        ask.on("error", fail);
        ask.end();
      },
    );
    const answers = new Map<
      number,
      { done: (result: unknown) => void; fail: (error: Error) => void }
    >();
    listen(socket.socket, socket.head, (text) => {
      const reply = JSON.parse(text) as {
        id?: number;
        result?: unknown;
        error?: unknown;
      };
      const asked = reply.id ? answers.get(reply.id) : undefined;
      if (!asked) return;
      answers.delete(reply.id!);
      if (reply.error) asked.fail(new Error(JSON.stringify(reply.error)));
      else asked.done(reply.result);
    });
    let id = 0;
    const send = (method: string, params: object = {}) =>
      new Promise<unknown>((done, fail) => {
        id += 1;
        answers.set(id, { done, fail });
        socket.socket.write(frame(JSON.stringify({ id, method, params })));
      });
    return {
      send,
      async run<T>(expression: string) {
        const reply = (await send("Runtime.evaluate", {
          expression,
          awaitPromise: true,
          returnByValue: true,
        })) as { result: { value: T } };
        return reply.result.value;
      },
      async close() {
        socket.socket.destroy();
        await stop();
      },
    };
  } catch (error) {
    await stop();
    throw error;
  }
}
