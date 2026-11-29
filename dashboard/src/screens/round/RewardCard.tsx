// Screen 12: read saved rewards from the player's menu. Live reward messages
// may be missed, so phase changes and successful choices start a menu read.

import { useEffect, useState } from "react";

import { usePlayerApi } from "../../api/usePlayerApi";
import type { RoundState } from "../../api/round";
import { copy } from "../../shell/copy";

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

export default function RewardCard(props: RewardCardProps) {
  const api = usePlayerApi(props.sessionId, props.getToken);
  const [rewards, setRewards] = useState<Array<{ grantId: string }>>([]);
  const [remaining, setRemaining] = useState<number | null>(null);
  const [acknowledged, setAcknowledged] = useState(() =>
    readAcknowledged(props.sessionId),
  );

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

  const reward = rewards.find((item) => !acknowledged.has(item.grantId));
  const showCard = reward && remaining !== null;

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
          onClick={() => {
            const next = new Set(acknowledged);
            next.add(reward.grantId);
            try {
              window.localStorage.setItem(
                `nightcap:rewards:${props.sessionId}`,
                JSON.stringify([...next]),
              );
            } catch {
              // Losing this per-phone convenience only means the card may recur.
            }
            setAcknowledged(next);
          }}
        >
          {copy.round.ok}
        </button>
      )}
    </section>
  );
}
