// Screen 9, the phone notebook. On top, the Brief: what the player started
// with, the same for everyone, behind one closed bar so it never reads as a
// pile of old finds (AW-406). Below it, what this player found, grouped by the
// subject it came from, with the round. The engine sends finds newest first, so
// the first one is tagged and nothing is sorted here. It never ranks or judges
// an item (GDD: the notebook may not rank significance).

import { useEffect, useMemo, useState } from "react";
import type { Holding } from "../../api/player";
import { usePlayerApi } from "../../api/usePlayerApi";
import { copy } from "../../shell/copy";
import { CaseBriefPage, usePrivateCaseBrief } from "../briefing/CaseBriefPage";
import { useStars } from "./stars";

interface Group {
  // The subject's label, or null for what was held at the start.
  subject: string | null;
  items: Holding[];
}

// Groups appear in the order of their first item in the route's list, and the
// items keep the route's order.
function groupHoldings(held: Holding[]): Group[] {
  const groups: Group[] = [];
  for (const item of held) {
    const group = groups.find((g) => g.subject === item.foundFrom);
    if (group) group.items.push(item);
    else groups.push({ subject: item.foundFrom, items: [item] });
  }
  return groups;
}

interface Props {
  sessionId: string;
  getToken: (() => Promise<string>) | undefined;
  hideCaseBrief?: boolean;
  briefOnly?: boolean;
  // Whose stars to show and save. Never left out: a star with no player is
  // shared by every seat in the browser.
  participantId: string | undefined;
}

export default function Notebook({
  sessionId,
  getToken,
  hideCaseBrief = false,
  briefOnly = false,
  participantId,
}: Props) {
  const api = usePlayerApi(sessionId, getToken);
  const [held, setHeld] = useState<Holding[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [open, setOpen] = useState<string | null>(null);
  const [stars, toggleStar] = useStars(sessionId, participantId);
  // The stars there were when the notebook was opened.
  const [onTop] = useState(stars);
  const { page } = usePrivateCaseBrief(
    sessionId,
    hideCaseBrief ? undefined : getToken,
    !hideCaseBrief,
  );

  useEffect(() => {
    let cancelled = false;
    api
      .holdings()
      .then((list) => {
        if (!cancelled) setHeld(list);
      })
      .catch(() => {
        if (!cancelled) setFailed(true);
      });
    return () => {
      cancelled = true;
    };
  }, [api]);

  const groups = useMemo(() => (held ? groupHoldings(held) : []), [held]);
  // "Found" counts what the player looked into; what they held at the start
  // was not found.
  const finds = held ? held.filter((h) => h.foundFrom !== null) : [];
  const found = finds.length;
  const latest = finds[0];
  const brief = groups.find((g) => g.subject === null);

  if (failed) {
    return (
      <p className="sh-error" role="alert">
        {copy.round.failed}
      </p>
    );
  }
  if (held === null) return <p className="sh-line" aria-busy="true" />;

  const note = (item: Holding) => {
    const isOpen = open === item.conceptId;
    const starred = stars.has(item.conceptId);
    return (
      <li key={item.conceptId} className="rd-note-row">
        <button
          type="button"
          className="rd-note"
          aria-expanded={isOpen}
          onClick={() => setOpen(isOpen ? null : item.conceptId)}
        >
          <span className="rd-note-label">{item.label}</span>{" "}
          {(item === latest || item.roundNumber !== null) && (
            <span className="rd-note-round">
              {item === latest && (
                <>
                  <span className="rd-note-new">
                    {copy.notebook.latest}
                  </span>{" "}
                </>
              )}
              {item.roundNumber !== null &&
                copy.notebook.round(item.roundNumber)}
            </span>
          )}
        </button>
        <button
          type="button"
          className="rd-star"
          aria-label={copy.notebook.star(item.label)}
          aria-pressed={starred}
          onClick={() => toggleStar(item.conceptId)}
        >
          <span aria-hidden="true">{starred ? "★" : "☆"}</span>
        </button>
        {isOpen && <p className="rd-note-text">{item.text}</p>}
      </li>
    );
  };
  const notes = (items: Holding[]) => (
    <ul className="rd-notes">{items.map(note)}</ul>
  );

  if (briefOnly)
    return (
      <section className="rd-notebook">
        {page && <CaseBriefPage page={page} />}
        {brief && (
          <div className="rd-brief">
            <h2 className="sh-heading">{copy.notebook.openingFacts}</h2>
            {notes(brief.items)}
          </div>
        )}
        {!page && !brief && (
          <p className="sh-line">Your briefing will appear here.</p>
        )}
      </section>
    );

  // Starred finds sit at the top, so each is still listed once. A star tapped
  // now moves its row on the next visit, not from under the finger.
  const starred = held.filter((item) => onTop.has(item.conceptId));
  const unstarred = (finds: Holding[]) =>
    finds.filter((find) => !onTop.has(find.conceptId));
  const openingFacts = brief ? unstarred(brief.items) : [];

  return (
    <section className="rd-notebook">
      <header className="rd-notebook-head">
        <h2 className="sh-heading">{copy.notebook.title}</h2>{" "}
        {found > 0 && (
          <span className="rd-count">{copy.notebook.found(found)}</span>
        )}
      </header>

      {starred.length > 0 && (
        <div className="rd-group" data-starred>
          <h3 className="rd-subject">{copy.notebook.starred}</h3>
          {notes(starred)}
        </div>
      )}

      {page && !hideCaseBrief && <CaseBriefPage page={page} />}
      {brief && openingFacts.length > 0 && !hideCaseBrief && (
        <details className="rd-brief">
          <summary className="rd-summary">
            {page
              ? copy.notebook.openingFacts
              : copy.notebook.brief(openingFacts.length)}
          </summary>
          {notes(openingFacts)}
        </details>
      )}

      {found === 0 && <p className="sh-line">{copy.notebook.empty}</p>}

      {groups.map((group) =>
        group.subject === null || unstarred(group.items).length === 0 ? null : (
          <div key={group.subject} className="rd-group">
            <h3 className="rd-subject">{group.subject}</h3>
            {notes(unstarred(group.items))}
          </div>
        ),
      )}
    </section>
  );
}
