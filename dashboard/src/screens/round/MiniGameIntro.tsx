// The moment a mini-game begins (AW-411): its name and what is at stake, on
// the TV and every phone, before the rules card. It moves on by itself (D-191).

import { useEffect, useRef, useState } from "react";

import type { RoundState } from "../../api/round";
import { Backdrop } from "../../tv/Media";
import { prefersReducedMotion } from "../../mini-game-kit/dom";
import { copy } from "../../shell/copy";
import type { SlotProps } from "../../shell/phaseScreens";
import TvLayout from "../../tv/TvLayout";
import { playCue } from "../../tv/sfx";
import { miniGameMusic } from "../../tv/music";
import { useBriefingCard, type LoadBriefing } from "../briefing/cards";
import PhoneRoundFrame from "./PhoneRoundFrame";
import { nextGameTitle, RoundLedger, TvTitle } from "./TvParts";

export const INTRO_MS = 4000;
// The game that settles a tie.
const SUDDEN_DEATH = "pin-precision";

// True for a short while after a mini-game's rules step begins.
export function useIntro(round: RoundState): boolean {
  const entry = round.briefing?.gameId ? (round.phaseEntry ?? 0) : null;
  const [done, setDone] = useState<number | null>(null);
  useEffect(() => {
    if (entry === null) return undefined;
    const timer = setTimeout(() => setDone(entry), INTRO_MS);
    return () => clearTimeout(timer);
  }, [entry]);
  return entry !== null && done !== entry;
}

function Card({
  round,
  load,
  className,
}: {
  round: RoundState;
  load?: LoadBriefing;
  className: string;
}) {
  const card = useBriefingCard(round.briefing, load);
  const whole = typeof card === "object" ? card : null;
  const headline =
    whole?.title ??
    (round.briefing?.gameId
      ? nextGameTitle(round.briefing.gameId)
      : round.beatName);
  const box = useRef<HTMLElement>(null);
  // The card lands with a punch, unless the player asked for less motion.
  useEffect(() => {
    if (prefersReducedMotion(window)) return;
    box.current?.animate?.(
      [{ transform: "scale(0.4)" }, { transform: "scale(1.08)" }, {}],
      { duration: 500, easing: "ease-out" },
    );
  }, []);
  return (
    <section ref={box} className={`mg-intro ${className}`} role="status">
      {className.includes("tv-mg-intro") &&
        round.briefing?.gameId !== SUDDEN_DEATH && (
          <Backdrop code="V-02" video="VID-03" limit />
        )}
      <p className="mg-intro-kicker">{copy.miniGameIntro.kicker}</p>
      <h1 className="mg-intro-title">{headline}</h1>
      {whole?.prize && (
        <div className="mg-intro-prize">
          <p>{whole.prize}</p>
        </div>
      )}
    </section>
  );
}

export function MiniGameIntroTv({
  round,
  load,
}: {
  round: RoundState;
  load?: LoadBriefing;
}) {
  const sudden = round.briefing?.gameId === SUDDEN_DEATH;
  useEffect(() => {
    playCue(sudden ? "sudden" : "sting", `${round.phaseEntry}`);
  }, []);
  return (
    <TvLayout
      round={round}
      title={<TvTitle title={round.beatName} />}
      vesper={copy.miniGameIntro.vesper}
      tune={miniGameMusic(round.briefing?.gameId)}
      players={<RoundLedger players={round.players} />}
    >
      <Card round={round} load={load} className="tv-panel tv-mg-intro" />
    </TvLayout>
  );
}

export function MiniGameIntroPhone(props: SlotProps & { load?: LoadBriefing }) {
  const { sessionId, round, seat, getToken, load } = props;
  return (
    <PhoneRoundFrame
      sessionId={sessionId}
      getToken={getToken}
      seat={seat}
      round={round}
      left={null}
      showClock={false}
      now={<Card round={round} load={load} className="rd-card" />}
    />
  );
}
