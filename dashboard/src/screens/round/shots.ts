// A staged story is a sequence of shots: each line names a scene to draw and how
// long it holds. The engine decides both; a screen only draws the shot the
// phase's clock has reached, so the TV, a phone and a reloaded TV agree.

import { useEffect, useRef, useState } from "react";
import type { RoundState } from "../../api/round";
import type { CaseBrief } from "../briefing/CaseBriefPage";

export interface PhonePanel {
  note?: string;
  title: string;
  text?: string;
  action?: string;
}

export interface SceneData {
  label?: string;
  body?: string;
  mark?: string;
  flushes?: number;
  rooms?: Array<{ floor: string; name: string; active?: boolean }>;
  slots?: string[];
  sleuths?: number;
  phone?: PhonePanel;
  interactive?: boolean;
  teaching_stage?: number;
  mute_old_voice?: boolean;
}

export interface PublicResponse {
  label: string;
  finding?: string;
  options?: Record<string, string>;
  picks?: Array<{ name: string; option: string | null }>;
  correct_option?: string | null;
  kind?: "single" | "repeat" | "summary";
  winners?: string[];
  tied?: boolean;
  reward?: number;
  count?: number;
  correct_count?: number;
  response_count?: number;
  reaction?: string | null;
}

export interface Shot {
  text: string;
  speaker: string | null;
  sceneId: string;
  data: SceneData;
  ms: number;
  // How long the line's recorded voice lasts, if it has one.
  voiceMs?: number | null;
  voiceRate?: number;
  publicResponses?: PublicResponse[];
  caseBrief?: CaseBrief | null;
  caption?: string;
}

// The shots, or none when these lines are not staged.
export function readShots(raw: Array<Record<string, unknown>>): Shot[] {
  const shots: Shot[] = [];
  for (const line of raw) {
    const hints = (line.hints ?? {}) as {
      scene_id?: unknown;
      scene_data?: unknown;
      duration_ms?: unknown;
      voice_ms?: unknown;
      voice_rate?: unknown;
    };
    if (
      typeof line.text !== "string" ||
      typeof hints.scene_id !== "string" ||
      typeof hints.duration_ms !== "number"
    ) {
      return [];
    }
    shots.push({
      text: line.text,
      speaker: typeof line.speaker === "string" ? line.speaker : null,
      sceneId: hints.scene_id,
      data: (hints.scene_data ?? {}) as SceneData,
      ms: hints.duration_ms,
      voiceMs: typeof hints.voice_ms === "number" ? hints.voice_ms : null,
      voiceRate: typeof hints.voice_rate === "number" ? hints.voice_rate : 1,
      publicResponses: (line.public_responses ?? []) as PublicResponse[],
      caseBrief: (line.case_brief ?? null) as CaseBrief | null,
      caption: typeof line.caption === "string" ? line.caption : undefined,
    });
  }
  return shots;
}

export interface Showing {
  shot: Shot;
  index: number;
  // When this shot began by the phase's clock, so a screen that joins part-way
  // knows how much of it has gone.
  startedAt?: number;
}

export function isPracticeMapShot(shot: Shot | undefined): boolean {
  return Boolean(shot?.sceneId === "map" && shot.data.interactive);
}

// How far into the story the phase's clock already is, in milliseconds.
function alreadyPlayed(total: number, secondsLeft: number | null): number {
  if (secondsLeft === null) return 0;
  return Math.max(0, total - secondsLeft * 1000);
}

export function useShot(shots: Shot[], round: RoundState): Showing | null {
  const ends: number[] = [];
  let total = 0;
  for (const shot of shots) ends.push((total += shot.ms));
  // Read once per visit, and again after a resume, so polling cannot jitter it.
  const key = `${round.phaseEntry}:${round.status}:${total}`;
  const start = useRef<{ key: string; at: number } | null>(null);
  if (start.current?.key !== key) {
    const played = alreadyPlayed(total, round.secondsLeft);
    start.current = { key, at: Date.now() - played };
  }
  const elapsed = Date.now() - start.current.at;
  const found = ends.findIndex((end) => elapsed < end);
  const index = found < 0 ? shots.length - 1 : found;

  const [turn, setTurn] = useState(0);
  useEffect(() => {
    if (index < 0 || index >= shots.length - 1) return undefined;
    const wait = ends[index] - (Date.now() - start.current!.at);
    const timer = setTimeout(
      () => setTurn((n) => n + 1),
      Math.max(0, wait) + 10,
    );
    return () => clearTimeout(timer);
  }, [key, index, turn]);

  if (index < 0) return null;
  const startedAt = start.current.at + (index > 0 ? ends[index - 1] : 0);
  return { shot: shots[index], index, startedAt };
}
