// Screen 6, the TV in thinking time. With a site plan (D-169) it shows the
// shared plan: a numbered pin for each place, a mark under a pin for each
// player who found something there, and a card for each finding a player chose
// to show the room. It never shows a finding nobody shared: the room view it
// reads holds only names and drawing keys, never a finding's words. With no
// plan it is the quiet screen: the title, a large clock, the order to sleuth
// and who is ready. In the last minute the host nudges.

import { useEffect, useRef, useState } from "react";
import type { RoundState } from "../../api/round";
import type { SlotProps } from "../../shell/phaseScreens";
import { useNudge } from "../../shell/clock";
import { copy } from "../../shell/copy";
import TvLayout from "../../tv/TvLayout";
import { playCue } from "../../tv/sfx";
import { useHeldCards } from "./heldCards";
import Portrait from "./Portrait";
import SitePlan, { ObjectDrawing } from "./SitePlan";
import type { PlanPin } from "./SitePlan";
import { ReadyList, TvClock, TvTitle } from "./TvParts";

// The most findings shown at once: the newest, so the screen never overflows.
const SHOWN = 2;
// Initials drawn by one pin before the rest are counted.
const MARKS = 2;
// How long a reaction fills the side of the screen, in milliseconds.
const SQUIRM_MS = 7000;

const initial = (name: string | null) =>
  (Array.from((name ?? copy.unnamedPlayer).trim())[0] ?? "?").toUpperCase();

function PlanStage({
  plan,
  round,
}: {
  plan: NonNullable<RoundState["plan"]>;
  round: RoundState;
}) {
  const nameOf = (id: string) =>
    round.players.find((p) => p.participantId === id)?.name ?? null;

  // A reaction that happens while this screen is up is shown big for a few
  // seconds: who made whom squirm, never what was asked or shown. Reactions
  // already there when the screen opened are not played again.
  const squirms = plan.squirms ?? [];
  const latest = squirms.length > 0 ? squirms[squirms.length - 1] : null;
  const baseline = useRef(latest ? latest.seq : 0);
  const [freshSeq, setFreshSeq] = useState<number | null>(null);
  const latestSeq = latest ? latest.seq : 0;
  useEffect(() => {
    if (latestSeq <= baseline.current) return;
    setFreshSeq(latestSeq);
    playCue("sting");
    const timer = setTimeout(() => setFreshSeq(null), SQUIRM_MS);
    return () => clearTimeout(timer);
  }, [latestSeq]);
  const fresh = latest && freshSeq === latest.seq ? latest : null;

  const pins: PlanPin[] = plan.places.map((place) => {
    const here = plan.cards.filter((c) => c.subjectId === place.subjectId);
    const marks = place.visitors.map((id) => initial(nameOf(id)));
    return {
      id: place.subjectId,
      number: place.number,
      name: place.name ?? place.label,
      x: place.x,
      y: place.y,
      drawings: here.flatMap((c) => c.found.map((f) => f.drawing)),
      found: place.visitors.length > 0 || here.length > 0,
      marks:
        marks.length > MARKS
          ? [
              ...marks.slice(0, MARKS - 1),
              copy.round.tvMoreMarks(marks.length - (MARKS - 1)),
            ]
          : marks,
    };
  });

  // The newest finds, by the number the room view gave each as it was shown.
  const newest = Math.max(0, ...plan.cards.map((c) => c.seq));
  // Each card stays up long enough to be read before a newer one takes its
  // place; while a reaction has the screen only one is shown, and none leaves.
  const held = useHeldCards(plan.cards, SHOWN, fresh !== null);
  const shown = fresh ? held.slice(-1) : held;
  // A finding newly put in front of the room. A reload stays quiet.
  const heard = useRef(newest);
  useEffect(() => {
    if (newest > heard.current) playCue("found");
    heard.current = newest;
  }, [newest]);

  return (
    <div className="tv-thinking tv-panel tv-plan-stage">
      <div className="tv-plan-wrap">
        <SitePlan pins={pins} />
      </div>
      <div className="tv-plan-side">
        {fresh ? (
          <div className="tv-squirm" role="status">
            <Portrait
              seed={fresh.subjectId}
              mood="rattled"
              className="tv-squirm-art"
            />
            <p className="tv-squirm-text">
              {copy.round.tvSquirm(
                nameOf(fresh.participantId) ?? copy.unnamedPlayer,
                fresh.subjectName ?? fresh.subjectLabel,
              )}
            </p>
          </div>
        ) : (
          <p className="tv-plan-heading">{copy.round.investigateOnPhones}</p>
        )}
        <ul className="tv-shared">
          {shown.map((card) => (
            <li key={card.seq} className="tv-shared-card">
              {card.number !== null ? (
                <span className="tv-shared-num">{card.number}</span>
              ) : (
                <span className="tv-shared-who">
                  {card.subjectName ?? card.subjectLabel}
                </span>
              )}
              <span className="tv-shared-art">
                {card.found.slice(0, 2).map((f, j) => (
                  <ObjectDrawing
                    key={j}
                    drawing={f.drawing}
                    className="tv-shared-object"
                  />
                ))}
              </span>
              <span className="tv-shared-text">
                {copy.round.tvShows(
                  nameOf(card.participantId) ?? copy.unnamedPlayer,
                )}{" "}
                <strong>
                  {card.found.map((f) => f.name ?? f.label).join("; ")}
                </strong>
              </span>
            </li>
          ))}
        </ul>
        {plan.cards.length > shown.length && (
          <p className="tv-found-line">
            {copy.round.tvMoreShown(plan.cards.length - shown.length)}
          </p>
        )}
      </div>
    </div>
  );
}

export default function ThinkingTv({ round }: SlotProps) {
  const nudge = useNudge(round);
  const plan = round.plan ?? null;
  return (
    <TvLayout
      round={round}
      title={<TvTitle title={round.beatName} />}
      aside={
        <TvClock
          seconds={round.secondsLeft}
          running={round.status === "running"}
        />
      }
      vesper={nudge ? copy.vesper.choicesNudge : copy.vesper.choices}
      tune="band"
    >
      {plan && plan.places.length > 0 ? (
        <PlanStage plan={plan} round={round} />
      ) : (
        <div className="tv-thinking tv-panel">
          <p className="tv-prompt">{copy.round.investigateOnPhones}</p>
          <ReadyList players={round.players} />
        </div>
      )}
    </TvLayout>
  );
}
