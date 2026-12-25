// Screen 6, the TV in thinking time. With a site plan (D-169) it shows the
// shared plan: a numbered pin for each place, a mark under a pin for each
// player who found something there, and a card for each finding a player chose
// to show the room. It never shows a finding nobody shared: the room view it
// reads holds only names and drawing keys, never a finding's words. With no
// plan it is the quiet screen: the title, a large clock, the order to sleuth
// and who is ready. In the last minute the host nudges.

import { useEffect, useLayoutEffect, useRef, useState } from "react";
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
import {
  nextGameTitle,
  ReadyList,
  RoundLedger,
  TvClock,
  TvTitle,
} from "./TvParts";

// The most findings shown at once: the newest, so the screen never overflows.
const SHOWN = 2;
// Initials drawn by one pin before the rest are counted.
const MARKS = 2;
// How long a reaction fills the side of the screen, in milliseconds.
const SQUIRM_MS = 7000;
const REACTION_INTERVAL_MS = 40_000;

const HUNT_LINES: Record<string, string[]> = {
  nudge: [copy.vesper.choicesNudge],
  first_find: [
    "That's the first find of the round. If it was yours, it's in your notebook.",
    "Our first find. Do try to build on it.",
    "And we have a find. Read all of it before you believe it.",
  ],
  shared: [
    "Something new on the table. Have a look, it may change your mind.",
    "One of you has shared. That is not at all how I trained you, and I'm very pleased.",
    "One of you has shared a find. It's on the TV, so have a read.",
  ],
  retained: [
    "One of you hasn't shared a thing in some time. I mention it purely to cause trouble.",
    "Somebody is building quite a collection and showing it to nobody.",
    "If you've kept a find, open it again on your telephone and tap Show everyone.",
  ],
  inactive: [
    "If you're not sure where to go, pick a place nobody has searched.",
    "If you're stuck, scroll to People to question. Try someone you haven't spoken to.",
    "Read your notebook again. There's usually a name in it you've skated over.",
  ],
};

interface HuntHistory {
  lastAt: number;
  used: string[];
  seen: number;
  idleEntries: number[];
  caption?: HuntCaption;
}
interface HuntCaption {
  sessionId: string;
  entry: number | null;
  text: string;
  kind: string;
  eventSeq?: number;
  shownAt: number;
}
const huntHistory = new Map<string, HuntHistory>();

function historyFor(sessionId: string): HuntHistory {
  const existing = huntHistory.get(sessionId);
  if (existing) return existing;
  const history: HuntHistory = {
    lastAt: 0,
    used: [],
    seen: 0,
    idleEntries: [],
  };
  try {
    const saved = sessionStorage.getItem(`hunt-lines:${sessionId}`);
    if (saved) Object.assign(history, JSON.parse(saved));
  } catch {
    /* The in-memory history still works when storage is unavailable. */
  }
  huntHistory.set(sessionId, history);
  return history;
}

function useHuntReaction(sessionId: string, round: RoundState, nudge: boolean) {
  const [reaction, setReaction] = useState<HuntCaption | null>(null);
  useEffect(() => {
    const plan = round.plan;
    if (!plan || round.status !== "running") return;
    const history = historyFor(sessionId);
    const now = Date.now();
    const caption = history.caption;
    if (
      caption &&
      (caption.entry !== round.phaseEntry ||
        !Number.isFinite(caption.shownAt) ||
        now - caption.shownAt >= REACTION_INTERVAL_MS ||
        (caption.kind === "retained" &&
          !plan.activity?.some((event) => event.seq === caption.eventSeq)))
    ) {
      delete history.caption;
    }
    setReaction(history.caption ?? null);
    if (now - history.lastAt < REACTION_INTERVAL_MS) return;
    let next: { seq: number; kind: string } | undefined;
    for (const event of plan.activity ?? []) {
      if (
        event.seq > history.seen &&
        HUNT_LINES[event.kind]?.some((line) => !history.used.includes(line))
      ) {
        next = event;
      }
    }
    const idle =
      plan.inactive &&
      round.phaseEntry !== null &&
      !history.idleEntries.includes(round.phaseEntry) &&
      HUNT_LINES.inactive.some((line) => !history.used.includes(line));
    const kind = next?.kind ?? (idle ? "inactive" : nudge ? "nudge" : null);
    const line = kind
      ? HUNT_LINES[kind].find((candidate) => !history.used.includes(candidate))
      : undefined;
    if (!line) return;
    history.lastAt = now;
    history.used.push(line);
    history.caption = {
      sessionId,
      entry: round.phaseEntry,
      text: line,
      kind: kind ?? "",
      eventSeq: next?.seq,
      shownAt: now,
    };
    if (next) history.seen = next.seq;
    else if (kind === "inactive" && round.phaseEntry !== null)
      history.idleEntries.push(round.phaseEntry);
    try {
      sessionStorage.setItem(
        `hunt-lines:${sessionId}`,
        JSON.stringify(history),
      );
    } catch {
      /* Storage is optional. */
    }
    setReaction(history.caption);
  }, [sessionId, round.phaseEntry, round.plan, round.status, nudge]);
  return reaction?.sessionId === sessionId &&
    reaction.entry === round.phaseEntry &&
    round.status === "running"
    ? reaction.text
    : null;
}

// A card there is no room for at all. A visit that found nothing prints 0.
const AWAY = -1;

// How many finds each card prints, so the cards never run past their box: the
// fullest card gives up its last find first, and says how many it left out.
// Measured before the browser paints, and again whenever the room for them
// changes: `cards` names what is shown and where.
function useFit(counts: number[], cards: string) {
  const list = useRef<HTMLUListElement>(null);
  const [shape, setShape] = useState(0);
  useEffect(() => {
    const again = () => setShape((n) => n + 1);
    window.addEventListener("resize", again);
    return () => window.removeEventListener("resize", again);
  }, []);
  const key = `${cards}#${shape}`;
  const [fit, setFit] = useState({ key, printed: counts });
  const printed = fit.key === key ? fit.printed : counts;
  useLayoutEffect(() => {
    const box = list.current;
    if (!box || box.scrollHeight <= box.clientHeight + 1) return;
    const most = Math.max(...printed);
    if (most <= 1) {
      // One find each and still too tall: the oldest card steps back and the
      // others get its room.
      const oldest = printed.findIndex((n) => n !== AWAY);
      if (oldest === printed.length - 1) return;
      setFit({ key, printed: counts.map((n, i) => (i <= oldest ? AWAY : n)) });
      return;
    }
    const at = printed.indexOf(most);
    setFit({ key, printed: printed.map((n, i) => (i === at ? n - 1 : n)) });
  });
  return { list, printed };
}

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
    playCue("squirm");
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

  // Each card stays up long enough to be read before a newer one takes its
  // place; while a reaction has the screen only one is shown, and none leaves.
  const { up, everUp, newestUp } = useHeldCards(
    plan.cards,
    SHOWN,
    fresh !== null,
  );
  const shown = fresh ? up.slice(-1) : up;
  // Heard as a card goes up, not while it waits its turn. A reload stays quiet.
  const heard = useRef(newestUp);
  useEffect(() => {
    if (newestUp > heard.current) playCue("found");
    heard.current = newestUp;
  }, [newestUp]);

  const { list, printed } = useFit(
    shown.map((card) => card.found.length),
    // A reaction takes most of the side while it is up.
    `${shown.map((card) => card.seq).join()}${fresh ? "!" : ""}`,
  );
  const visible = printed.filter((n) => n !== AWAY).length;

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
          // The count shares the heading's line: under two long cards there is
          // no room for it. While a reaction is up it waits.
          <div className="tv-plan-top">
            <h2 className="tv-plan-heading">On the table</h2>
            {everUp > visible && (
              <p className="tv-found-line">
                {copy.round.tvMoreShown(everUp - visible)}
              </p>
            )}
          </div>
        )}
        <ul className="tv-shared" ref={list}>
          {shown.map((card, i) =>
            printed[i] === AWAY ? null : (
              <li key={card.seq} className="tv-shared-card">
                <p className="tv-shared-top">
                  {card.number !== null ? (
                    <span className="tv-shared-num">{card.number}</span>
                  ) : (
                    <span className="tv-shared-who">
                      {card.subjectName ?? card.subjectLabel}
                    </span>
                  )}{" "}
                  <span>
                    {copy.round.tvShows(
                      nameOf(card.participantId) ?? copy.unnamedPlayer,
                    )}
                  </span>{" "}
                </p>
                <ul className="tv-shared-finds">
                  {card.found.slice(0, printed[i]).map((f, j) => (
                    <li key={j}>
                      <ObjectDrawing
                        drawing={f.drawing}
                        className="tv-shared-object"
                      />
                      <strong>{f.name ?? f.label}</strong>
                    </li>
                  ))}
                </ul>
                {printed[i] < card.found.length && (
                  <p className="tv-shared-more">
                    {copy.round.tvMoreFinds(card.found.length - printed[i])}
                  </p>
                )}
              </li>
            ),
          )}
        </ul>
        {!fresh && shown.length === 0 && (
          <p className="tv-found-line">
            No finds shared yet. Tap Show everyone on a finding.
          </p>
        )}
      </div>
    </div>
  );
}

// The engine counts each new place somebody spends a sleuth on.
function useSpendCue(visits: number | undefined) {
  const before = useRef(visits);
  useEffect(() => {
    if (visits !== undefined && before.current !== undefined) {
      if (visits !== before.current) playCue("spend");
    }
    before.current = visits;
  }, [visits]);
}

export default function ThinkingTv({ round, sessionId }: SlotProps) {
  const nudge = useNudge(round);
  const lastMinute = nudge && Boolean(round.nextGame);
  useEffect(() => {
    if (lastMinute) playCue("minute", `${round.phaseEntry}`);
  }, [lastMinute, round.phaseEntry]);
  useSpendCue(round.plan?.visitRevision);
  const plan = round.plan ?? null;
  const reaction = useHuntReaction(sessionId, round, nudge);
  const hasLedger =
    round.players.length > 0 &&
    round.players.length <= 4 &&
    round.players.every((p) => p.budget != null && p.wins != null);
  return (
    <TvLayout
      round={round}
      title={<TvTitle title={round.beatName} />}
      aside={
        <div className="tv-hunt-timing">
          {round.nextGame && (
            <span>
              Next up: {nextGameTitle(round.nextGame.gameId)} ·{" "}
              {round.nextGame.prize} sleuth
            </span>
          )}
          <TvClock
            seconds={round.secondsLeft}
            running={round.status === "running"}
          />
        </div>
      }
      vesper={
        (nudge && round.nextGame
          ? copy.miniGameIntro.tease(nextGameTitle(round.nextGame.gameId))
          : reaction) ??
        (plan
          ? copy.vesper.huntChoices
          : nudge
            ? copy.vesper.choicesNudge
            : copy.vesper.choices)
      }
      showHost
      tune="M-04"
      players={hasLedger ? <RoundLedger players={round.players} /> : undefined}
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
