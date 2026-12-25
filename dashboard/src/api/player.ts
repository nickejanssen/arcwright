// A phone's reads and sends in a round: its menu, a choice, ready, and what it
// holds. Each is one call to an existing engine route with this seat's
// sign-in, the same pattern as controls.ts. The engine decides what is on the
// menu, what a choice costs, what is left and whether a send is allowed; this
// file only carries it. The TV never uses this file.

import { ApiError } from "./lobby";

// A found object: its name and the key of its small drawing. Never its text.
export interface FoundObject {
  conceptId: string;
  label: string;
  // A few words for the pin and the TV; null when the case gives none.
  name: string | null;
  drawing: string | null;
}

export interface MenuItem {
  // Needed to send a choice. Never shown.
  opportunityId: string;
  subjectId: string;
  subjectKind: string;
  subjectLabel: string;
  subjectName: string | null;
  label: string;
  cost: number;
  taken: boolean;
  // Where the subject sits on the site plan, in percent; null when it is not
  // on the plan and is listed beside it.
  plan: { x: number; y: number; number: number } | null;
  // What this player found here; empty until they have taken it.
  found: FoundObject[];
  // Whether this player has shown the finding to the room.
  shared: boolean;
  // True when taking this opens a conversation with the subject.
  talks: boolean;
  visitedByAnyone?: boolean;
}

// A place the round offers that this player cannot open yet: it needs a find
// first. It wears its number on the plan like any other.
export interface LockedPlace {
  subjectId: string;
  subjectKind: string;
  subjectLabel: string;
  subjectName: string | null;
  x: number;
  y: number;
  number: number;
  opensRound?: number | null;
}

export interface Menu {
  open: boolean;
  // The route's number. The screens print it and never work it out.
  remainingBudget: number;
  // In the order the route gave.
  items: MenuItem[];
  lockedPlaces: LockedPlace[];
  // Every place on the round's plan, open or locked, by subject ID in the order
  // of their numbers. Screens list places in this order and never sort.
  planOrder: string[];
  // IDs are used only to acknowledge a reward in this browser. Never display.
  rewards: Array<{ grantId: string }>;
}

export interface Choice {
  choiceId: string;
  opportunityId: string;
  content: string;
  cost: number;
  firstTime: boolean;
  replayed: boolean;
  remainingBudget: number;
  found: FoundObject[];
}

// One thing said in a conversation, in order: a question and the reply, or a
// finding shown and what the subject made of it.
export interface Exchange {
  kind: "question" | "show";
  prompt: string;
  reply: string;
  // For a shown finding: whether the subject reacted.
  caught: boolean | null;
  // For a shown finding: the key of its drawing, if it has one.
  drawing: string | null;
  found: FoundObject[];
}

export interface ConversationQuestion {
  opportunityId: string;
  label: string;
}

export interface Conversation {
  open: boolean;
  subjectId: string;
  subjectLabel: string;
  subjectName: string | null;
  openerId: string;
  openerLabel: string;
  openerCost: number;
  started: boolean;
  greeting: string | null;
  exchanges: Exchange[];
  questions: ConversationQuestion[];
  // This player has not yet shown a finding in this conversation.
  canShow: boolean;
  // The findings this player holds and may show.
  showOptions: FoundObject[];
  remainingBudget: number;
}

export interface ShowResult {
  conceptId: string;
  caught: boolean;
  line: string;
  found: FoundObject[];
}

export interface Holding {
  conceptId: string;
  label: string;
  text: string;
  // The subject it was found from; null for what the player held at the start.
  foundFrom: string | null;
  // What kind of subject that was, "person" or "place"; null with foundFrom.
  foundKind: string | null;
  roundTitle: string | null;
  roundNumber: number | null;
}

export interface PlayerApi {
  menu(): Promise<Menu>;
  choose(
    choiceId: string,
    opportunityId: string,
    phaseEntry?: number,
  ): Promise<Choice>;
  // Shows what this player found at one place to the room's plan.
  share(opportunityId: string): Promise<void>;
  // This player's conversation with one subject.
  conversation(subjectId: string): Promise<Conversation>;
  // Shows one finding in a conversation. One per conversation.
  showFinding(subjectId: string, conceptId: string): Promise<ShowResult>;
  // Marks this player ready for the visit to the phase it saw. Resolves with
  // the phase entry the engine reports, which differs when the round moved on
  // (nothing was saved then).
  ready(phaseEntry: number): Promise<{ phaseEntry: number }>;
  holdings(): Promise<Holding[]>;
  // The words for each thing held, by its ID. The ID is never shown.
  heldLabels(): Promise<Map<string, string>>;
}

interface MenuWire {
  open: boolean;
  remaining_budget: number;
  rewards?: Array<{ grant_id: string }>;
  plan_order?: string[];
  locked_places?: Array<{
    subject_id: string;
    subject_kind: string;
    subject_label: string;
    subject_name?: string | null;
    plan_x: number;
    plan_y: number;
    plan_number: number;
    opens_round?: number | null;
  }>;
  items: Array<{
    opportunity_id: string;
    subject_id: string;
    subject_kind: string;
    subject_label: string;
    subject_name?: string | null;
    label: string;
    cost: number;
    taken: boolean;
    plan_x?: number | null;
    plan_y?: number | null;
    plan_number?: number | null;
    found?: FoundWire[];
    shared?: boolean;
    talks?: boolean;
    visited_by_anyone?: boolean | null;
  }>;
}

interface ConversationWire {
  open: boolean;
  subject_id: string;
  subject_label: string;
  subject_name?: string | null;
  opener_id: string;
  opener_label: string;
  opener_cost: number;
  started: boolean;
  greeting?: string | null;
  exchanges: Array<{
    kind: "question" | "show";
    prompt: string;
    reply: string;
    caught?: boolean | null;
    drawing?: string | null;
    found?: FoundWire[];
  }>;
  questions: Array<{ opportunity_id: string; label: string }>;
  can_show: boolean;
  show_options: FoundWire[];
  remaining_budget: number;
}

interface ShowWire {
  concept_id: string;
  caught: boolean;
  line: string;
  found?: FoundWire[];
}

interface FoundWire {
  concept_id: string;
  label: string;
  name?: string | null;
  drawing?: string | null;
}

function foundFrom(wire: FoundWire[] | undefined): FoundObject[] {
  return (wire ?? []).map((f) => ({
    conceptId: f.concept_id,
    label: f.label,
    name: f.name ?? null,
    drawing: f.drawing ?? null,
  }));
}

interface ChoiceWire {
  choice_id: string;
  opportunity_id: string;
  content: string;
  cost: number;
  first_time: boolean;
  replayed: boolean;
  remaining_budget: number;
  found?: FoundWire[];
}

interface HoldingsWire {
  concepts: Array<{
    concept_id: string;
    label: string;
    text: string;
    found_from?: string | null;
    found_kind?: string | null;
    found_in_round_title?: string | null;
    found_in_round_number?: number | null;
  }>;
}

export function createPlayerApi(
  sessionId: string,
  getToken: () => Promise<string>,
  fetcher: typeof fetch = fetch,
): PlayerApi {
  const base = `/v1/sessions/${encodeURIComponent(sessionId)}/me`;

  async function call<T>(path: string, body?: unknown): Promise<T> {
    const token = await getToken();
    const res = await fetcher(`${base}${path}`, {
      method: body === undefined ? "GET" : "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      },
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    });
    if (!res.ok) {
      throw new ApiError(`Request failed: ${res.status}`, res.status);
    }
    return (await res.json()) as T;
  }

  return {
    async menu() {
      const wire = await call<MenuWire>("/menu");
      return {
        open: wire.open,
        remainingBudget: wire.remaining_budget,
        rewards: (wire.rewards ?? []).map((reward) => ({
          grantId: reward.grant_id,
        })),
        items: wire.items.map((i) => ({
          opportunityId: i.opportunity_id,
          subjectId: i.subject_id,
          subjectKind: i.subject_kind,
          subjectLabel: i.subject_label,
          subjectName: i.subject_name ?? null,
          label: i.label,
          cost: i.cost,
          taken: i.taken,
          plan:
            typeof i.plan_x === "number" &&
            typeof i.plan_y === "number" &&
            typeof i.plan_number === "number"
              ? { x: i.plan_x, y: i.plan_y, number: i.plan_number }
              : null,
          found: foundFrom(i.found),
          shared: Boolean(i.shared),
          talks: Boolean(i.talks),
          visitedByAnyone: i.visited_by_anyone ?? undefined,
        })),
        planOrder: wire.plan_order ?? [],
        lockedPlaces: (wire.locked_places ?? []).map((p) => ({
          subjectId: p.subject_id,
          subjectKind: p.subject_kind,
          subjectLabel: p.subject_label,
          subjectName: p.subject_name ?? null,
          x: p.plan_x,
          y: p.plan_y,
          number: p.plan_number,
          opensRound: p.opens_round,
        })),
      };
    },
    async choose(choiceId, opportunityId, phaseEntry) {
      const wire = await call<ChoiceWire>("/choices", {
        choice_id: choiceId,
        opportunity_id: opportunityId,
        phase_entry: phaseEntry,
      });
      return {
        choiceId: wire.choice_id,
        opportunityId: wire.opportunity_id,
        content: wire.content,
        cost: wire.cost,
        firstTime: wire.first_time,
        replayed: wire.replayed,
        remainingBudget: wire.remaining_budget,
        found: foundFrom(wire.found),
      };
    },
    async share(opportunityId) {
      await call<unknown>("/share", { opportunity_id: opportunityId });
    },
    async conversation(subjectId) {
      const wire = await call<ConversationWire>(
        `/conversation/${encodeURIComponent(subjectId)}`,
      );
      return {
        open: wire.open,
        subjectId: wire.subject_id,
        subjectLabel: wire.subject_label,
        subjectName: wire.subject_name ?? null,
        openerId: wire.opener_id,
        openerLabel: wire.opener_label,
        openerCost: wire.opener_cost,
        started: wire.started,
        greeting: wire.greeting ?? null,
        exchanges: wire.exchanges.map((e) => ({
          kind: e.kind,
          prompt: e.prompt,
          reply: e.reply,
          caught: e.caught ?? null,
          drawing: e.drawing ?? null,
          found: foundFrom(e.found),
        })),
        questions: wire.questions.map((q) => ({
          opportunityId: q.opportunity_id,
          label: q.label,
        })),
        canShow: wire.can_show,
        showOptions: foundFrom(wire.show_options),
        remainingBudget: wire.remaining_budget,
      };
    },
    async showFinding(subjectId, conceptId) {
      const wire = await call<ShowWire>("/conversation/show", {
        subject_id: subjectId,
        concept_id: conceptId,
      });
      return {
        conceptId: wire.concept_id,
        caught: wire.caught,
        line: wire.line,
        found: foundFrom(wire.found),
      };
    },
    async ready(phaseEntry) {
      const wire = await call<{ phase_entry: number }>("/ready", {
        phase_entry: phaseEntry,
      });
      return { phaseEntry: wire.phase_entry };
    },
    async holdings() {
      const wire = await call<HoldingsWire>("/holdings");
      return wire.concepts.map((c) => ({
        conceptId: c.concept_id,
        label: c.label,
        text: c.text,
        foundFrom: c.found_from ?? null,
        foundKind: c.found_kind ?? null,
        roundTitle: c.found_in_round_title ?? null,
        roundNumber: c.found_in_round_number ?? null,
      }));
    },
    async heldLabels() {
      const wire = await call<HoldingsWire>("/holdings");
      return new Map(wire.concepts.map((c) => [c.concept_id, c.label]));
    },
  };
}

export interface ChoiceAttempt {
  choiceId: string;
  opportunityId: string;
}

// randomUUID needs a secure page; a phone on a plain http address still has
// getRandomValues, so the ID is built from that when it is missing.
export function newChoiceId(): string {
  const webCrypto = globalThis.crypto;
  if (typeof webCrypto?.randomUUID === "function") {
    return webCrypto.randomUUID();
  }
  const bytes = new Uint8Array(16);
  webCrypto.getRandomValues(bytes);
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join(
    "",
  );
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

// Gives each send of a choice its ID. The ID is made when the player taps and
// kept until the engine answers (even with a refusal), so a send that was lost
// on the way is resent with the same ID and the engine records one effect
// (spec 0093: a repeated ID has one effect). The next tap, on any item, is a
// new choice and gets a new ID.
export function createChoiceTracker(makeId: () => string = newChoiceId) {
  let pending: ChoiceAttempt | null = null;
  return {
    attempt(opportunityId: string): ChoiceAttempt {
      if (pending && pending.opportunityId === opportunityId) return pending;
      pending = { choiceId: makeId(), opportunityId };
      return pending;
    },
    // The engine answered: the next tap starts a new choice.
    answered(): void {
      pending = null;
    },
  };
}
