/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import { supabase } from "@/lib/supabase";
import { clearGuestConversationCache, MAX_CONVERSATION_TURNS } from "@/lib/compass-conversation";
import type { Conversation } from "@/lib/compass-conversation";

export type HistoryEntry = { id: string; title: string; updatedAt: string; archived: boolean };
type LocalEntry = HistoryEntry & { snapshot: Conversation; importOwner?: string; importId?: string };
const KEY = "compass.ask.history.v1";
const rescued = new Map<string, LocalEntry>();
const revisions = new Map<string, string>();
const revisionKey = (owner: string, id: string) => `${owner}:${id}`;
export class ConversationConflictError extends Error {
  constructor() { super("This conversation changed in another tab. Keep your draft as a copy, or reload the latest version."); }
}


function local(): LocalEntry[] {
  const raw = localStorage.getItem(KEY);
  if (!raw) return [];
  const rows = JSON.parse(raw);
  if (!Array.isArray(rows) || rows.some(row => !row || typeof row.id !== "string" || !row.snapshot))
    throw new Error("Conversation history could not be read. The original browser data has been kept.");
  return rows;
}

export async function listHistory(owner: string | null): Promise<HistoryEntry[]> {
  if (!owner) return local().filter(r => !r.importOwner).sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
  const { data, error } = await supabase!.from("conversations").select("id,title,updated_at,archived").eq("user_id", owner).order("updated_at", { ascending: false });
  if (error) throw new Error("Could not load account conversations: " + error.message);
  return (data || []).map(r => {
    const key = revisionKey(owner, r.id);
    if (!revisions.has(key)) revisions.set(key, r.updated_at);
    return { id: r.id, title: r.title, updatedAt: r.updated_at, archived: r.archived };
  });
}

export async function readHistory(owner: string | null, id: string): Promise<Conversation> {
  if (!owner) {
    const entry = local().find(r => r.id === id && !r.importOwner);
    if (!entry) throw new Error("Conversation no longer exists.");
    return entry.snapshot;
  }
  const { data, error } = await supabase!.from("conversations").select("snapshot,updated_at").eq("user_id", owner).eq("id", id).single();
  if (error) throw new Error(error.message);
  revisions.set(revisionKey(owner, id), data.updated_at);
  return data.snapshot as Conversation;
}

export async function writeHistory(owner: string | null, id: string, snapshot: Conversation): Promise<HistoryEntry> {
  const entry = { id, title: (snapshot.turns[0]?.query || snapshot.draft || "New conversation").slice(0, 120), updatedAt: new Date().toISOString(), archived: false };
  if (owner) {
    await assertOwner(owner);
    const key = revisionKey(owner, id), expected = revisions.get(key);
    const body = { title: entry.title, snapshot: bounded(snapshot), archived: false };
    const request = expected
      ? supabase!.from("conversations").update(body).eq("user_id", owner).eq("id", id).eq("updated_at", expected)
      : supabase!.from("conversations").insert({ id, user_id: owner, ...body });
    const { data, error } = await request.select("updated_at").maybeSingle();
    if (error || !data) {
      if (error?.code === "23505" || (!error && !data)) throw new ConversationConflictError();
      throw new Error("Conversation was not synced: " + (error?.message || "No acknowledgement received."));
    }
    revisions.set(key, data.updated_at);
    entry.updatedAt = data.updated_at;
  } else return writeGuestHistory(id, snapshot);

  return entry;
}

export async function archiveHistory(owner: string | null, id: string, archived: boolean): Promise<void> {
  if (owner) {
    await assertOwner(owner);
    const key = revisionKey(owner, id), expected = revisions.get(key);
    if (!expected) throw new ConversationConflictError();
    const { data, error } = await supabase!.from("conversations").update({ archived }).eq("user_id", owner).eq("id", id)
      .eq("updated_at", expected).select("updated_at").maybeSingle();
    if (error) throw new Error(error.message);
    if (!data) throw new ConversationConflictError();
    revisions.set(key, data.updated_at);
  } else {
    const rows = local();
    if (rows.find(row => row.id === id)?.importOwner) throw new Error("This conversation is linked to an account.");
    localStorage.setItem(KEY, JSON.stringify(rows.map(r => r.id === id ? { ...r, archived } : r)));
  }
}

export const CAPTURE_GUEST_CHAT = "compass:capture-guest-chat";
const MIGRATED = "compass.ask.guest.migrated.v1";
const RECEIPT = "compass.ask.imported.active.";

export function captureGuestBeforeLogin(): boolean {
  return typeof window === "undefined" || !window.dispatchEvent
    || window.dispatchEvent(new Event(CAPTURE_GUEST_CHAT, { cancelable: true }));
}

export function canRestoreGuestLegacy(): boolean {
  return !localStorage.getItem(MIGRATED) && !local().some(row => row.importOwner);
}

function bounded(snapshot: Conversation): Conversation {
  if (!snapshot || !Array.isArray(snapshot.turns) || typeof snapshot.draft !== "string")
    throw new Error("A browser conversation could not be read; the original has been kept.");
  const value = { ...snapshot, turns: snapshot.turns.slice(-MAX_CONVERSATION_TURNS), draft: snapshot.draft.slice(0, 4000),
    selectedIds: Array.isArray(snapshot.selectedIds) ? snapshot.selectedIds.slice(0, 4) : [],
    results: Array.isArray(snapshot.results) ? snapshot.results.slice(0, 20) : undefined };
  while (new TextEncoder().encode(JSON.stringify(value)).length > 1_800_000 && value.turns.length > 1) value.turns.shift();
  if (new TextEncoder().encode(JSON.stringify(value)).length > 1_800_000)
    throw new Error("This conversation is too large to sync; the browser copy has been kept.");
  return value;
}

/** Synchronous durability before navigating to login, including unsent drafts. */
export function writeGuestHistory(id: string, snapshot: Conversation): HistoryEntry {
  const rows = local();
  if (rows.find(row => row.id === id)?.importOwner)
    throw new Error("This conversation is linked to an account; start a new browser conversation.");
  const value = bounded(snapshot);
  const entry = { id, title: (value.turns[0]?.query || value.draft || "New conversation").slice(0, 120),
    updatedAt: new Date().toISOString(), archived: rows.find(row => row.id === id)?.archived || false };
  const encoded = JSON.stringify([{ ...entry, snapshot: value }, ...rows.filter(row => row.id !== id)]);
  try {
    if (encoded.length > 4_000_000) throw new Error("Browser history is full.");
    localStorage.setItem(KEY, encoded);
    localStorage.setItem("compass.ask.active.guest", id);
    rescued.delete(id);
  } catch {
    rescued.set(id, { ...entry, snapshot: value });
    throw new Error("Browser storage is unavailable. Keep this tab open and retry chat import.");
  }
  return entry;
}

export function readGuestHistory(id: string): Conversation | null {
  return local().find(row => row.id === id && !row.importOwner)?.snapshot || null;
}

async function assertOwner(owner: string): Promise<void> {
  const { data, error } = await supabase!.auth.getSession();
  if (error || data.session?.user.id !== owner) throw new Error("Your account changed. Sign in to the original account to retry chat import.");
}

type ImportResult = { count: number; activeId: string | null };
let importQueue: Promise<unknown> = Promise.resolve();

/** Persistent per-row claims prevent a failed import from being claimed by B. */
export function importGuestHistory(owner: string, onlyClaimed = false): Promise<ImportResult> {
  const perform = async (): Promise<ImportResult> => {
    await assertOwner(owner);
    if (rescued.size) {
      for (const [id, rescue] of rescued) {
        if (rescue.importOwner && rescue.importOwner !== owner) continue;
        rescue.importOwner = owner; rescue.importId ||= crypto.randomUUID();
        localStorage.setItem(KEY, JSON.stringify([...local().filter(row => row.id !== id), rescue]));
        rescued.delete(id);
      }
    }
    const original = local();
    const eligible = original.filter(row => row.importOwner === owner || (!onlyClaimed && !row.importOwner));
    if (!eligible.length) return { count: 0, activeId: null };
    for (const row of eligible) bounded(row.snapshot); // Fail before mutating any original snapshots.
    const claimed = original.map(row => eligible.includes(row) ? { ...row, importOwner: owner, importId: row.importId || crypto.randomUUID() } : row);
    localStorage.setItem(KEY, JSON.stringify(claimed)); // Must be durable before the first remote write.
    const activeGuest = localStorage.getItem("compass.ask.active.guest");
    let count = 0, activeId: string | null = null;
    for (const row of claimed.filter(row => eligible.some(item => item.id === row.id))) {
      await assertOwner(owner);
      const cloudId = row.importId!;
      const { error } = await supabase!.from("conversations").upsert({ id: cloudId, user_id: owner,
        title: row.title, snapshot: bounded(row.snapshot), archived: Boolean(row.archived), updated_at: row.updatedAt },
        { onConflict: "id", ignoreDuplicates: true });
      if (error) throw new Error("Some browser conversations could not be moved. They are kept for this account; please retry.");
      const checked = await supabase!.from("conversations").select("id,archived").eq("user_id", owner).eq("id", cloudId).maybeSingle();
      if (checked.error || !checked.data) throw new Error("Could not confirm chat import. The browser copy has been kept.");
      await assertOwner(owner);
      localStorage.setItem(MIGRATED, "1"); // Block legacy resurrection before removing the acknowledged row.
      if (row.id === activeGuest && !row.archived && !checked.data.archived) {
        activeId = cloudId;
        localStorage.setItem(`compass.ask.active.${owner}`, cloudId);
        localStorage.setItem(RECEIPT + owner, JSON.stringify({ id: cloudId, at: Date.now() }));
      }
      // Only remove the exact claimed row; concurrent unrelated guest work is preserved.
      localStorage.setItem(KEY, JSON.stringify(local().filter(item => !(item.id === row.id && item.importOwner === owner && item.importId === cloudId))));
      count++;
    }
    // These are redundant tab-local guest caches, not account histories.
    try { clearGuestConversationCache(); } catch { /* Canonical history/claim remains authoritative. */ }
    return { count, activeId };
  };
  const locked = async (): Promise<ImportResult> => {
    if (typeof navigator !== "undefined" && navigator.locks)
      return await navigator.locks.request("compass-guest-chat-import", perform);
    return await perform();
  };
  const operation = importQueue.catch(() => undefined).then(locked);
  importQueue = operation.then(() => undefined, () => undefined);
  return operation;
}

/** The login page consumes the active import once to resume it, not on every login. */
export function takeImportedConversation(owner: string): string | null {
  const raw = localStorage.getItem(RECEIPT + owner);
  if (!raw) return null;
  const receipt = JSON.parse(raw);
  localStorage.removeItem(RECEIPT + owner);
  return typeof receipt.id === "string" && Date.now() - receipt.at < 300_000 ? receipt.id : null;
}
