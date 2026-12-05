// Screen 6, the TV in thinking time. With a site plan (D-169) it shows the
// shared plan: a numbered pin for each place, a mark under a pin for each
// player who found something there, and a card for each finding a player chose
// to show the room. It never shows a finding nobody shared: the room view it
// reads holds only names and drawing keys, never a finding's words. With no
// plan it is the quiet screen: the title, a large clock, the order to sleuth
// and who is ready. In the last minute the host nudges.

import type { PlanPlace, RoundState } from "../../api/round";
import type { SlotProps } from "../../shell/phaseScreens";
import { useNudge } from "../../shell/clock";
import { copy } from "../../shell/copy";
import TvLayout from "../../tv/TvLayout";
import SitePlan, { ObjectDrawing } from "./SitePlan";
import type { PlanPin } from "./SitePlan";
import { ReadyList, TvClock, TvTitle } from "./TvParts";

// The most findings shown at once: the newest, so the screen never overflows.
const SHOWN = 2;

const initial = (name: string | null) =>
  (Array.from((name ?? copy.unnamedPlayer).trim())[0] ?? "?").toUpperCase();

function PlanStage({
  places,
  round,
}: {
  places: PlanPlace[];
  round: RoundState;
}) {
  const nameOf = (id: string) =>
    round.players.find((p) => p.participantId === id)?.name ?? null;

  const pins: PlanPin[] = places.map((place) => ({
    id: place.subjectId,
    number: place.number,
    x: place.x,
    y: place.y,
    drawings: place.shared.flatMap((s) => s.found.map((f) => f.drawing)),
    found: place.visitors.length > 0,
    marks: place.visitors.map((id) => initial(nameOf(id))),
  }));

  const cards = places.flatMap((place) =>
    place.shared.map((share) => ({
      number: place.number,
      name: nameOf(share.participantId) ?? copy.unnamedPlayer,
      found: share.found,
    })),
  );
  const shown = cards.slice(-SHOWN);

  return (
    <div className="tv-thinking tv-panel tv-plan-stage">
      <div className="tv-plan-wrap">
        <SitePlan pins={pins} />
      </div>
      <div className="tv-plan-side">
        <p className="tv-plan-heading">{copy.round.investigateOnPhones}</p>
        <ul className="tv-shared">
          {shown.map((card, i) => (
            <li key={i} className="tv-shared-card">
              <span className="tv-shared-num">{card.number}</span>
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
                  card.name,
                  card.found.map((f) => f.label).join("; "),
                )}
              </span>
            </li>
          ))}
        </ul>
        {cards.length > shown.length && (
          <p className="tv-found-line">
            {copy.round.tvMoreShown(cards.length - shown.length)}
          </p>
        )}
      </div>
    </div>
  );
}

export default function ThinkingTv({ round }: SlotProps) {
  const nudge = useNudge(round);
  const places = round.plan?.places ?? [];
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
      {places.length > 0 ? (
        <PlanStage places={places} round={round} />
      ) : (
        <div className="tv-thinking tv-panel">
          <p className="tv-prompt">{copy.round.investigateOnPhones}</p>
          <ReadyList players={round.players} />
        </div>
      )}
    </TvLayout>
  );
}
