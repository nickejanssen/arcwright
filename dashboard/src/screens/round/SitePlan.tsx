// The site plan (AW-399 M2), drawn the same on a phone and on the TV: a plain
// backdrop with one shape for each place the case puts on the plan, at the
// place's position, holding the place's number and short name. A shape is the
// same size for every place (30 by 20 percent of the plan; the engine's rule A7
// keeps them apart), so a name is always inside its own shape and never nearer
// another. A phone's shapes are buttons that pick a place; the TV's are marks.
// Where a shape sits comes from the case (percent of the plan's width and
// height); this file places what it is given and decides nothing. Sizes are in
// container units of the plan, so a phone and a TV lay out the same.

import Art from "../../art/Art";
import { drawingFor } from "../../art/objects";
import { SITE_PLAN_SVG } from "../../art/sitePlan";
import { copy } from "../../shell/copy";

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
  number: number;
  x: number;
  y: number;
  // The place's short name, printed inside its shape.
  name?: string | null;
  // Drawing keys of what has been found or shown here, drawn inside its shape.
  drawings: Array<string | null>;
  // Something has happened here: the pin is a filled square, not a circle.
  found: boolean;
  // The place cannot be opened yet: a dashed pin with a lock.
  locked?: boolean;
  selected?: boolean;
  // Phone only: the words a screen reader says for the pin.
  label?: string;
  // The TV: marks drawn in the shape, such as each visitor's first letter.
  marks?: string[];
}

// How many drawings a shape holds; the rest are in the list or on the cards.
const BADGES = 2;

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

export type PlanSymbol = keyof typeof copy.map.key;

// The marks a phone's plan is using now, plus the TV's letters, which the phone
// explains because nobody can tap the TV. A new mark on a shape needs a line in
// copy.map.key and a place here.
export function symbolsIn(pins: readonly PlanPin[]): PlanSymbol[] {
  const used: PlanSymbol[] = ["number"];
  if (pins.some((p) => p.found)) used.push("found");
  if (pins.some((p) => p.drawings.length > 0)) used.push("picture");
  if (pins.some((p) => p.locked)) used.push("locked");
  if (pins.some((p) => p.selected)) used.push("selected");
  used.push("letter");
  return used;
}

export function PlanKey({ pins }: { pins: readonly PlanPin[] }) {
  const drawing = pins.flatMap((p) => p.drawings)[0];
  return (
    <ul className="rd-key" aria-label={copy.map.keyLabel}>
      {symbolsIn(pins).map((symbol) => (
        <li key={symbol} className="rd-key-row" data-symbol={symbol}>
          {symbol === "picture" ? (
            <ObjectDrawing drawing={drawing} className="rd-key-art" />
          ) : (
            <span className={`rd-key-mark rd-key-${symbol}`} aria-hidden="true">
              {symbol === "number" && "1"}
              {symbol === "locked" && LOCK}
              {symbol === "letter" && "A"}
            </span>
          )}
          <span>{copy.map.key[symbol]}</span>
        </li>
      ))}
    </ul>
  );
}

export default function SitePlan(props: {
  pins: PlanPin[];
  // A phone passes one; the TV's pins are marks and are given none.
  onPick?: (id: string) => void;
  disabled?: boolean;
}) {
  return (
    <div className="rd-plan" data-testid="site-plan">
      <Art svg={SITE_PLAN_SVG} className="rd-plan-art" />
      {props.pins.map((pin) => {
        const classes = `rd-pin${pin.found ? " rd-pin-found" : ""}${
          pin.locked ? " rd-pin-locked" : ""
        }${pin.selected ? " rd-pin-selected" : ""}`;
        const inside = (
          <>
            <span className="rd-pin-top">
              <span className="rd-pin-num">{pin.number}</span>
              <span className="rd-pin-extras">
                {pin.locked && LOCK}
                {pin.drawings.slice(0, BADGES).map((key, i) => (
                  <ObjectDrawing
                    key={i}
                    drawing={key}
                    className="rd-pin-badge"
                  />
                ))}
                {pin.marks?.map((mark, i) => (
                  <span key={i} className="rd-pin-mark">
                    {mark}
                  </span>
                ))}
              </span>
            </span>
            {pin.name && <span className="rd-pin-name">{pin.name}</span>}
          </>
        );
        return (
          <div
            key={pin.id}
            className="rd-pin-spot"
            style={{ left: `${pin.x}%`, top: `${pin.y}%` }}
          >
            {props.onPick ? (
              <button
                type="button"
                className={classes}
                aria-label={pin.label}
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
      })}
    </div>
  );
}
