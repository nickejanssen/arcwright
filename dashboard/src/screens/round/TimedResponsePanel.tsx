import { useEffect, useMemo, useRef, useState } from "react";
import Folder from "../../shell/Folder";
import SitePlan from "./SitePlan";
import SleuthToken from "../../shell/SleuthToken";
import { newChoiceId } from "../../api/player";

interface ResponseAction {
  id: string;
  label: string;
  options: Record<string, string>;
  count: number;
  cost: number;
  remaining_ms?: number;
  selected: string | null;
  open: boolean;
}

interface ResponseView {
  responses: ResponseAction[];
  findings: string[];
  balance?: number | null;
  feedback?: Array<{ label: string; matched: boolean }>;
  completed?: Array<{ label: string; selection: string }>;
  earned?: Array<{ id: string; amount: number }>;
}

export default function TimedResponsePanel({
  sessionId,
  phaseEntry,
  getToken,
}: {
  sessionId: string;
  phaseEntry: number;
  getToken: () => Promise<string>;
}) {
  const [view, setView] = useState<ResponseView | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const [refused, setRefused] = useState<string | null>(null);
  const current = useRef(true);
  const pending = useRef(false);
  const version = useRef(0);
  const api = useMemo(() => {
    const path = `/v1/sessions/${encodeURIComponent(sessionId)}/me/timed-responses`;
    return async (body?: object) => {
      const token = await getToken();
      const response = await fetch(path, {
        method: body ? "POST" : "GET",
        headers: {
          Authorization: `Bearer ${token}`,
          ...(body ? { "Content-Type": "application/json" } : {}),
        },
        ...(body ? { body: JSON.stringify(body) } : {}),
      });
      if (response.status === 409) {
        const detail = (await response.json().catch(() => ({}))) as {
          detail?: { code?: string; message?: string };
        };
        const message =
          detail.detail?.code === "session_paused" ||
          detail.detail?.message === "session is paused"
            ? "The game is paused."
            : detail.detail?.code === "timed_response_recorded"
              ? "Your choice is already saved."
              : detail.detail?.code === "timed_response_limit"
                ? "Your race taps are recorded."
                : "Time is up for that action.";
        throw new ResponseRefused(message);
      }
      if (!response.ok) throw new Error(`Timed response: ${response.status}`);
      return (await response.json()) as ResponseView;
    };
  }, [sessionId, getToken]);

  useEffect(() => {
    current.current = true;
    let active = true;
    const refresh = async () => {
      if (pending.current) return;
      const stamp = version.current;
      try {
        const next = await api();
        if (active && stamp === version.current) {
          setView(next);
          setFailed(false);
        }
      } catch {
        if (active && stamp === version.current) setFailed(true);
      }
    };
    void refresh();
    const timer = setInterval(() => void refresh(), 750);
    return () => {
      active = false;
      current.current = false;
      clearInterval(timer);
    };
  }, [api, phaseEntry]);

  async function send(responseId: string, option: string) {
    if (pending.current) return;
    pending.current = true;
    version.current += 1;
    setBusy(true);
    setRefused(null);
    try {
      const next = await api({
        phase_entry: phaseEntry,
        response_id: responseId,
        option,
        request_id: newChoiceId(),
      });
      if (current.current) setView(next);
    } catch (error) {
      if (current.current) {
        if (error instanceof ResponseRefused) setRefused(error.message);
        else setFailed(true);
      }
    } finally {
      pending.current = false;
      if (current.current) setBusy(false);
    }
  }

  return (
    <Folder tab="Practice case" tone="plum">
      {typeof view?.balance === "number" && (
        <strong>
          {view.balance} practice {view.balance === 1 ? "sleuth" : "sleuths"}
        </strong>
      )}
      {view?.responses.map((action) => (
        <div className="rd-practice-action" key={action.id}>
          <div className="rd-practice-action-head">
            <strong>{action.label}</strong>
            {action.open && typeof action.remaining_ms === "number" && (
              <span aria-label="Time left">
                {Math.ceil(action.remaining_ms / 1000)} s
              </span>
            )}
          </div>
          {action.id === "investigate" ? (
            <SitePlan
              pins={Object.entries(action.options).map(
                ([id, label], index) => ({
                  id,
                  name: label,
                  label,
                  number: index + 1,
                  x: 0,
                  y: 0,
                  drawings: [],
                  found: action.selected === id,
                  price:
                    action.selected === id
                      ? { kind: "done" }
                      : { kind: "price", cost: action.cost },
                }),
              )}
              disabled={busy || !action.open}
              onPick={(id) => void send(action.id, id)}
            />
          ) : (
            <div className="rd-practice-options">
              {Object.entries(action.options).map(([value, label]) => (
                <button
                  key={value}
                  type="button"
                  className="sh-button"
                  disabled={busy || !action.open}
                  aria-pressed={action.selected === value}
                  onClick={() => void send(action.id, value)}
                >
                  {label}
                </button>
              ))}
            </div>
          )}
          {action.count > 0 && (
            <p className="sh-line">{action.open ? action.count : "Recorded"}</p>
          )}
        </div>
      ))}
      {view?.findings.map((finding) => (
        <p key={finding} className="sh-line">
          Notebook · {finding}
        </p>
      ))}
      {view?.feedback?.map((result) => (
        <p key={result.label} className="sh-line">
          {result.matched ? "You got it right." : "Your pick was different."}
        </p>
      ))}
      {view?.earned?.map((reward) => (
        <div key={reward.id} className="rd-practice-reward" role="status">
          <SleuthToken
            count={reward.amount}
            kind="prize"
            label="Practice sleuth earned"
          />
        </div>
      ))}
      {!!view?.completed?.length && (
        <details>
          <summary>Your practice notes ({view.completed.length})</summary>
          {view.completed.map((item) => (
            <p key={item.label}>
              {item.label}: {item.selection}
            </p>
          ))}
        </details>
      )}
      {failed && (
        <p className="sh-line" role="status">
          Reconnecting to the case file…
        </p>
      )}
      {refused && (
        <p className="sh-line" role="status">
          {refused}
        </p>
      )}
    </Folder>
  );
}

class ResponseRefused extends Error {}
