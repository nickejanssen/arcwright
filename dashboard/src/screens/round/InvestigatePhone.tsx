// Screens 7 and 8, the phone's investigate menu and a finding. The engine
// decides what is on the menu, what a choice costs and how many investigations
// are left; this screen prints the menu in the order the route gave, sends the
// choice the player taps, and shows the written content that comes back. The
// number left is always the route's number: it is read with the menu, replaced
// by the one in each choose reply, and read again after every change. The only
// comparison made on it is "is it 0", to choose between two sentences.

import { useEffect, useRef, useState } from "react";
import { createChoiceTracker } from "../../api/player";
import type {
  FoundObject,
  LockedPlace,
  Menu,
  MenuItem,
} from "../../api/player";
import { ApiError } from "../../api/lobby";
import { usePlayerApi } from "../../api/usePlayerApi";
import { copy } from "../../shell/copy";
import type { HelpTopic } from "../../shell/helpSeen";
import type { SlotProps } from "../../shell/phaseScreens";
import ConversationPhone from "./ConversationPhone";
import PhoneRoundFrame, { ReadyControl } from "./PhoneRoundFrame";
import SitePlan, { ObjectDrawing, PlanKey } from "./SitePlan";
import type { PlanPin } from "./SitePlan";
import { groupPlaces } from "./planNumbers";

interface Finding {
  subjectLabel: string;
  content: string;
  // What was found, as small drawings and names. Absent on older holds.
  found?: FoundObject[];
  opportunityId?: string;
}

type View =
  | { kind: "list" }
  | { kind: "confirm"; item: MenuItem }
  | { kind: "talk"; subjectId: string }
  | { kind: "finding"; finding: Finding };

// A finding on screen when the phase ends stays on screen: the phone finishes
// its moment (spec 0095, "How the feelings answer shapes the layout"). The next
// screen of this phone picks it up and shows it with the time's-up words.
// The finding is marked as held the moment it is shown (at is null), because
// the next screen is built before this one's cleanup runs. The clock starts
// when this screen goes away.
const HOLD_MS = 30_000;
export const MENU_RETRY_MS = 2000;
// It belongs to one game: another game in the same tab never picks it up.
let held: (Finding & { sessionId: string; at: number | null }) | null = null;

export function peekHeldFinding(
  sessionId: string,
  now: number = Date.now(),
): Finding | null {
  return held &&
    held.sessionId === sessionId &&
    (held.at === null || now - held.at <= HOLD_MS)
    ? {
        subjectLabel: held.subjectLabel,
        content: held.content,
        found: held.found,
        opportunityId: held.opportunityId,
      }
    : null;
}

// How long the held finding has left to show; null when none is held for this
// game. A hold that has not started (the investigate screen is still up) has
// the whole hold left.
export function heldFindingMsLeft(
  sessionId: string,
  now: number = Date.now(),
): number | null {
  if (!held || held.sessionId !== sessionId) return null;
  if (held.at === null) return HOLD_MS;
  const holdRemaining = HOLD_MS - (now - held.at);
  return holdRemaining > 0 ? holdRemaining : null;
}

export function clearHeldFinding(): void {
  held = null;
}

export function FindingView(props: {
  finding: Finding;
  // True when the time is up: the closing words replace "Saved to your notebook."
  closed: boolean;
  action: { label: string; onClick: () => void } | null;
  // Show the finding to the room's plan: the state of the send and its tap.
  share?: {
    state: "idle" | "sending" | "shared" | "failed";
    onShare: () => void;
  } | null;
}) {
  const found = props.finding.found ?? [];
  return (
    <section className="rd-finding">
      <h2 className="sh-heading">{props.finding.subjectLabel}</h2>
      {found.length > 0 && (
        <ul className="rd-found" aria-label={copy.round.foundHere}>
          {found.map((object) => (
            <li key={object.conceptId} className="rd-found-item">
              <ObjectDrawing
                drawing={object.drawing}
                className="rd-found-art"
              />
              <span className="rd-found-label">
                {object.name ?? object.label}
              </span>
            </li>
          ))}
        </ul>
      )}
      <p className="rd-content">{props.finding.content}</p>
      <p className="sh-line" role="status">
        {props.closed ? copy.round.timesUp : copy.round.saved}
      </p>
      {props.share && !props.closed && (
        <>
          <button
            type="button"
            className="rd-share"
            disabled={
              props.share.state === "sending" || props.share.state === "shared"
            }
            onClick={props.share.onShare}
          >
            {props.share.state === "sending"
              ? copy.round.sharing
              : copy.round.share}
          </button>
          {props.share.state !== "shared" && (
            <p className="sh-line">{copy.round.shareNote}</p>
          )}
          {props.share.state === "shared" && (
            <p className="sh-line" role="status">
              {copy.round.shared}
            </p>
          )}
          {props.share.state === "failed" && (
            <p className="sh-line" role="alert">
              {copy.round.shareFailed}
            </p>
          )}
        </>
      )}
      {props.action && (
        <button
          type="button"
          className="sh-button"
          onClick={props.action.onClick}
        >
          {props.action.label}
        </button>
      )}
    </section>
  );
}

// The menu's items shown under the subject each is about, in exactly the order
// the route gave: a run of items about the same subject share a heading, and a
// subject that comes back later gets a new heading. Nothing is moved.
function groupBySubject(items: MenuItem[]): Array<{
  subjectId: string;
  label: string;
  kind: string;
  items: MenuItem[];
}> {
  const groups: Array<{
    subjectId: string;
    label: string;
    kind: string;
    items: MenuItem[];
  }> = [];
  for (const item of items) {
    const last = groups[groups.length - 1];
    if (last && last.subjectId === item.subjectId) last.items.push(item);
    else {
      groups.push({
        subjectId: item.subjectId,
        label: item.subjectLabel,
        kind: item.subjectKind,
        items: [item],
      });
    }
  }
  return groups;
}

// What anyone has shown the room, readable in the hand as well as on the TV.
function ShownToRoom({ round }: { round: SlotProps["round"] }) {
  const cards = round.plan?.cards ?? [];
  if (cards.length === 0) return null;
  const nameOf = (id: string) =>
    round.players.find((p) => p.participantId === id)?.name ??
    copy.unnamedPlayer;
  return (
    <div className="rd-section">
      <h3 className="rd-section-head">{copy.map.shownHeading}</h3>
      <ul className="rd-notes">
        {[...cards]
          .sort((a, b) => b.seq - a.seq)
          .map((card) => (
            <li key={card.seq} className="rd-shown">
              <span>{copy.round.tvShows(nameOf(card.participantId))}</span>{" "}
              <strong>
                {card.found.map((f) => f.name ?? f.label).join("; ")}
              </strong>
            </li>
          ))}
      </ul>
    </div>
  );
}

export default function InvestigatePhone(props: SlotProps) {
  const { sessionId, round, seat, getToken } = props;
  const api = usePlayerApi(sessionId, getToken);
  const tracker = useRef(createChoiceTracker()).current;

  const [menu, setMenu] = useState<Menu | null>(null);
  const [view, setView] = useState<View>({ kind: "list" });
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  // The place whose options are open, by subject.
  const [place, setPlace] = useState<string | null>(null);
  // What this phone has asked the TV to show, by opportunity.
  const [sharing, setSharing] = useState<
    Record<string, "sending" | "shared" | "failed">
  >({});
  // A place picked from the menu below opens up by the map; bring it into view.
  const mapRef = useRef<HTMLElement>(null);
  useEffect(() => {
    if (place === null) return;
    mapRef.current
      ?.querySelector(".rd-place")
      ?.scrollIntoView?.({ block: "nearest" });
  }, [place]);
  // False once this screen is gone: a reply that lands after that is not shown
  // and holds nothing.
  const alive = useRef(true);
  // The number of the newest menu read.
  const readSeq = useRef(0);
  const [failures, setFailures] = useState(0);

  async function reread(clearFailure = false): Promise<void> {
    // Only the newest read counts: an older reply that lands late is dropped,
    // and so is any reply once this screen is gone.
    const mine = ++readSeq.current;
    try {
      const fresh = await api.menu();
      if (mine !== readSeq.current || !alive.current) return;
      setMenu(fresh);
      if (clearFailure) setFailed(false);
    } catch {
      if (mine !== readSeq.current || !alive.current) return;
      setFailed(true);
      // A new count makes the retry effect run again, so it keeps going.
      setFailures((n) => n + 1);
    }
  }

  // Read the menu when the screen opens and whenever the phase is entered again.
  useEffect(() => {
    void reread();
  }, [round.phaseEntry, api]);

  // If the first menu read fails, try again until it loads, so a short
  // disconnect does not leave the phone stuck in this phase.
  useEffect(() => {
    if (menu !== null || failures === 0) return;
    const timer = setTimeout(() => void reread(true), MENU_RETRY_MS);
    return () => clearTimeout(timer);
  }, [menu, failures]);

  // A finding still on screen when this screen goes away is held for the next:
  // it is marked held when shown, and its clock starts here.
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      if (held && held.at === null) held = { ...held, at: Date.now() };
    };
  }, []);

  async function send(item: MenuItem): Promise<void> {
    const attempt = tracker.attempt(item.opportunityId);
    setBusy(true);
    setFailed(false);
    try {
      const reply = await api.choose(attempt.choiceId, attempt.opportunityId);
      tracker.answered();
      if (!alive.current) return;
      // The reply is newer than any read already in flight.
      readSeq.current += 1;
      setMenu((m) =>
        m ? { ...m, remainingBudget: reply.remainingBudget } : m,
      );
      props.onInvestigationChosen?.();
      if (item.talks) {
        // A conversation opens on its own screen; its first line is there.
        setView({ kind: "talk", subjectId: item.subjectId });
        void reread();
        return;
      }
      const finding = {
        subjectLabel: item.subjectLabel,
        content: reply.content,
        found: reply.found,
        opportunityId: item.opportunityId,
      };
      held = { ...finding, sessionId, at: null };
      setView({ kind: "finding", finding });
      void reread();
    } catch (error) {
      if (!alive.current) return;
      if (error instanceof ApiError && error.status < 500) {
        // The engine answered and said no: that choice is over. (A 5xx from a
        // proxy may not have reached the engine, so it is retried with the
        // same ID, like a dropped send.) Read the menu again so the list shows
        // what the engine now says.
        tracker.answered();
        setView({ kind: "list" });
        void reread();
      }
      // Otherwise the send may not have arrived: the same choice stays ready to
      // be sent again with the same ID.
      setFailed(true);
    } finally {
      if (alive.current) setBusy(false);
    }
  }

  function tap(item: MenuItem): void {
    setFailed(false);
    if (item.talks && item.taken) {
      setView({ kind: "talk", subjectId: item.subjectId });
    } else if (item.taken) void send(item);
    else setView({ kind: "confirm", item });
  }

  async function share(opportunityId: string): Promise<void> {
    setSharing((s) => ({ ...s, [opportunityId]: "sending" }));
    try {
      await api.share(opportunityId);
      if (alive.current) {
        setSharing((s) => ({ ...s, [opportunityId]: "shared" }));
        void reread();
      }
    } catch {
      if (alive.current) {
        setSharing((s) => ({ ...s, [opportunityId]: "failed" }));
      }
    }
  }

  function backToList(): void {
    clearHeldFinding();
    setFailed(false);
    setView({ kind: "list" });
    void reread();
  }

  const closed = menu !== null && !menu.open;

  // Each menu item goes under its place's pin when the case puts the subject
  // on the plan, else into a section beside it. Nothing is dropped or moved;
  // a case with no plan shows the plain list.
  const onPlan: Array<{
    subjectId: string;
    label: string;
    name: string | null;
    x: number;
    y: number;
    number: number;
    item: MenuItem;
  }> = [];
  const offPlan: MenuItem[] = [];
  for (const item of menu ? menu.items : []) {
    if (item.plan) {
      onPlan.push({
        subjectId: item.subjectId,
        label: item.subjectLabel,
        name: item.subjectName,
        ...item.plan,
        item,
      });
    } else offPlan.push(item);
  }
  const locked = menu ? menu.lockedPlaces : [];
  const planned = onPlan.length > 0 || locked.length > 0;
  const places = groupPlaces(onPlan).map((p) => ({
    subjectId: p.subjectId,
    label: p.label,
    name: p.name,
    x: p.x,
    y: p.y,
    number: p.number,
    items: p.items.map((entry) => entry.item),
  }));
  const openById = new Map(places.map((p) => [p.subjectId, p]));
  const lockedById = new Map(locked.map((p) => [p.subjectId, p]));
  // Every place on the plan in the engine's order of numbers, open or locked.
  // A place the round offers that nothing here opens yet is a locked pin, with
  // the number it will keep.
  type Placing = {
    open: (typeof places)[number] | null;
    locked: LockedPlace | null;
  };
  const placedInOrder = (menu ? menu.planOrder : []).flatMap(
    (id): Placing[] => {
      const open = openById.get(id);
      if (open) return [{ open, locked: null }];
      const shut = lockedById.get(id);
      return shut ? [{ open: null, locked: shut }] : [];
    },
  );
  const pins: PlanPin[] = placedInOrder.map(({ open, locked: shut }) => {
    if (open) {
      const found = open.items.flatMap((i) => i.found);
      return {
        id: open.subjectId,
        number: open.number,
        name: open.name ?? open.label,
        x: open.x,
        y: open.y,
        drawings: found.map((f) => f.drawing),
        found: found.length > 0,
        selected: place === open.subjectId,
        label: copy.round.planLabel(open.number, open.label, found.length > 0),
      };
    }
    const p = shut!;
    return {
      id: p.subjectId,
      number: p.number,
      name: p.subjectName ?? p.subjectLabel,
      x: p.x,
      y: p.y,
      drawings: [],
      found: false,
      locked: true,
      selected: place === p.subjectId,
      label: copy.round.lockedLabel(p.number, p.subjectLabel),
    };
  });
  const openPlace = places.find((p) => p.subjectId === place) ?? null;
  const openLocked = locked.find((p) => p.subjectId === place) ?? null;

  const people: MenuItem[] = [];
  const briefs: MenuItem[] = [];
  for (const item of offPlan) {
    if (item.subjectKind === "record") briefs.push(item);
    else people.push(item);
  }
  const sections: Array<{
    key: string;
    heading: string | null;
    items: MenuItem[];
  }> = [];
  if (!planned) sections.push({ key: "all", heading: null, items: offPlan });
  else {
    const candidates = [
      { key: "people", heading: copy.round.peopleHeading, items: people },
      { key: "briefs", heading: copy.round.briefsHeading, items: briefs },
    ];
    for (const section of candidates) {
      if (section.items.length > 0) sections.push(section);
    }
  }

  function options(items: MenuItem[]) {
    return (
      <ul className="rd-items">
        {items.map((item) => (
          <li key={item.opportunityId}>
            <button
              type="button"
              className="rd-item"
              disabled={busy}
              onClick={() => tap(item)}
            >
              <span className="rd-item-label">{item.label}</span>{" "}
              <span className="rd-item-meta">
                {item.taken ? (
                  <span className="rd-item-state">{copy.round.done}</span>
                ) : (
                  <span className="rd-item-cost">
                    {item.cost === 0
                      ? copy.round.free
                      : copy.round.costs(item.cost)}
                  </span>
                )}
              </span>
            </button>
          </li>
        ))}
      </ul>
    );
  }

  function subjectGroups(items: MenuItem[]) {
    return groupBySubject(items).map((group, gi) => (
      <div key={`${gi}:${group.subjectId}`} className="rd-group">
        <h3 className="rd-subject">
          {copy.round.kinds[group.kind] && (
            <>
              <span className="rd-kind">
                {copy.round.kinds[group.kind]}
              </span>{" "}
            </>
          )}
          {/* Not twice where the only option is named like its subject. */}
          {!(
            group.items.length === 1 && group.items[0].label === group.label
          ) && <span>{group.label}</span>}
        </h3>
        {options(group.items)}
      </div>
    ));
  }

  // The share control for the finding on screen, when the case pins places.
  function shareFor(finding: Finding) {
    const id = finding.opportunityId;
    if (!planned || !id) return null;
    const known = menu?.items.find((i) => i.opportunityId === id);
    const state = sharing[id] ?? (known?.shared ? "shared" : "idle");
    return { state, onShare: () => void share(id) };
  }

  // What this screen has that a first visit explains.
  const help: HelpTopic[] = [];
  if (menu !== null && !closed) {
    if (view.kind === "list") {
      help.push("sleuths");
      if (planned) help.push("map");
    } else if (view.kind === "finding" && shareFor(view.finding)) {
      help.push("share");
    }
  }

  let now;
  if (menu === null) {
    now = failed ? (
      <p className="sh-error" role="alert">
        {copy.round.failed}
      </p>
    ) : null;
  } else if (view.kind === "finding") {
    now = (
      <FindingView
        finding={view.finding}
        closed={closed}
        action={
          closed
            ? null
            : {
                label: planned ? copy.round.closePlace : copy.round.backToList,
                onClick: backToList,
              }
        }
        share={shareFor(view.finding)}
      />
    );
  } else if (view.kind === "talk") {
    now = (
      <ConversationPhone
        api={api}
        subjectId={view.subjectId}
        onBack={() => {
          setView({ kind: "list" });
          void reread();
        }}
      />
    );
  } else if (closed) {
    now = <p className="sh-title">{copy.round.timesUp}</p>;
  } else if (view.kind === "confirm") {
    now = (
      <section className="rd-confirm">
        <h2 className="sh-heading">{view.item.subjectLabel}</h2>
        <p className="rd-content">{view.item.label}</p>
        <p className="sh-confirm-text">
          {copy.round.spend(view.item.cost, menu.remainingBudget)}
        </p>
        <button
          type="button"
          className="sh-button"
          disabled={busy}
          onClick={() => void send(view.item)}
        >
          {copy.round.spendIt}
        </button>
        <button
          type="button"
          className="sh-button sh-button-quiet"
          disabled={busy}
          onClick={() => {
            setFailed(false);
            setView({ kind: "list" });
          }}
        >
          {copy.round.notNow}
        </button>
        {failed && (
          <p className="sh-error" role="alert">
            {copy.round.failed}
          </p>
        )}
      </section>
    );
  } else {
    now = (
      <>
        <h2 className="sh-heading">{copy.round.sleuthWhere}</h2>
        <p className="sh-line">{copy.round.priceRule}</p>
        {menu.remainingBudget === 0 && (
          <p className="sh-line">{copy.round.noneLeft}</p>
        )}
        {planned && (
          <section className="rd-map" aria-label={copy.map.title} ref={mapRef}>
            <h3 className="rd-subject">{copy.map.title}</h3>
            <p className="sh-line">{copy.map.why}</p>
            <SitePlan
              pins={pins}
              disabled={busy}
              onPick={(id) => {
                setFailed(false);
                setPlace((now) => (now === id ? null : id));
              }}
            />
            {openPlace ? (
              <section className="rd-place" aria-label={openPlace.label}>
                <h3 className="rd-subject">
                  {copy.round.placeHeading(openPlace.number, openPlace.label)}
                </h3>
                {options(openPlace.items)}
                <button
                  type="button"
                  className="sh-button sh-button-quiet"
                  onClick={() => setPlace(null)}
                >
                  {copy.round.closePlace}
                </button>
              </section>
            ) : openLocked ? (
              <section
                className="rd-place"
                aria-label={openLocked.subjectLabel}
              >
                <h3 className="rd-subject">
                  {copy.round.placeHeading(
                    openLocked.number,
                    openLocked.subjectLabel,
                  )}
                </h3>
                <p className="sh-line">{copy.round.lockedNote}</p>
                <button
                  type="button"
                  className="sh-button sh-button-quiet"
                  onClick={() => setPlace(null)}
                >
                  {copy.round.closePlace}
                </button>
              </section>
            ) : null}
            <PlanKey pins={pins} />
          </section>
        )}
        {planned ? (
          <details className="rd-section rd-fold">
            <summary className="rd-summary">{copy.map.more}</summary>
            {sections.map((section) => (
              <div key={section.key} className="rd-section">
                <h3 className="rd-section-head">{section.heading}</h3>
                {subjectGroups(section.items)}
              </div>
            ))}
            <div className="rd-section">
              <h3 className="rd-section-head">{copy.map.placesHeading}</h3>
              <ol className="rd-legend">
                {placedInOrder.map(({ open: p, locked: shut }) =>
                  p ? (
                    <li key={p.subjectId}>
                      <button
                        type="button"
                        className="rd-legend-row"
                        disabled={busy}
                        onClick={() => setPlace(p.subjectId)}
                      >
                        <span className="rd-legend-num">{p.number}</span>
                        <span className="rd-legend-label">{p.label}</span>
                        <span className="rd-legend-found">
                          {p.items
                            .flatMap((i) => i.found)
                            .slice(0, 3)
                            .map((f) => (
                              <ObjectDrawing
                                key={f.conceptId}
                                drawing={f.drawing}
                                className="rd-legend-art"
                              />
                            ))}
                        </span>
                      </button>
                    </li>
                  ) : (
                    <li key={shut!.subjectId}>
                      <button
                        type="button"
                        className="rd-legend-row rd-legend-locked"
                        disabled={busy}
                        onClick={() => setPlace(shut!.subjectId)}
                      >
                        <span className="rd-legend-num">{shut!.number}</span>
                        <span className="rd-legend-label">
                          {shut!.subjectLabel}
                        </span>
                        <span className="rd-legend-tag">
                          {copy.round.lockedTag}
                        </span>
                      </button>
                    </li>
                  ),
                )}
              </ol>
            </div>
            <ShownToRoom round={round} />
          </details>
        ) : (
          sections.map((section) => (
            <div key={section.key} className="rd-section">
              {subjectGroups(section.items)}
            </div>
          ))
        )}
        {failed && (
          <p className="sh-error" role="alert">
            {copy.round.failed}
          </p>
        )}
        {/* Prominent only once there is nothing left to spend. */}
        <ReadyControl
          api={api}
          round={round}
          seat={seat}
          quiet={menu.remainingBudget > 0}
        />
      </>
    );
  }

  return (
    <PhoneRoundFrame
      sessionId={sessionId}
      getToken={getToken}
      seat={seat}
      round={round}
      left={menu ? menu.remainingBudget : null}
      now={now}
      help={help}
    />
  );
}
