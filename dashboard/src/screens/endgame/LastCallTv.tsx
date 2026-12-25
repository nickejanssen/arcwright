// Screen 16, Last Call on the TV: the clock, the order, and who has locked a
// report. Never what is in one. The rules come first. With a map (D-225, AW-462
// N2) the lights go out room by room while they write: the agents leave each
// dark room for the last lamp, a stamp comes down on each report as it is
// sealed, and for the last half minute there is one lamp and a large clock.

import { useEffect, useState } from "react";
import type { RoundPlayer, RoundState } from "../../api/round";
import type { SlotProps } from "../../shell/phaseScreens";
import { formatClock, isNudging, useCountdown } from "../../shell/clock";
import { copy } from "../../shell/copy";
import Stamp from "../../shell/Stamp";
import { Backdrop } from "../../tv/Media";
import { playCue } from "../../tv/sfx";
import TvLayout from "../../tv/TvLayout";
import BriefingTv from "../briefing/BriefingTv";
import SitePlan from "../round/SitePlan";
import { TvClock, TvTitle } from "../round/TvParts";
import { FINAL_SECONDS, lampsAt, lastLamp } from "./lightsOut";

// How dark a room is with its lamp out.
const NIGHT = 0.86;
// The countdown is heard for the last of it.
const TICK_SECONDS = 10;
const STAMP_MS = 3000;
// More players than this and the map has no room beside it for their reports.
const SEATS = 4;

type Plan = NonNullable<RoundState["plan"]>;

export default function LastCallTv({ round }: SlotProps) {
  if (round.briefing) return <BriefingTv round={round} />;
  return <Writing round={round} />;
}

function Writing({ round }: Pick<SlotProps, "round">) {
  const running = round.status === "running";
  const left = useCountdown(round.secondsLeft, running);
  const plan =
    round.plan && round.plan.places.length > 0 && round.players.length <= SEATS
      ? round.plan
      : null;
  const final = plan !== null && left !== null && left <= FINAL_SECONDS;
  return (
    <TvLayout
      round={round}
      title={<TvTitle title={copy.endgame.lastCall} />}
      // The large clock on the map takes over for the last half minute.
      aside={
        final ? undefined : (
          <TvClock seconds={round.secondsLeft} running={running} />
        )
      }
      vesper={
        isNudging(round, left)
          ? copy.vesper.lastCallNudge
          : copy.vesper.lastCall
      }
      tune="M-11"
    >
      {plan ? (
        <LightsOut plan={plan} players={round.players} left={left} />
      ) : (
        <div className="tv-thinking tv-panel tv-story">
          <Backdrop code="R-01" spare="B-05" />
          <p className="tv-prompt">{copy.endgame.lastCallPrompt}</p>
          <ul className="tv-reports">
            {round.players.map((player) => (
              <li
                key={player.participantId}
                className="tv-report"
                data-sealed={player.locked || undefined}
              >
                <span className="tv-report-name">
                  {player.name ?? copy.unnamedPlayer}
                </span>{" "}
                <span className="tv-report-state">
                  <span aria-hidden="true">{player.locked ? "✓" : "○"}</span>{" "}
                  {player.locked ? copy.endgame.locked : copy.endgame.notLocked}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </TvLayout>
  );
}

// The reports whose stamp has come down, one at a time. A TV that opens or
// reloads finds the ones already sealed as they are.
function useStamps(players: readonly RoundPlayer[]) {
  const sealed = players.filter((p) => p.locked).map((p) => p.participantId);
  const [stamped, setStamped] = useState<readonly string[]>(sealed);
  const [landing, setLanding] = useState<string | null>(null);
  const next = sealed.find((id) => !stamped.includes(id)) ?? null;
  useEffect(() => {
    if (landing !== null || next === null) return;
    setLanding(next);
    setStamped((before) => [...before, next]);
  }, [landing, next]);
  useEffect(() => {
    if (landing === null) return undefined;
    const timer = setTimeout(() => setLanding(null), STAMP_MS);
    return () => clearTimeout(timer);
  }, [landing]);
  return { stamped, landing };
}

function LightsOut({
  plan,
  players,
  left,
}: {
  plan: Plan;
  players: readonly RoundPlayer[];
  left: number | null;
}) {
  const { stamped, landing } = useStamps(players);
  const done =
    players.length > 0 &&
    players.every((p) => stamped.includes(p.participantId));
  const lamp = lastLamp(plan);
  const lamps = lampsAt(plan, left);
  const light = new Map(done ? [] : lamps);
  const final = left !== null && left <= FINAL_SECONDS;
  const tick = left !== null && left <= TICK_SECONDS && !done ? left : 0;
  useEffect(() => {
    if (tick > 0) playCue("tick");
  }, [tick]);

  const stood = new Map(
    (plan.whereabouts ?? []).map((w) => [w.participantId, w.subjectId]),
  );
  // Whoever is in a room when its lamp goes out walks to the last one.
  const agents = players.map((player, i) => {
    const at = stood.get(player.participantId) ?? null;
    const dark = at !== null && (lamps.get(at) ?? 0) === 0;
    return {
      id: player.participantId,
      seat: i + 1,
      at: final || dark ? lamp.subjectId : at,
    };
  });
  return (
    <div className="tv-thinking tv-panel tv-plan-stage tv-last-call">
      <div className="tv-plan-wrap">
        <SitePlan
          pins={plan.places.map((place) => ({
            id: place.subjectId,
            kind: place.kind,
            number: place.number,
            name: place.name ?? place.label,
            x: place.x,
            y: place.y,
            drawings: [],
            found: (light.get(place.subjectId) ?? 0) > 0,
            marks: agents
              .filter((agent) => agent.at === place.subjectId)
              .map((agent) => String(agent.seat)),
          }))}
          life={{ light, dark: NIGHT, agents }}
          over={(pointOf) =>
            final && left !== null && !done ? (
              <p
                className="sp-last-clock"
                data-side={(pointOf(lamp.subjectId)?.x ?? 0) < 0.5 || undefined}
              >
                {formatClock(left)}
              </p>
            ) : null
          }
        />
      </div>
      <div className="tv-plan-side tv-panel">
        <p className="tv-last-prompt">{copy.endgame.lastCallPrompt}</p>
        <ul className="tv-seals">
          {players.map((player, i) => {
            const sealed = stamped.includes(player.participantId);
            return (
              <li
                key={player.participantId}
                className="tv-seal"
                data-sealed={sealed || undefined}
                data-landing={landing === player.participantId || undefined}
              >
                <span className="tv-seat" data-seat={i + 1}>
                  {i + 1}
                </span>{" "}
                <span className="tv-seal-who">
                  <span className="tv-seal-name">
                    {player.name ?? copy.unnamedPlayer}
                  </span>{" "}
                  {sealed ? (
                    <Stamp
                      label={`✓ ${copy.endgame.locked}`}
                      size="s"
                      animate={landing === player.participantId}
                    />
                  ) : (
                    <span className="tv-seal-state">
                      <span aria-hidden="true">○</span> {copy.endgame.notLocked}
                    </span>
                  )}
                </span>
              </li>
            );
          })}
        </ul>
      </div>
    </div>
  );
}
