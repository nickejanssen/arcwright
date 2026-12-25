import { useEffect, useMemo, useRef, useState } from "react";
import Folder from "../../shell/Folder";
import RedactionBar from "../../shell/RedactionBar";
import SleuthToken from "../../shell/SleuthToken";
import Portrait from "../round/Portrait";

export interface CaseBrief {
  title: string;
  summary: string;
  where: string;
  when: string;
  people: Array<{ id: string; name: string; description: string }>;
  introductions?: number[];
  shared: string[];
  shared_count: number;
  shared_board?: string[];
  pin_open: boolean;
  questions_visible: boolean;
  tonight: Array<{ game: string; prize: number }>;
  sleuths?: number;
  find_count?: number;
  pin?: string | null;
}

export function CaseBriefPage({
  page,
  onPin,
  busy = false,
  tv = false,
}: {
  page: CaseBrief;
  onPin?: (id: string) => void;
  busy?: boolean;
  tv?: boolean;
}) {
  const people = !tv || (!page.questions_visible && page.people.length > 0);
  const shared = !tv || page.shared_count > 0;
  const ending = !tv || page.shared_count === 0;
  return (
    <Folder tab="Page one · Case file" title={page.title}>
      <article className="cf-brief-page">
        {page.summary && (
          <section>
            <h4>The case</h4>
            <p>{page.summary}</p>
          </section>
        )}
        {(page.where || page.when) && (
          <div className="cf-brief-where-when">
            {page.where && (
              <section>
                <h4>Where</h4>
                <p>{page.where}</p>
              </section>
            )}
            {page.when && (
              <section>
                <h4>When</h4>
                <p>{page.when}</p>
              </section>
            )}
          </div>
        )}
        {people && (
          <section>
            <h4>Who was there</h4>
            {page.pin_open && onPin && (
              <p>
                Pin the person you'd bet on now. Your first read is private.
              </p>
            )}
            <div className="cf-brief-people">
              {page.people.map((person) => {
                const contents = (
                  <>
                    <Portrait seed={person.id} className="cf-brief-portrait" />
                    <strong>{person.name}</strong>
                    {person.description && <p>{person.description}</p>}
                  </>
                );
                return page.pin_open && onPin ? (
                  <button
                    key={person.id}
                    type="button"
                    className="cf-brief-person"
                    disabled={busy}
                    aria-pressed={page.pin === person.id}
                    aria-label={`Pin first read: ${person.name}`}
                    onClick={() => onPin(person.id)}
                  >
                    {contents}
                    <span className="cf-brief-pin-label">
                      {page.pin === person.id ? "Pinned" : "Pin"}
                    </span>
                  </button>
                ) : (
                  <div key={person.id} className="cf-brief-person">
                    {contents}
                  </div>
                );
              })}
            </div>
          </section>
        )}
        {shared && (
          <section>
            <h4>On the table</h4>
            {page.shared.length ? (
              <ul>
                {page.shared.map((finding, i) => (
                  <li key={`${finding}:${i}`}>{finding}</li>
                ))}
              </ul>
            ) : (
              <p>Nothing shared yet.</p>
            )}
            {page.shared_count > page.shared.length &&
              (page.shared_board ? (
                <details>
                  <summary>
                    +{page.shared_count - page.shared.length} more
                  </summary>
                  <ul>
                    {page.shared_board
                      .slice(page.shared.length)
                      .map((finding, i) => (
                        <li key={`${finding}:${i}`}>{finding}</li>
                      ))}
                  </ul>
                </details>
              ) : (
                <p>
                  +{page.shared_count - page.shared.length} on the shared board
                </p>
              ))}
          </section>
        )}
        {typeof page.find_count === "number" && (
          <p>Your finds · {page.find_count} in your notebook</p>
        )}
        {ending && page.questions_visible && (
          <section>
            <h4>At Last Call you must say</h4>
            <ul className="cf-brief-questions">
              {["Who", "Why", "How", "Proof"].map((question) => (
                <li key={question}>
                  {question}{" "}
                  <RedactionBar label={`${question} is redacted`} redacted />
                </li>
              ))}
            </ul>
          </section>
        )}
        {ending && page.tonight.length > 0 && (
          <section>
            <h4>Tonight</h4>
            <ul className="cf-brief-lineup">
              {page.tonight.map((game, i) => (
                <li key={`${game.game}:${i}`} className="cf-brief-game">
                  {game.game.replace(/-/g, " ")}{" "}
                  {game.prize > 0 && (
                    <SleuthToken
                      kind="prize"
                      count={game.prize}
                      label={game.prize === 1 ? "sleuth" : "sleuths"}
                      size="s"
                    />
                  )}
                </li>
              ))}
            </ul>
          </section>
        )}
        {typeof page.sleuths === "number" && page.questions_visible && (
          <p>
            Your sleuths{" "}
            <SleuthToken
              kind="balance"
              count={page.sleuths}
              label={`${page.sleuths} sleuths`}
            />
          </p>
        )}
      </article>
    </Folder>
  );
}

export function usePrivateCaseBrief(
  sessionId: string,
  getToken?: () => Promise<string>,
  live = false,
) {
  const [page, setPage] = useState<CaseBrief | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const revision = useRef(0);
  const writing = useRef(false);
  const api = useMemo(
    () => async (pin?: string) => {
      if (!getToken) return null;
      const response = await fetch(
        `/v1/sessions/${encodeURIComponent(sessionId)}/me/case-brief${pin ? "/pin" : ""}`,
        {
          method: pin ? "POST" : "GET",
          headers: {
            Authorization: `Bearer ${await getToken()}`,
            ...(pin ? { "Content-Type": "application/json" } : {}),
          },
          ...(pin ? { body: JSON.stringify({ cast_id: pin }) } : {}),
        },
      );
      if (!response.ok) throw new Error("Case brief unavailable");
      return (await response.json()) as CaseBrief | null;
    },
    [sessionId, getToken],
  );
  useEffect(() => {
    let current = true;
    const refresh = async () => {
      if (writing.current) return;
      const stamp = revision.current;
      try {
        const next = await api();
        if (current && stamp === revision.current) {
          setPage(next);
          setFailed(false);
        }
      } catch {
        if (current && stamp === revision.current) setFailed(true);
      }
    };
    void refresh();
    const timer = live ? setInterval(() => void refresh(), 1000) : undefined;
    return () => {
      current = false;
      if (timer !== undefined) clearInterval(timer);
    };
  }, [api, busy, live]);
  async function pin(id: string) {
    if (writing.current) return;
    writing.current = true;
    revision.current += 1;
    setBusy(true);
    try {
      setPage(await api(id));
      setFailed(false);
    } catch {
      setFailed(true);
    } finally {
      writing.current = false;
      setBusy(false);
    }
  }
  return { page, busy, failed, pin };
}

export function PrivateCaseBrief({
  sessionId,
  getToken,
}: {
  sessionId: string;
  getToken?: () => Promise<string>;
}) {
  const { page, busy, failed, pin } = usePrivateCaseBrief(
    sessionId,
    getToken,
    true,
  );
  return (
    <>
      {page && (
        <CaseBriefPage page={page} onPin={(id) => void pin(id)} busy={busy} />
      )}
      {failed && (
        <p role="status" className="sh-line">
          Reconnecting to the case file…
        </p>
      )}
    </>
  );
}
