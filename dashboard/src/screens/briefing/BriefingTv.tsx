// The TV while the rules are read: the rules, a short demonstration, and who
// has not tapped Got it. The timer has not started.

import { useEffect, useState } from "react";
import type { RoundState } from "../../api/round";
import { copy } from "../../shell/copy";
import { playCue } from "../../tv/sfx";
import { miniGameMusic } from "../../tv/music";
import TvLayout from "../../tv/TvLayout";
import { prefersReducedMotion } from "../round/staging";
import { TvTitle } from "../round/TvParts";
import { useBriefingCard } from "./cards";
import type { BriefingCard, LoadBriefing } from "./cards";

export const DEMO_STEP_MS = 3500;

export default function BriefingTv({
  round,
  load,
}: {
  round: RoundState;
  load?: LoadBriefing;
}) {
  const card = useBriefingCard(round.briefing, load);
  const whole = typeof card === "object" ? card : null;
  const eligible = round.eligibleToPlay ?? [];
  const playing =
    eligible.length > 0
      ? round.players.filter((player) =>
          eligible.includes(player.participantId),
        )
      : round.players;
  const original = whole?.hostLine ?? copy.vesper.briefing;
  const hostLine =
    round.briefing?.tieBreakAttempt === 2
      ? "Again. One shot each."
      : eligible.length > 2
        ? original.replace("both of you", "all of you")
        : original;
  useEffect(() => void playCue("screen", `${round.phaseEntry}:rules`), []);
  return (
    <TvLayout
      round={round}
      title={<TvTitle title={whole?.title ?? round.beatName} />}
      // Where the clock will be: it has not started. Who is still awaited is
      // named beside the host's box.
      aside={
        <p className="tv-count">
          {copy.briefing.count(
            playing.filter((player) => player.ready).length,
            playing.length,
          )}
        </p>
      }
      vesper={hostLine}
      tune={miniGameMusic(round.briefing?.gameId)}
    >
      <div className="tv-briefing">
        <section className="tv-panel tv-rules">
          <h2 className="tv-subhead">{copy.briefing.howItWorks}</h2>
          {whole ? (
            <ol className="tv-rule-list">
              {round.briefing?.gameId && !round.briefing.tieBreakAttempt ? (
                <HeadlineRules
                  key={whole.title}
                  rules={whole.rules}
                  running={round.status === "running"}
                />
              ) : (
                whole.rules.map((rule) => (
                  <li key={rule} className="tv-rule">
                    {rule}
                  </li>
                ))
              )}
            </ol>
          ) : (
            <p className="tv-rule">
              {card === "missing"
                ? copy.briefing.missing
                : copy.briefing.loading}
            </p>
          )}
        </section>
        {whole && (
          <Demo
            key={whole.title}
            demo={whole.demo}
            moment={`${round.phaseEntry}:rules`}
          />
        )}
      </div>
    </TvLayout>
  );
}

function HeadlineRules({
  rules,
  running,
}: {
  rules: readonly string[];
  running: boolean;
}) {
  const [page, setPage] = useState(0);
  useEffect(() => {
    if (!running) return;
    const timer = setInterval(
      () => setPage((current) => (current + 1) % rules.length),
      DEMO_STEP_MS,
    );
    return () => clearInterval(timer);
  }, [rules.length, running]);
  return (
    <li
      className="tv-rule mg-rule-page"
      aria-live="polite"
      data-rule={`${page + 1}/${rules.length}`}
    >
      {rules[page]}
    </li>
  );
}

// The steps follow one another, then start again; the last one shows the
// answer locked in. With motion reduced the finished picture stands still.
function Demo({
  demo,
  moment,
}: {
  demo: BriefingCard["demo"];
  moment: string;
}) {
  const still = prefersReducedMotion();
  const last = demo.steps.length - 1;
  const [step, setStep] = useState(still ? last : 0);
  useEffect(() => {
    if (still) return undefined;
    const timer = setInterval(
      () => setStep((n) => (n >= last ? 0 : n + 1)),
      DEMO_STEP_MS,
    );
    return () => clearInterval(timer);
  }, [still, last]);

  // Heard the first time round only.
  useEffect(() => {
    if (!still && step === last) playCue("right", moment);
  }, [still, step, last, moment]);

  return (
    <section className="tv-panel tv-demo" aria-label={copy.briefing.demo}>
      <h2 className="tv-subhead">{copy.briefing.demo}</h2>
      <p className="tv-demo-prompt">{demo.prompt}</p>
      <ul className={`tv-demo-options${demo.shapes ? " tv-demo-shapes" : ""}`}>
        {demo.options.map((option, i) => {
          const chosen = step === last && i === demo.answer;
          return (
            <li
              key={option}
              className={`tv-demo-option${chosen ? " tv-demo-chosen" : ""}`}
            >
              {chosen && <span aria-hidden="true">✓ </span>}
              {option}
            </li>
          );
        })}
      </ul>
      <p className="tv-demo-step" aria-live="polite">
        {demo.steps[step]}
      </p>
    </section>
  );
}
