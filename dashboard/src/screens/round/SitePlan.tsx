// The one map (L1b, #696), drawn by this component alone on a phone and on the
// TV: the painted picture from art/sitePlan.ts inside the case-file map plate,
// with a pin for each subject the screen passes, at the position the map's
// manifest gives it. A screen says which subjects and what state they are in;
// it never says where they are (a pin's x, y and number are not drawn). A phone
// passes onPick, so its pins are buttons and its plate zooms. The TV passes what
// is happening instead (MapLife.tsx): its picture has no frame around it, and no
// names on it, because a name a room can read would hide the next place; the
// screen says the name beside the map. Without a usable map the subjects are a
// plain list, so the game stays playable.

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type {
  CSSProperties,
  PointerEvent as ReactPointerEvent,
  ReactNode,
} from "react";
import Art from "../../art/Art";
import { drawingFor } from "../../art/objects";
import {
  MAP_RETRY_MS,
  MAX_ZOOM,
  WHOLE,
  clampView,
  frameHeight,
  mapFor,
  ratioFits,
  zoomTo,
} from "../../art/sitePlan";
import type {
  KeyIcon,
  LoadedMap,
  ManifestPin,
  PinPrice,
  View,
} from "../../art/sitePlan";
import MapPlate from "../../shell/MapPlate";
import SleuthToken from "../../shell/SleuthToken";
import { copy } from "../../shell/copy";
import MapLifeLayer from "./MapLife";
import type { MapLife } from "./MapLife";

// A small picture of a found object. An unknown key draws a plain tag.
export function ObjectDrawing(props: {
  drawing: string | null | undefined;
  className?: string;
}) {
  return (
    <Art
      svg={drawingFor(props.drawing)}
      className={`rd-object${props.className ? ` ${props.className}` : ""}`}
    />
  );
}

export interface PlanPin {
  id: string;
  kind?: string;
  // The round's number and point for the place. The map draws neither: the
  // manifest owns where a place is, and nothing is numbered.
  number: number;
  x: number;
  y: number;
  // The place's short name.
  name?: string | null;
  // Drawing keys of what has been found or shown here.
  drawings: Array<string | null>;
  // Something has happened here: the ring is gold.
  found: boolean;
  // The place cannot be opened yet: a dashed ring with a lock.
  locked?: boolean;
  opensRound?: number | null;
  selected?: boolean;
  // Phone only: the words a screen reader says for the pin.
  label?: string;
  // The TV's list, when there is no map: the seat numbers of who is there.
  marks?: string[];
  // What the place costs, from priceFor or from public state. Never worked out
  // here; without it the pin shows no token.
  price?: PinPrice | null;
}

// Given where the map has a subject, if it has it.
type MapOver = (
  pointOf: (subject: string) => ManifestPin | undefined,
) => ReactNode;

// How many drawings a pin holds; the rest are in the list or on the cards.
const BADGES = 2;
// Past this zoom a phone shows every pin's name.
const NAMES_PAST = 2;
// A finger that moves less than this is tapping, not panning.
const TAP_SLOP = 8;

const LOCK = (
  <svg
    className="rd-pin-lock"
    viewBox="0 0 16 16"
    aria-hidden="true"
    focusable="false"
  >
    <rect x="3" y="7" width="10" height="7" rx="1.5" fill="currentColor" />
    <path
      d="M5.5 7 V5 a2.5 2.5 0 0 1 5 0 V7"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
    />
  </svg>
);

const GLYPHS: Record<"place" | "person" | "object", string> = {
  place:
    "M8 1.5C5.2 1.5 3 3.7 3 6.5C3 10.2 8 14.5 8 14.5S13 10.2 13 6.5C13 3.7 10.8 1.5 8 1.5ZM8 8.5A2 2 0 1 1 8 4.5A2 2 0 0 1 8 8.5Z",
  person:
    "M8 8A3 3 0 1 0 8 2A3 3 0 0 0 8 8ZM2.5 14.5C2.5 11.2 5 9.3 8 9.3S13.5 11.2 13.5 14.5Z",
  object: "M2.5 4.5L8 1.8L13.5 4.5V11.5L8 14.2L2.5 11.5Z",
};

function Glyph({ icon }: { icon: "place" | "person" | "object" }) {
  return (
    <svg
      className="rd-pin-glyph"
      viewBox="0 0 16 16"
      aria-hidden="true"
      focusable="false"
    >
      <path d={GLYPHS[icon]} fill="currentColor" fillRule="evenodd" />
    </svg>
  );
}

function KeyMark({ icon }: { icon: KeyIcon }) {
  if (icon === "price") {
    return (
      <span className="sp-key-price" aria-hidden="true">
        <SleuthToken count={1} kind="price" size="s" label="" />
      </span>
    );
  }
  if (icon === "visitor") {
    return (
      <span className="rd-pin-mark" aria-hidden="true">
        1
      </span>
    );
  }
  const state =
    icon === "found"
      ? " rd-pin-found"
      : icon === "locked"
        ? " rd-pin-locked"
        : "";
  return (
    <span className={`sp-key-ring${state}`} aria-hidden="true">
      {icon === "locked" && LOCK}
      {(icon === "place" || icon === "person" || icon === "object") && (
        <Glyph icon={icon} />
      )}
    </span>
  );
}

// The map's one key, the same on every screen and in every state.
function Key({ map }: { map: LoadedMap }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button
        type="button"
        className="sp-control"
        aria-label={copy.map.keyLabel}
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        ?
      </button>
      {open && (
        <div
          className="sp-key"
          role="dialog"
          aria-label={copy.map.keyLabel}
          onClick={() => setOpen(false)}
        >
          <div className="sp-key-sheet">
            <ul>
              {map.manifest.key.map((entry, i) => (
                <li key={i} data-icon={entry.icon}>
                  <KeyMark icon={entry.icon} />
                  <span>
                    {/* The mark is the TV's own, so a map made before it
                        changed still explains it right. */}
                    {entry.icon === "visitor"
                      ? copy.map.key.agent
                      : entry.label}
                  </span>
                </li>
              ))}
            </ul>
            <button type="button" className="sp-control sp-key-close">
              {copy.round.ok}
            </button>
          </div>
        </div>
      )}
    </>
  );
}

// The plate carries the key. Kept so a screen that still places a key beside
// the map draws nothing there.
export function PlanKey(props: { pins: readonly PlanPin[] }) {
  void props;
  return null;
}

// The screen reader's words for a pin, without the round's number in front.
const spoken = (label: string | undefined) => label?.replace(/^\d+\.\s*/, "");

const classesFor = (pin: PlanPin) =>
  `rd-pin${pin.found ? " rd-pin-found" : ""}${
    pin.locked || pin.price?.kind === "locked" ? " rd-pin-locked" : ""
  }${pin.selected ? " rd-pin-selected" : ""}`;

function Token({ price }: { price: PinPrice | null | undefined }) {
  if (price?.kind === "price") {
    return (
      <span className="rd-pin-price">
        <SleuthToken
          count={price.cost}
          kind="price"
          size="s"
          label={price.cost === 1 ? "sleuth" : "sleuths"}
        />
      </span>
    );
  }
  if (price?.kind === "done") {
    return <span className="rd-pin-price rd-pin-done">done</span>;
  }
  return null;
}

function Face({ map, pin }: { map: LoadedMap; pin: ManifestPin }) {
  const [missing, setMissing] = useState(false);
  if (pin.portrait && !missing) {
    return (
      <img
        className="rd-pin-face"
        src={map.portraitUrl(pin.portrait)}
        alt=""
        onError={() => setMissing(true)}
      />
    );
  }
  return <Glyph icon="person" />;
}

function Pin(props: {
  map: LoadedMap;
  at: ManifestPin;
  pin: PlanPin;
  scale: number;
  named: boolean;
  onPick?: (id: string) => void;
  disabled?: boolean;
}) {
  const { at, pin } = props;
  const name = at.name ?? pin.name;
  const person = at.kind === "person";
  const locked = pin.locked || pin.price?.kind === "locked";
  const future = Boolean(props.onPick && pin.opensRound);
  const inside = (
    <>
      {!future &&
        (person ? (
          <Face map={props.map} pin={at} />
        ) : (
          at.icon !== "painted" && <Glyph icon={at.icon} />
        ))}
      {future ? (
        <span className="rd-pin-round" aria-hidden="true">
          {LOCK}
          <span>R{pin.opensRound}</span>
        </span>
      ) : (
        locked && LOCK
      )}
      <Token price={locked ? null : pin.price} />
      {(pin.drawings.length > 0 || (pin.marks?.length ?? 0) > 0) && (
        <span className="rd-pin-extras">
          {pin.drawings.slice(0, BADGES).map((key, i) => (
            <ObjectDrawing key={i} drawing={key} className="rd-pin-badge" />
          ))}
          {pin.marks?.map((mark, i) => (
            <span key={i} className="rd-pin-mark">
              {mark}
            </span>
          ))}
        </span>
      )}
      {!future && (name || pin.opensRound) && (
        <span
          className={`rd-pin-name sp-name-${at.label}${
            props.named || pin.selected || pin.opensRound ? "" : " sp-name-off"
          }`}
        >
          {pin.opensRound ? `Opens round ${pin.opensRound}` : name}
        </span>
      )}
    </>
  );
  const classes = `${classesFor(pin)}${future ? " rd-pin-future" : ""}${person ? " rd-pin-person" : ""}${
    at.icon === "painted" && !person ? " rd-pin-painted" : ""
  }`;
  return (
    <div
      className="rd-pin-spot"
      style={{
        left: `${at.x * 100}%`,
        top: `${at.y * 100}%`,
        // Undoes the zoom, so tokens and tap targets keep their size.
        transform: `scale(${1 / props.scale})`,
      }}
    >
      {props.onPick ? (
        <button
          type="button"
          className={classes}
          aria-label={spoken(pin.label) ?? name ?? undefined}
          aria-pressed={pin.selected ?? false}
          disabled={props.disabled}
          onClick={() => props.onPick?.(pin.id)}
        >
          {inside}
        </button>
      ) : (
        <span className={classes}>{inside}</span>
      )}
    </div>
  );
}

// Subjects with no pin to draw: all of them when there is no map, else the ones
// the manifest does not know. Nothing becomes unreachable.
function PinList(props: {
  pins: readonly PlanPin[];
  heading?: string;
  onPick?: (id: string) => void;
  disabled?: boolean;
}) {
  return (
    <div className="sp-list">
      {props.heading && <p className="sp-list-head">{props.heading}</p>}
      <ul>
        {props.pins.map((pin) => {
          const inside = (
            <>
              {pin.kind === "person" && <Glyph icon="person" />}
              {(pin.kind === "object" || pin.kind === "record") && (
                <Glyph icon="object" />
              )}
              <span className="sp-list-name">
                {pin.opensRound ? `Opens round ${pin.opensRound}` : pin.name}
              </span>
              {(pin.locked || pin.price?.kind === "locked") && LOCK}
              <Token price={pin.locked ? null : pin.price} />
              {pin.marks?.map((mark, i) => (
                <span key={i} className="rd-pin-mark">
                  {mark}
                </span>
              ))}
            </>
          );
          return (
            <li key={pin.id}>
              {props.onPick ? (
                <button
                  type="button"
                  className={`sp-list-row ${classesFor(pin)}`}
                  aria-label={spoken(pin.label)}
                  aria-pressed={pin.selected ?? false}
                  disabled={props.disabled}
                  onClick={() => props.onPick?.(pin.id)}
                >
                  {inside}
                </button>
              ) : (
                <span className={`sp-list-row ${classesFor(pin)}`}>
                  {inside}
                </span>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}

function useMap(subjects: readonly string[]) {
  // undefined while the manifest is being read; null when there is no map.
  const [map, setMap] = useState<LoadedMap | null | undefined>(undefined);
  const wanted = JSON.stringify(subjects);
  useEffect(() => {
    const ids = JSON.parse(wanted) as string[];
    if (ids.length === 0) return;
    let current = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const ask = (tries: number) =>
      void mapFor(ids, { quiet: tries > 0 }).then((found) => {
        if (!current) return;
        setMap(found);
        if (!found && tries < MAP_RETRY_MS.length) {
          timer = setTimeout(() => ask(tries + 1), MAP_RETRY_MS[tries]);
        }
      });
    ask(0);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [wanted]);
  return map;
}

// Pointer Events and one transform: two fingers zoom, one finger pans while
// zoomed, a double tap toggles. A pan or a pinch never reaches a pin as a tap.
function useZoom(aspect: number) {
  const frame = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  const [view, setView] = useState<View>(WHOLE);
  const fingers = useRef(new Map<number, { x: number; y: number }>());
  const height = width / aspect;
  useLayoutEffect(() => {
    const element = frame.current;
    if (!element) return;
    const measure = () => {
      setWidth(element.clientWidth);
      setView((now) =>
        clampView(now, element.clientWidth, element.clientWidth / aspect),
      );
    };
    measure();
    if (typeof ResizeObserver === "undefined") return;
    const watcher = new ResizeObserver(measure);
    watcher.observe(element);
    return () => watcher.disconnect();
  }, [aspect]);

  // A browser brings a focused pin into view by scrolling the clipped boxes
  // around it, which would leave part of the picture out of the pan's reach.
  // The scroll is put back and the view moves instead.
  useLayoutEffect(() => {
    const element = frame.current;
    const outer = element?.closest(".cf-map-frame");
    if (!element || !outer) return;
    // From a pointer going down until its click (or the next key), focus is the
    // gesture's own: a tap focuses its pin only after the finger has lifted,
    // and moving the map then would move the pin out from under the click.
    let pointing = false;
    const down = () => {
      pointing = true;
    };
    const over = () => {
      pointing = false;
    };
    const unscroll = () => {
      for (const box of [outer, element]) {
        if (box.scrollLeft) box.scrollLeft = 0;
        if (box.scrollTop) box.scrollTop = 0;
      }
    };
    const show = (event: Event) => {
      unscroll();
      if (pointing) return;
      const pin = (event.target as Element).closest(".rd-pin-spot .rd-pin");
      if (!pin) return;
      const box = element.getBoundingClientRect();
      const at = pin.getBoundingClientRect();
      if (
        at.x >= box.x &&
        at.x + at.width <= box.x + box.width &&
        at.y >= box.y &&
        at.y + at.height <= box.y + box.height
      ) {
        return;
      }
      setView((now) =>
        clampView(
          {
            scale: now.scale,
            x: now.x + box.x + box.width / 2 - at.x - at.width / 2,
            y: now.y + box.y + box.height / 2 - at.y - at.height / 2,
          },
          element.clientWidth,
          element.clientWidth / aspect,
        ),
      );
    };
    // Two fingers on the plate are a pinch, and are claimed before the browser
    // can take them for a scroll. One finger is left to scroll the page.
    const claim = (event: Event) => {
      const touches = Array.from((event as TouchEvent).touches);
      const here = touches.filter((t) => element.contains(t.target as Node));
      if (here.length > 1 && event.cancelable) event.preventDefault();
    };
    const doc = element.ownerDocument;
    element.addEventListener("touchstart", claim, { passive: false });
    element.addEventListener("touchmove", claim, { passive: false });
    element.addEventListener("pointerdown", down, true);
    element.addEventListener("click", over, true);
    doc.addEventListener("keydown", over, true);
    outer.addEventListener("scroll", unscroll, true);
    element.addEventListener("focusin", show);
    return () => {
      element.removeEventListener("touchstart", claim);
      element.removeEventListener("touchmove", claim);
      element.removeEventListener("pointerdown", down, true);
      element.removeEventListener("click", over, true);
      doc.removeEventListener("keydown", over, true);
      outer.removeEventListener("scroll", unscroll, true);
      element.removeEventListener("focusin", show);
    };
  }, [aspect]);

  const start = useRef<{
    view: View;
    x: number;
    y: number;
    apart: number;
  } | null>(null);
  const moved = useRef(false);

  const middle = () => {
    const points = [...fingers.current.values()];
    const box = frame.current!.getBoundingClientRect();
    const [a, b] = [points[0], points[1] ?? points[0]];
    return {
      x: (a.x + b.x) / 2 - box.left,
      y: (a.y + b.y) / 2 - box.top,
      apart: Math.hypot(a.x - b.x, a.y - b.y),
    };
  };
  const begin = () => {
    start.current = fingers.current.size > 0 ? { view, ...middle() } : null;
  };

  const handlers = {
    onPointerDown(event: ReactPointerEvent) {
      if (fingers.current.size === 0) moved.current = false;
      fingers.current.set(event.pointerId, {
        x: event.clientX,
        y: event.clientY,
      });
      if (fingers.current.size > 1) moved.current = true;
      begin();
    },
    onPointerMove(event: ReactPointerEvent) {
      if (!fingers.current.has(event.pointerId) || !start.current) return;
      fingers.current.set(event.pointerId, {
        x: event.clientX,
        y: event.clientY,
      });
      const now = middle();
      const from = start.current;
      const far = Math.hypot(now.x - from.x, now.y - from.y) >= TAP_SLOP;
      if (!moved.current) {
        if (!far) return;
        moved.current = true;
      }
      if (fingers.current.size === 1 && from.view.scale === 1) return;
      frame.current?.setPointerCapture?.(event.pointerId);
      const scale =
        fingers.current.size > 1 && from.apart > 0
          ? (from.view.scale * now.apart) / from.apart
          : from.view.scale;
      const zoomed = zoomTo(from.view, scale, from.x, from.y, width, height);
      setView(
        clampView(
          {
            scale: zoomed.scale,
            x: zoomed.x + now.x - from.x,
            y: zoomed.y + now.y - from.y,
          },
          width,
          height,
        ),
      );
    },
    onPointerUp(event: ReactPointerEvent) {
      fingers.current.delete(event.pointerId);
      begin();
    },
    onPointerCancel(event: ReactPointerEvent) {
      fingers.current.delete(event.pointerId);
      begin();
    },
    onClickCapture(event: { detail: number; stopPropagation(): void }) {
      // A click from the keyboard has no pointer behind it (detail 0).
      if (moved.current && event.detail > 0) event.stopPropagation();
      moved.current = false;
    },
    onDoubleClick(event: {
      clientX: number;
      clientY: number;
      target: EventTarget;
    }) {
      if ((event.target as Element).closest?.("button")) return;
      const box = frame.current!.getBoundingClientRect();
      setView(
        view.scale > 1
          ? WHOLE
          : zoomTo(
              view,
              NAMES_PAST + 0.5,
              event.clientX - box.left,
              event.clientY - box.top,
              width,
              height,
            ),
      );
    },
  };
  const step = (by: number) =>
    setView(
      zoomTo(
        view,
        view.scale + by,
        width / 2,
        frameHeight(view.scale, height) / 2,
        width,
        height,
      ),
    );
  return { frame, width, height, view, handlers, step };
}

function Plate(props: {
  map: LoadedMap;
  pins: PlanPin[];
  onPick?: (id: string) => void;
  disabled?: boolean;
  life?: MapLife;
  over?: MapOver;
  onBroken: () => void;
}) {
  const { manifest } = props.map;
  const aspect = manifest.image.width / manifest.image.height;
  const zoom = useZoom(aspect);
  const { scale, x, y } = zoom.view;
  const phone = props.onPick !== undefined;
  const at = new Map(manifest.pins.map((pin) => [pin.subject, pin]));
  const controls = (
    <span className="sp-controls">
      {phone && (
        <>
          <button
            type="button"
            className="sp-control"
            aria-label="Zoom out"
            disabled={scale <= 1}
            onClick={() => zoom.step(-0.5)}
          >
            -
          </button>
          <button
            type="button"
            className="sp-control"
            aria-label="Zoom in"
            disabled={scale >= MAX_ZOOM}
            onClick={() => zoom.step(0.5)}
          >
            +
          </button>
        </>
      )}
      <Key map={props.map} />
    </span>
  );
  const picture = (
    <div
      ref={zoom.frame}
      className="sp-view"
      data-zoomed={scale > 1 || undefined}
      {...(phone ? zoom.handlers : {})}
    >
      <div
        className="sp-layer"
        style={{
          aspectRatio: `${manifest.image.width} / ${manifest.image.height}`,
          transform: `translate(${x}px, ${y}px) scale(${scale})`,
        }}
      >
        <img
          className="sp-image"
          src={props.map.imageUrl}
          alt=""
          draggable={false}
          onLoad={(event) => {
            const image = event.currentTarget;
            if (!ratioFits(manifest, image.naturalWidth, image.naturalHeight)) {
              console.error(
                "map manifest is not valid: image.width and image.height do not match the picture",
              );
              props.onBroken();
            }
          }}
          onError={props.onBroken}
        />
        {props.pins.map((pin) => {
          const where = at.get(pin.id);
          return (
            where && (
              <Pin
                key={pin.id}
                map={props.map}
                at={where}
                pin={props.life ? { ...pin, drawings: [], marks: [] } : pin}
                scale={scale}
                named={!props.life && (!phone || scale > NAMES_PAST)}
                onPick={props.onPick}
                disabled={props.disabled}
              />
            )
          );
        })}
        {props.life && <MapLifeLayer life={props.life} manifest={manifest} />}
        {props.over?.((subject) => at.get(subject))}
      </div>
    </div>
  );
  if (props.life) {
    return (
      <div
        className="cf-map-frame"
        style={{ "--cf-aspect": String(aspect) } as CSSProperties}
      >
        {picture}
      </div>
    );
  }
  return (
    <MapPlate
      title={manifest.title}
      legend={controls}
      aspect={
        scale > 1 && zoom.width > 0
          ? zoom.width / frameHeight(scale, zoom.height)
          : aspect
      }
    >
      {picture}
    </MapPlate>
  );
}

export default function SitePlan(props: {
  pins: PlanPin[];
  // A phone passes one; the TV's pins are marks and are given none.
  onPick?: (id: string) => void;
  disabled?: boolean;
  // The TV: what is happening on the map, and anything drawn on top of it.
  life?: MapLife;
  over?: MapOver;
}) {
  const map = useMap(props.pins.map((pin) => pin.id));
  const [broken, setBroken] = useState<string | null>(null);
  const root = useRef<HTMLDivElement>(null);
  const usable = map && map.imageUrl !== broken ? map : null;
  const known = new Set(usable?.manifest.pins.map((pin) => pin.subject));
  const unpinned = usable
    ? props.pins.filter((pin) => !known.has(pin.id))
    : props.pins;
  const missing = usable ? unpinned.map((pin) => pin.id).join(", ") : "";
  useEffect(() => {
    if (missing) console.warn(`the map has no pin for: ${missing}`);
  }, [missing]);
  // A screen that fits the map to its height leaves room for the list under it.
  useLayoutEffect(() => {
    const element = root.current;
    const list = missing
      ? element?.querySelector<HTMLElement>(".sp-list")
      : null;
    if (!element || !list) return;
    const measure = () => {
      const gap =
        parseFloat(
          element.ownerDocument.defaultView?.getComputedStyle(element).rowGap ??
            "",
        ) || 0;
      element.style.setProperty(
        "--sp-below",
        `${Math.ceil(list.offsetHeight + gap)}px`,
      );
    };
    measure();
    const watcher =
      typeof ResizeObserver === "undefined"
        ? null
        : new ResizeObserver(measure);
    watcher?.observe(list);
    return () => {
      watcher?.disconnect();
      element.style.removeProperty("--sp-below");
    };
  }, [missing]);
  return (
    <div
      ref={root}
      className="rd-plan"
      style={
        usable
          ? ({
              "--sp-aspect":
                usable.manifest.image.width / usable.manifest.image.height,
            } as CSSProperties)
          : undefined
      }
      data-testid="site-plan"
      data-map={usable ? "picture" : map === undefined ? "loading" : "list"}
    >
      {usable ? (
        <>
          <Plate
            key={usable.imageUrl}
            map={usable}
            pins={props.pins}
            onPick={props.onPick}
            disabled={props.disabled}
            life={props.life}
            over={props.over}
            onBroken={() => setBroken(usable.imageUrl)}
          />
          {unpinned.length > 0 && (
            <PinList
              pins={unpinned}
              heading="Also here"
              onPick={props.onPick}
              disabled={props.disabled}
            />
          )}
        </>
      ) : (
        <PinList
          pins={unpinned}
          onPick={props.onPick}
          disabled={props.disabled}
        />
      )}
    </div>
  );
}
