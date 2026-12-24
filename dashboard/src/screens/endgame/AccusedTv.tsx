import { useEffect, useState } from "react";
import { copy } from "../../shell/copy";
import type { SlotProps } from "../../shell/phaseScreens";
import TvLayout from "../../tv/TvLayout";
import { playCue } from "../../tv/sfx";
import { TvTitle } from "../round/TvParts";
import { prefersReducedMotion } from "../round/staging";
import { accusationRows } from "./accusations";

// Nightcap presentation setting. The seat order never uses correctness.
const HOLD_MS = 2000;

export default function AccusedTv({ round }: SlotProps) {
  const rows = accusationRows(round);
  const [step, setStep] = useState(() =>
    prefersReducedMotion() ? rows.length : 0,
  );
  const key = `${round.phaseEntry}:${rows.map((row) => `${row.name}:${row.answer}`).join("|")}`;
  useEffect(() => {
    if (round.hostPaced) return undefined;
    if (prefersReducedMotion()) {
      setStep(rows.length);
      return undefined;
    }
    setStep(0);
    const timers = rows.map((_, index) =>
      setTimeout(() => setStep(index + 1), (index + 1) * HOLD_MS),
    );
    return () => timers.forEach(clearTimeout);
  }, [key, round.hostPaced]);
  const page = round.hostPage ?? 0;
  const focused = round.hostPaced ? Math.min(page, rows.length - 1) : step;
  // Each name once; the page that then shows them all together is quiet.
  const allTogether = !round.hostPaced && step >= rows.length;
  useEffect(() => {
    if (rows.length > 0 && (!allTogether || prefersReducedMotion()))
      playCue("accusation", `${round.phaseEntry}:${focused}`);
  }, [focused, rows.length > 0, allTogether]);
  const shown = round.hostPaced
    ? rows.slice(Math.max(0, focused), Math.max(0, focused) + 1)
    : step >= rows.length
      ? rows
      : rows.slice(step, step + 1);
  return (
    <TvLayout
      round={round}
      title={<TvTitle title={copy.endgame.accused} />}
      vesper={copy.vesper.accused}
      tune="tension"
    >
      <div className="tv-thinking tv-panel">
        <div className="tv-lines" aria-live="polite">
          {shown.map((row) => (
            <p
              className={`tv-line${round.hostPaced ? " tv-accusation" : ""}`}
              key={row.id}
            >
              {copy.endgame.accuses(row.name, row.answer)}
            </p>
          ))}
        </div>
      </div>
    </TvLayout>
  );
}
