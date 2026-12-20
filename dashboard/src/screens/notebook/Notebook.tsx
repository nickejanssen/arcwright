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
}

export default function Notebook({
  sessionId,
  getToken,
  hideCaseBrief = false,
  briefOnly = false,
}: Props) {
  const api = usePlayerApi(sessionId, getToken);
  const [held, setHeld] = useState<Holding[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [open, setOpen] = useState<string | null>(null);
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

  const notes = (group: Group) => (
    <ul className="rd-notes">
      {group.items.map((item, i) => {
        const key = `${group.subject ?? "brief"}:${i}`;
        const isOpen = open === key;
        return (
          <li key={key}>
            <button
              type="button"
              className="rd-note"
              aria-expanded={isOpen}
              onClick={() => setOpen(isOpen ? null : key)}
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
            {isOpen && <p className="rd-note-text">{item.text}</p>}
          </li>
        );
      })}
    </ul>
  );

  if (briefOnly)
    return (
      <section className="rd-notebook">
        {page && <CaseBriefPage page={page} />}
        {brief && (
          <div className="rd-brief">
            <h2 className="sh-heading">Opening facts</h2>
            {notes(brief)}
          </div>
        )}
        {!page && !brief && (
          <p className="sh-line">Your briefing will appear here.</p>
        )}
      </section>
    );

  return (
    <section className="rd-notebook">
      <header className="rd-notebook-head">
        <h2 className="sh-heading">{copy.notebook.title}</h2>{" "}
        {found > 0 && (
          <span className="rd-count">{copy.notebook.found(found)}</span>
        )}
      </header>

      {page && !hideCaseBrief && <CaseBriefPage page={page} />}
      {brief && !hideCaseBrief && (
        <details className="rd-brief">
          <summary className="rd-summary">
            {page ? "Opening facts" : copy.notebook.brief(brief.items.length)}
          </summary>
          {notes(brief)}
        </details>
      )}

      {found === 0 && <p className="sh-line">{copy.notebook.empty}</p>}

      {groups.map((group) =>
        group.subject === null ? null : (
          <div key={group.subject} className="rd-group">
            <h3 className="rd-subject">{group.subject}</h3>
            {notes(group)}
          </div>
        ),
      )}
    </section>
  );
}
