// A rules card: what a timed phase asks of a player, and a short demonstration
// for the TV. A mini-game's card lives in its own package
// (client/briefing.json); the report's is in the dashboard's copy.

import { useEffect, useState } from "react";
import type { RoundBriefing } from "../../api/round";
import { copy } from "../../shell/copy";

export interface BriefingCard {
  title: string;
  hostLine: string;
  // What the winner gets, shown as the game is announced.
  prize?: string;
  rules: readonly string[];
  demo: {
    prompt: string;
    options: readonly string[];
    // The option the demonstration ends on.
    answer: number;
    steps: readonly string[];
    // Draw the options as the lettered, shaped tiles the game itself uses.
    shapes?: boolean;
  };
}

export type LoadBriefing = (
  gameId: string,
  definitionVersion: string,
) => Promise<unknown>;

function isText(value: unknown): value is string {
  return typeof value === "string" && value !== "";
}

function isTextList(value: unknown): value is string[] {
  return Array.isArray(value) && value.length > 0 && value.every(isText);
}

// A package's file, checked: a card that is not whole is not shown in part.
export function readCard(raw: unknown): BriefingCard | null {
  const card = raw as Record<string, unknown> | null;
  const demo = card?.demo as Record<string, unknown> | undefined;
  if (
    !card ||
    !demo ||
    !isText(card.title) ||
    !isText(card.host_line) ||
    !isTextList(card.rules) ||
    !isText(demo.prompt) ||
    !isTextList(demo.options) ||
    !isTextList(demo.steps) ||
    typeof demo.answer !== "number" ||
    demo.options[demo.answer] === undefined
  ) {
    return null;
  }
  return {
    title: card.title,
    hostLine: card.host_line,
    ...(isText(card.prize) ? { prize: card.prize } : {}),
    rules: card.rules,
    demo: {
      prompt: demo.prompt,
      options: demo.options,
      answer: demo.answer,
      steps: demo.steps,
      ...(demo.shapes === true ? { shapes: true } : {}),
    },
  };
}

const loadFromPackage: LoadBriefing = async (gameId) => {
  const bindings = await import("../../mini-games/registry-bindings.js");
  return bindings.loadPackageBriefing(gameId);
};

export type CardState = BriefingCard | "loading" | "missing";

export function useBriefingCard(
  briefing: RoundBriefing | null | undefined,
  load: LoadBriefing = loadFromPackage,
): CardState {
  const gameId = briefing?.gameId ?? null;
  const version = briefing?.definitionVersion ?? "";
  const [card, setCard] = useState<CardState>("loading");

  useEffect(() => {
    if (gameId === null) return undefined;
    let cancelled = false;
    setCard("loading");
    load(gameId, version)
      .then((raw) => {
        if (!cancelled) setCard(readCard(raw) ?? "missing");
      })
      .catch(() => {
        if (!cancelled) setCard("missing");
      });
    return () => {
      cancelled = true;
    };
    // The loader is the same function for the life of a screen.
  }, [gameId, version]);

  return gameId === null ? copy.briefing.lastCall : card;
}
