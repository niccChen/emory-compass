/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import type { RankedRecord, SearchAction, SearchResponse } from "@/lib/types";

export const MAX_CONVERSATION_TURNS = 60;
const STORAGE_KEY = "compass.ask.conversation.v1";
const MAX_STORAGE_CHARACTERS = 1_500_000;

export type ConversationTurn = { query: string; response: SearchResponse; action?: SearchAction };
export type Conversation = { sessionId: string; turns: ConversationTurn[]; draft: string; selectedIds: string[]; results?: RankedRecord[] };

export function saveConversationHandoff(owner: string | null, snapshot: Conversation, historyId?: string): void {
  try { sessionStorage.setItem("compass.ask.handoff.v1", JSON.stringify({ owner, snapshot, historyId })); } catch { /* Current page stays usable. */ }
}

export function loadConversationHandoffEntry(owner: string | null): { snapshot: Conversation; historyId?: string } | null {
  try {
    const data = JSON.parse(sessionStorage.getItem("compass.ask.handoff.v1") || "null");
    if (!data || data.owner !== owner || !Array.isArray(data.snapshot?.turns)) return null;
    sessionStorage.removeItem("compass.ask.handoff.v1");
    return { snapshot: data.snapshot, historyId: typeof data.historyId === "string" ? data.historyId : undefined };
  } catch { return null; }
}

export function loadConversationHandoff(owner: string | null): Conversation | null {
  return loadConversationHandoffEntry(owner)?.snapshot || null;
}

export function clearGuestConversationCache(): void {
  sessionStorage.removeItem(STORAGE_KEY);
  sessionStorage.removeItem("compass.home.guest.active");
  const handoff = JSON.parse(sessionStorage.getItem("compass.ask.handoff.v1") || "null");
  if (handoff?.owner === null) sessionStorage.removeItem("compass.ask.handoff.v1");
}

export function getWorkingResults(turns: ConversationTurn[]): RankedRecord[] {
  return turns.reduce<RankedRecord[]>((previous, turn) => {
    if (turn.response.needs_clarification) return previous;
    if (!turn.response.results.length && turn.response.plan.intent !== "new_search") return previous;
    return turn.response.plan.intent === "compare_previous_results" && previous.length ? previous : turn.response.results;
  }, []);
}

// A failed or unavailable browser store must never prevent a search.
export function saveConversation(conversation: Conversation): void {
  try {
    const turns = conversation.turns.slice(-MAX_CONVERSATION_TURNS);
    let encoded = JSON.stringify({ version: 1, ...conversation, turns });
    while (encoded.length > MAX_STORAGE_CHARACTERS && turns.length > 1) {
      turns.shift();
      encoded = JSON.stringify({ version: 1, ...conversation, turns });
    }
    if (encoded.length <= MAX_STORAGE_CHARACTERS) sessionStorage.setItem(STORAGE_KEY, encoded);
  } catch { /* Private browsing and storage quotas can make persistence unavailable. */ }
}

export function loadConversation(): Conversation | null {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY);
    if (!raw || raw.length > MAX_STORAGE_CHARACTERS) return null;
    const value = JSON.parse(raw);
    if (value.version !== 1 || typeof value.sessionId !== "string" || !Array.isArray(value.turns)) return null;
    const turns = value.turns.slice(-MAX_CONVERSATION_TURNS).filter((turn: ConversationTurn) =>
      typeof turn?.query === "string" && typeof turn.response?.answer === "string"
      && typeof turn.response.session_id === "string" && turn.response.verification
      && Array.isArray(turn.response.results) && turn.response.results.every((item) => typeof item.record?.id === "string")
      && [turn.response.evidence, turn.response.alignment, turn.response.trace, turn.response.warnings].every(Array.isArray)
    ) as ConversationTurn[];
    const results: RankedRecord[] = Array.isArray(value.results) && value.results.every((item: RankedRecord) => typeof item.record?.id === "string")
      ? value.results.slice(0, 20) : getWorkingResults(turns);
    const ids = new Set(results.map((item) => item.record.id));
    return {
      sessionId: value.sessionId,
      turns,
      results,
      draft: typeof value.draft === "string" ? value.draft.slice(0, 4000) : "",
      selectedIds: Array.isArray(value.selectedIds) ? [...new Set<string>(value.selectedIds.filter((id: unknown) => typeof id === "string" && ids.has(id)))].slice(0, 4) : [],
    };
  } catch { return null; }
}

export function safeSourceUrl(value: string | null | undefined): string | null {
  if (!value) return null;
  try {
    const url = new URL(value);
    return ["https:", "http:"].includes(url.protocol) && !url.username && !url.password ? url.href : null;
  } catch { return null; }
}
