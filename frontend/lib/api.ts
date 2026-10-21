import type { AiStatus, OpportunityRecord, SearchOptions, SearchResponse } from "@/lib/types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export async function getCatalog(): Promise<OpportunityRecord[]> {
  const response = await fetch(`${API_BASE}/api/catalog`, { cache: "no-store" });
  if (!response.ok) throw new Error("Compass catalog is unavailable.");
  return response.json();
}

export async function getAiStatus(): Promise<AiStatus> {
  const response = await fetch(`${API_BASE}/api/ai/status`, { cache: "no-store" });
  if (!response.ok) throw new Error("Compass status is unavailable.");
  return response.json();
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
    throw new Error(typeof error?.detail === "string" ? error.detail : "Compass could not complete this search.");
  }
  return response.json();
}
