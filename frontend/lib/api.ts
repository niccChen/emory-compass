/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import type { AiStatus, OpportunityRecord, SearchOptions, SearchResponse } from "@/lib/types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export async function getCatalog(options: { includeExpired?: boolean } = {}): Promise<OpportunityRecord[]> {
  const response = await fetch(`${API_BASE}/api/catalog${options.includeExpired ? "?include_expired=true" : ""}`, { cache: "no-store" });
  if (!response.ok) throw new Error("Compass catalog is unavailable.");
  return response.json();
}

export async function getAiStatus(): Promise<AiStatus> {
  const response = await fetch(`${API_BASE}/api/ai/status`, { cache: "no-store" });
  if (!response.ok) throw new Error("Compass status is unavailable.");
  return response.json();
}

export class SearchApiError extends Error {
  constructor(message: string, readonly status: number, readonly code?: string) { super(message); }
}

/** Retry only a pre-execution expired-session response, once, with restored IDs. */
export async function searchWithRecovery(query: string, sessionId: string, options: SearchOptions,
  restore: () => Promise<string>, isCurrent: () => boolean): Promise<SearchResponse> {
  try { return await searchCompass(query, sessionId, options); }
  catch (error) {
    if (!(error instanceof SearchApiError) || error.status !== 409 || error.code !== "search_session_expired"
        || !sessionId || options.action === "new_search" || !isCurrent()) throw error;
    const restored = await restore();
    if (!isCurrent()) throw new Error("Conversation changed while restoring search context.");
    return searchCompass(query, restored, options);
  }
}

export async function searchCompass(query: string, sessionId: string, options: SearchOptions = {}): Promise<SearchResponse> {
  const response = await fetch(`${API_BASE}/api/search`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, session_id: sessionId, top_k: 5, ...options }),
    signal: AbortSignal.timeout(120_000),
  });
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    const detail = error?.detail;
    throw new SearchApiError(typeof detail === "string" ? detail : typeof detail?.message === "string"
      ? detail.message : "Compass could not complete this search.", response.status,
      typeof detail?.code === "string" ? detail.code : undefined);
  }
  return response.json();
}

export async function restoreSearch(recordIds: string[], comparedIds: string[], lastQuery: string, clarificationQuery = ""): Promise<string> {
  const response = await fetch(`${API_BASE}/api/search/restore`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ record_ids: recordIds, compared_ids: comparedIds, last_query: lastQuery, clarification_query: clarificationQuery }),
    signal: AbortSignal.timeout(15_000),
  });
  if (!response.ok) throw new Error("Could not restore search context. Your conversation is still saved; try again.");
  return (await response.json()).session_id;
}
