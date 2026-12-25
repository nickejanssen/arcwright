const folder = "/assets/local-case/takes";
type Take = { file: string; ms?: number };
let takes: Record<string, Take> = {};

export async function readTakes() {
  try {
    const response = await fetch(folder + "/index.json", {
      cache: "no-store",
      signal: AbortSignal.timeout(1500),
    });
    if (!response.ok) return;
    const data = await response.json();
    if (data?.owner === "AW-460" && data.takes) takes = data.takes;
  } catch {
    // A normal checkout has no local takes.
  }
}
export function take(code: string) {
  const entry = takes[code];
  return entry &&
    typeof entry.file === "string" &&
    /^[0-9a-f]{64}\.(png|jpg|jpeg|webp|mp4|webm|mp3|wav)$/.test(entry.file)
    ? { ...entry, url: folder + "/" + entry.file }
    : null;
}
export function pictures(code: string, local = false) {
  const first = take(code);
  return [
    ...(first ? [first.url] : []),
    ...["png", "jpg", "webp"].map(
      (ext) =>
        "/assets/" + (local ? "local-case" : "images") + "/" + code + "." + ext,
    ),
  ];
}
export function fits(ms: number | undefined, available: number) {
  return typeof ms === "number" && ms > 0 && ms <= available;
}
export function lobbyTest(search: string) {
  return new URLSearchParams(search).get("voiceTest") === "LOB-06";
}
