// The site plan (AW-399 M2), drawn the same on a phone and on the TV: the plan
// art with a numbered pin for each place the case puts on it. A phone's pins
// are buttons that pick a place; the TV's are marks. Where a pin sits comes
// from the case (percent of the plan's width and height); this file places
// what it is given and decides nothing.

import type { ReactNode } from "react";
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
  // Drawing keys of what has been found or shown here, drawn beside the pin.
  drawings: Array<string | null>;
  // Something has happened here: the pin is filled.
  found: boolean;
  selected?: boolean;
  // Phone only: the words a screen reader says for the pin.
  label?: string;
  // The TV: marks drawn under the pin, such as each visitor's first letter.
  marks?: string[];
}

export default function SitePlan(props: {
  pins: PlanPin[];
  // A phone passes one; the TV's pins are marks and are given none.
  onPick?: (id: string) => void;
  disabled?: boolean;
  children?: ReactNode;
}) {
  return (
    <div className="rd-plan" data-testid="site-plan">
      <Art svg={SITE_PLAN_SVG} className="rd-plan-art" />
      {props.pins.map((pin) => {
        const style = { left: `${pin.x}%`, top: `${pin.y}%` };
        const classes = `rd-pin${pin.found ? " rd-pin-found" : ""}${
          pin.selected ? " rd-pin-selected" : ""
        }`;
        // Marks that would run off the plan's edge go the other way.
        const spot = `rd-pin-spot${pin.x > 60 ? " rd-pin-flip" : ""}${
          pin.y > 66 ? " rd-pin-up" : ""
        }`;
        const badges = pin.drawings
          .slice(0, 3)
          .map((key, i) => (
            <ObjectDrawing key={i} drawing={key} className="rd-pin-badge" />
          ));
        return (
          <div key={pin.id} className={spot} style={style}>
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
              </button>
            ) : (
              <span className={classes}>{pin.number}</span>
            )}
            {badges.length > 0 && (
              <span className="rd-pin-badges">{badges}</span>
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
        );
      })}
    </div>
  );
}
