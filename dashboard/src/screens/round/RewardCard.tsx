// Screen 12: read saved rewards from the player's menu. Live reward messages
// may be missed, so phase changes and successful choices start a menu read.
// The card is a passing notice: it closes after the reading time, and a new
// phase clears it (#658).

import { useEffect, useState } from "react";

import { usePlayerApi } from "../../api/usePlayerApi";
import type { RoundState } from "../../api/round";
import { copy } from "../../shell/copy";
import { dwellMs } from "./pages";

interface RewardCardProps {
  sessionId: string;
  getToken: () => Promise<string>;
  round: RoundState;
  choiceRevision: number;
}

function readAcknowledged(sessionId: string): Set<string> {
  try {
    const value = window.localStorage.getItem(`nightcap:rewards:${sessionId}`);
    const parsed: unknown = value ? JSON.parse(value) : [];
    return new Set(
      Array.isArray(parsed)
        ? parsed.filter((id) => typeof id === "string")
        : [],
    );
  } catch {
    return new Set();
  }
}

// The phase each card was first shown in, so it stays cleared after a later
// phase even if this component was away (menu open, reload) when it changed.
function readShownIn(sessionId: string): Record<string, number> {
  try {
    const value = window.localStorage.getItem(
      `nightcap:rewards-shown:${sessionId}`,
    );
    const parsed: unknown = value ? JSON.parse(value) : {};
    return parsed && typeof parsed === "object"
      ? (parsed as Record<string, number>)
      : {};
  } catch {
    return {};
  }
}

function save(key: string, value: unknown) {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Losing this per-phone convenience only means the card may recur.
  }
}

export default function RewardCard(props: RewardCardProps) {
  const api = usePlayerApi(props.sessionId, props.getToken);
  const [rewards, setRewards] = useState<Array<{ grantId: string }>>([]);
  const [remaining, setRemaining] = useState<number | null>(null);
  const [acknowledged, setAcknowledged] = useState(() =>
    readAcknowledged(props.sessionId),
  );
  const [shownIn] = useState(() => readShownIn(props.sessionId));

  useEffect(() => {
    let cancelled = false;
    let retry: ReturnType<typeof setTimeout> | undefined;
    const readMenu = async () => {
      try {
        const menu = await api.menu();
        if (cancelled) return;
        setRewards(menu.rewards);
        setRemaining(menu.remainingBudget);
      } catch {
        if (!cancelled) retry = setTimeout(() => void readMenu(), 1000);
      }
    };
    void readMenu();
    return () => {
      cancelled = true;
      if (retry !== undefined) clearTimeout(retry);
    };
  }, [api, props.round.phase, props.round.phaseEntry, props.choiceRevision]);

  const phaseEntry = props.round.phaseEntry ?? 0;
  const reward = rewards.find(
    (item) =>
      !acknowledged.has(item.grantId) &&
      (shownIn[item.grantId] ?? phaseEntry) === phaseEntry,
  );
  const showCard = reward && remaining !== null;
  const shownId = showCard ? reward.grantId : null;

  function acknowledge(grantId: string) {
    setAcknowledged((current) => {
      const next = new Set(current).add(grantId);
      save(`nightcap:rewards:${props.sessionId}`, [...next]);
      return next;
    });
  }

  useEffect(() => {
    if (shownId === null) return;
    shownIn[shownId] = phaseEntry;
    save(`nightcap:rewards-shown:${props.sessionId}`, shownIn);
    const close = setTimeout(
      () => acknowledge(shownId),
      dwellMs(copy.round.earnedInvestigation.length),
    );
    return () => clearTimeout(close);
  }, [shownId]);

  return (
    <section className={showCard ? "rd-reward-card" : "rd-reward-announcement"}>
      <div role="status" aria-live="polite">
        {showCard && (
          <div key={reward.grantId}>
            <p>{copy.round.earnedInvestigation}</p>
            <p className="sh-line">{copy.round.left(remaining)}</p>
          </div>
        )}
      </div>
      {showCard && (
        <button
          type="button"
          className="sh-button"
          onClick={() => acknowledge(reward.grantId)}
        >
          {copy.round.ok}
        </button>
      )}
    </section>
  );
}
