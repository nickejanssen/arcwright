// The site plan (AW-399 M2), drawn the same on a phone and on the TV: the plan
// art with a numbered pin for each place the case puts on it, the place's short
// name beside it. A phone's pins are buttons that pick a place; the TV's are
// marks. Where a pin sits comes from the case (percent of the plan's width and
// height); this file places what it is given and decides nothing.
//
// Two layers: the pins above, and the names, drawings and marks below them. A
// mark can never cover a neighbouring pin, and none of the lower layer takes a
// tap.

import Art from "../../art/Art";
import { drawingFor } from "../../art/objects";
import { SITE_PLAN_SVG } from "../../art/sitePlan";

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
  // The place's short name, printed by the pin.
  name?: string | null;
  // Drawing keys of what has been found or shown here, drawn beside the pin.
  drawings: Array<string | null>;
  // Something has happened here: the pin is a filled square, not a circle.
  found: boolean;
  // The place cannot be opened yet: a dashed pin with a lock.
  locked?: boolean;
  selected?: boolean;
  // Phone only: the words a screen reader says for the pin.
  label?: string;
  // The TV: marks drawn by the pin, such as each visitor's first letter.
  marks?: string[];
}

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

export default function SitePlan(props: {
  pins: PlanPin[];
  // A phone passes one; the TV's pins are marks and are given none.
  onPick?: (id: string) => void;
  disabled?: boolean;
}) {
  // Marks that would run off the plan's edge go the other way, and the name
  // sits on the side of the pin with room.
  const spotClass = (pin: PlanPin) =>
    `rd-pin-spot${pin.x > 60 ? " rd-pin-flip" : ""}${
      pin.y > 66 ? " rd-pin-up" : ""
    }${pin.x < 24 ? " rd-pin-left" : ""}${pin.x > 76 ? " rd-pin-right" : ""}`;
  const at = (pin: PlanPin) => ({ left: `${pin.x}%`, top: `${pin.y}%` });
  return (
    <div className="rd-plan" data-testid="site-plan">
      <Art svg={SITE_PLAN_SVG} className="rd-plan-art" />
      <div className="rd-plan-deco">
        {props.pins.map((pin) => (
          <div key={pin.id} className={spotClass(pin)} style={at(pin)}>
            <span className="rd-pin-anchor" aria-hidden="true" />
            {pin.name && <span className="rd-pin-name">{pin.name}</span>}
            {pin.drawings.length > 0 && (
              <span className="rd-pin-badges">
                {pin.drawings.slice(0, 3).map((key, i) => (
                  <ObjectDrawing
                    key={i}
                    drawing={key}
                    className="rd-pin-badge"
                  />
                ))}
              </span>
            )}
            {pin.marks && pin.marks.length > 0 && (
              <span className="rd-pin-marks">
                {pin.marks.map((mark, i) => (
                  <span key={i} className="rd-pin-mark">
                    {mark}
                  </span>
                ))}
              </span>
            )}
          </div>
        ))}
      </div>
      <div className="rd-plan-pins">
        {props.pins.map((pin) => {
          const classes = `rd-pin${pin.found ? " rd-pin-found" : ""}${
            pin.locked ? " rd-pin-locked" : ""
          }${pin.selected ? " rd-pin-selected" : ""}`;
          return (
            <div key={pin.id} className={spotClass(pin)} style={at(pin)}>
              {props.onPick ? (
                <button
                  type="button"
                  className={classes}
                  aria-label={pin.label}
                  aria-pressed={pin.selected ?? false}
                  disabled={props.disabled}
                  onClick={() => props.onPick?.(pin.id)}
                >
                  {pin.number}
                  {pin.locked && LOCK}
                </button>
              ) : (
                <span className={classes}>
                  {pin.number}
                  {pin.locked && LOCK}
                </span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
