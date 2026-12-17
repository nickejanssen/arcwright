// The one map (L1b, #696): a painted picture and a manifest that says where each
// subject sits on it. This is the only file that knows where a map's picture or
// manifest lives, so every screen draws the same picture with the same
// positions. map-manifest.schema.json is the contract; validateManifest holds a
// loaded file to it.

export type PinKind = "place" | "person" | "object";
export type PinIcon = "painted" | PinKind;
export type LabelSide = "above" | "below" | "left" | "right";
export type KeyIcon = PinIcon | "price" | "found" | "locked" | "visitor";

export interface ManifestPin {
  subject: string;
  kind: PinKind;
  // The pin's centre as a fraction of the picture's width and height.
  x: number;
  y: number;
  icon: PinIcon;
  label: LabelSide;
  name?: string;
  portrait?: string;
}

export interface MapManifest {
  version: 1;
  id: string;
  image: { file: string; width: number; height: number };
  title: string;
  key: Array<{ icon: KeyIcon; label: string }>;
  pins: ManifestPin[];
}

interface Source {
  folder: string;
  // A private case's folder is served to browsers, so it may hold positions only.
  geometryOnly: boolean;
}

// Tried in this order: the first whose manifest pins any of the screen's
// subjects is the map.
export const MAP_SOURCES: readonly Source[] = [
  { folder: "/assets/local-case/map", geometryOnly: true },
  { folder: "/assets/maps/practice", geometryOnly: false },
];

const MANIFEST_FILE = "manifest.json";

// How long to wait before each further try when no map could be read, so one
// failed fetch does not leave a screen on the list for the rest of the round.
// After the last of these the list stays.
export const MAP_RETRY_MS: number[] = [2000, 5000, 15000];
const FILE_NAME = /^(?!.*\.\.)[A-Za-z0-9][A-Za-z0-9._ -]*$/;
const KINDS = ["place", "person", "object"];
const PIN_ICONS = ["painted", ...KINDS];
const KEY_ICONS = [...PIN_ICONS, "price", "found", "locked", "visitor"];
const SIDES = ["above", "below", "left", "right"];

type Fields = Record<string, unknown>;
const isObject = (value: unknown): value is Fields =>
  typeof value === "object" && value !== null && !Array.isArray(value);
const isText = (value: unknown) =>
  typeof value === "string" && value.length > 0;
const isFileName = (value: unknown) =>
  typeof value === "string" && FILE_NAME.test(value);
const isSize = (value: unknown) =>
  typeof value === "number" && Number.isInteger(value) && value >= 1;
const isFraction = (value: unknown) =>
  typeof value === "number" && value >= 0 && value <= 1;

// What is wrong with a manifest, naming the field, or null when nothing is.
export function manifestProblem(
  value: unknown,
  { geometryOnly }: { geometryOnly: boolean },
): string | null {
  if (!isObject(value)) return "manifest is not an object";
  const extra = (of: Fields, allowed: string[]) =>
    Object.keys(of).find((key) => !allowed.includes(key));
  const top = extra(value, ["version", "id", "image", "title", "key", "pins"]);
  if (top) return `${top} is not a manifest field`;
  if (value.version !== 1) return "version must be 1";
  if (!isText(value.id)) return "id must be text";
  if (!isText(value.title)) return "title must be text";
  const image = value.image;
  if (!isObject(image)) return "image must be an object";
  if (extra(image, ["file", "width", "height"])) return "image has extra keys";
  if (!isFileName(image.file)) return "image.file must be a plain file name";
  if (!isSize(image.width)) return "image.width must be a whole number";
  if (!isSize(image.height)) return "image.height must be a whole number";
  if (!Array.isArray(value.key)) return "key must be a list";
  for (const [i, entry] of value.key.entries()) {
    if (
      !isObject(entry) ||
      extra(entry, ["icon", "label"]) ||
      !KEY_ICONS.includes(entry.icon as string) ||
      !isText(entry.label)
    ) {
      return `key[${i}] is not an icon and a label`;
    }
  }
  if (!Array.isArray(value.pins) || value.pins.length === 0) {
    return "pins must be a list with a pin in it";
  }
  const seen = new Set<string>();
  for (const [i, pin] of value.pins.entries()) {
    const at = `pins[${i}]`;
    if (!isObject(pin)) return `${at} is not an object`;
    const odd = extra(pin, [
      "subject",
      "kind",
      "x",
      "y",
      "icon",
      "label",
      "name",
      "portrait",
    ]);
    if (odd) return `${at}.${odd} is not a pin field`;
    if (!isText(pin.subject)) return `${at}.subject must be text`;
    if (seen.has(pin.subject as string)) return `${at}.subject is a duplicate`;
    seen.add(pin.subject as string);
    if (!KINDS.includes(pin.kind as string)) return `${at}.kind is unknown`;
    if (!isFraction(pin.x)) return `${at}.x must be between 0 and 1`;
    if (!isFraction(pin.y)) return `${at}.y must be between 0 and 1`;
    if (!PIN_ICONS.includes(pin.icon as string)) return `${at}.icon is unknown`;
    if (!SIDES.includes(pin.label as string)) return `${at}.label is unknown`;
    if ("name" in pin) {
      if (geometryOnly) return `${at}.name is not allowed in a case's map`;
      if (!isText(pin.name)) return `${at}.name must be text`;
    }
    if ("portrait" in pin) {
      if (pin.kind !== "person") return `${at}.portrait is for people only`;
      if (!isFileName(pin.portrait)) {
        return `${at}.portrait must be a plain file name`;
      }
    }
  }
  return null;
}

// Positions are fractions of the picture, so a picture of another shape would
// put every pin in the wrong place.
export function ratioFits(
  manifest: MapManifest,
  width: number,
  height: number,
): boolean {
  if (!width || !height) return false;
  const said = manifest.image.width / manifest.image.height;
  return Math.abs(width / height / said - 1) <= 0.01;
}

export interface LoadedMap {
  manifest: MapManifest;
  imageUrl: string;
  portraitUrl: (file: string) => string;
}

type Read = { map: LoadedMap } | { problem: string } | null;
const reads = new Map<string, Promise<Read>>();

export function resetMaps(): void {
  reads.clear();
}

// One manifest: the map, what is wrong with it, or null when there is none. The
// dev server answers a missing file with the app's page, which counts as none.
function read(source: Source): Promise<Read> {
  let pending = reads.get(source.folder);
  if (!pending) {
    pending = (async (): Promise<Read> => {
      let value: unknown;
      try {
        const reply = await fetch(`${source.folder}/${MANIFEST_FILE}`);
        if (!reply.ok) return null;
        value = JSON.parse(await reply.text());
      } catch {
        return null;
      }
      const problem = manifestProblem(value, source);
      if (problem) return { problem: `${source.folder}: ${problem}` };
      const manifest = value as MapManifest;
      return {
        map: {
          manifest,
          imageUrl: `${source.folder}/${manifest.image.file}`,
          portraitUrl: (file) => `${source.folder}/portraits/${file}`,
        },
      };
    })();
    reads.set(source.folder, pending);
    // Nothing there now may be there later: only an answer is remembered.
    const asked = pending;
    void asked.then((answer) => {
      if (answer === null && reads.get(source.folder) === asked) {
        reads.delete(source.folder);
      }
    });
  }
  return pending;
}

// The map that pins these subjects, or null when no valid manifest does. A
// retry asks quietly: the first try has already said so.
export async function mapFor(
  subjects: readonly string[],
  { quiet = false }: { quiet?: boolean } = {},
): Promise<LoadedMap | null> {
  const problems: string[] = [];
  for (const source of MAP_SOURCES) {
    const answer = await read(source);
    if (!answer) continue;
    if ("problem" in answer) {
      problems.push(answer.problem);
      continue;
    }
    const pinned = answer.map.manifest.pins;
    if (pinned.some((pin) => subjects.includes(pin.subject))) return answer.map;
  }
  if (quiet) return null;
  console.error(
    problems.length > 0
      ? `map manifest is not valid: ${problems.join("; ")}`
      : "no map manifest pins this round's places; showing the list",
  );
  return null;
}

// What a player's menu says a subject costs: a lock, the lowest price among the
// options not yet taken, "done" when all are taken, or nothing when the subject
// is not on this round's menu.
export type PinPrice =
  | { kind: "locked" }
  | { kind: "price"; cost: number }
  | { kind: "done" };

export function priceFor(
  subjectId: string,
  menu: {
    items: ReadonlyArray<{ subjectId: string; cost: number; taken: boolean }>;
    lockedPlaces: ReadonlyArray<{ subjectId: string }>;
  },
): PinPrice | null {
  if (menu.lockedPlaces.some((p) => p.subjectId === subjectId)) {
    return { kind: "locked" };
  }
  const items = menu.items.filter((i) => i.subjectId === subjectId);
  if (items.length === 0) return null;
  const open = items.filter((i) => !i.taken);
  if (open.length === 0) return { kind: "done" };
  return { kind: "price", cost: Math.min(...open.map((i) => i.cost)) };
}

// Pinch zoom. The view is a scale and the picture's offset inside its frame, in
// CSS pixels; the picture always covers the frame.
export const MAX_ZOOM = 3;
// How tall a zoomed map may grow on a phone, in CSS pixels.
export const ZOOMED_HEIGHT = 440;

export interface View {
  scale: number;
  x: number;
  y: number;
}

export const WHOLE: View = { scale: 1, x: 0, y: 0 };

// Zooms to `scale` keeping the picture's point under (atX, atY) where it is.
export function zoomTo(
  view: View,
  scale: number,
  atX: number,
  atY: number,
  width: number,
  height: number,
): View {
  const next = Math.min(MAX_ZOOM, Math.max(1, scale));
  const k = next / view.scale;
  return clampView(
    { scale: next, x: atX - (atX - view.x) * k, y: atY - (atY - view.y) * k },
    width,
    height,
  );
}

// `width` and `height` are the picture's size at 1x, which is the frame's width.
export function clampView(view: View, width: number, height: number): View {
  const scale = Math.min(MAX_ZOOM, Math.max(1, view.scale));
  const frame = frameHeight(scale, height);
  const hold = (value: number, spare: number) =>
    Math.min(0, Math.max(-spare, value));
  return {
    scale,
    x: hold(view.x, width * scale - width) || 0,
    y: hold(view.y, height * scale - frame) || 0,
  };
}

export function frameHeight(scale: number, height: number): number {
  return Math.min(height * scale, Math.max(height, ZOOMED_HEIGHT));
}
