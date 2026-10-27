import { supabase } from "@/lib/supabase";
import type { Conversation } from "@/lib/compass-conversation";

export type HistoryEntry = { id: string; title: string; updatedAt: string; archived: boolean };
type LocalEntry = HistoryEntry & { snapshot: Conversation };
const KEY = "compass.ask.history.v1";

function local(): LocalEntry[] {
  const raw = localStorage.getItem(KEY);
  if (!raw) return [];
  const rows = JSON.parse(raw);
  if (!Array.isArray(rows)) throw new Error("Conversation history could not be read.");
  return rows;
}

export async function listHistory(owner: string | null): Promise<HistoryEntry[]> {
  if (!owner) return local().sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
  const { data, error } = await supabase!.from("conversations").select("id,title,updated_at,archived").eq("user_id", owner).order("updated_at", { ascending: false });
  if (error) throw new Error("Could not load account conversations: " + error.message);
  return (data || []).map(r => ({ id: r.id, title: r.title, updatedAt: r.updated_at, archived: r.archived }));
}

export async function readHistory(owner: string | null, id: string): Promise<Conversation> {
  if (!owner) {
    const entry = local().find(r => r.id === id);
    if (!entry) throw new Error("Conversation no longer exists.");
    return entry.snapshot;
  }
  const { data, error } = await supabase!.from("conversations").select("snapshot").eq("user_id", owner).eq("id", id).single();
  if (error) throw new Error(error.message);
  return data.snapshot as Conversation;
}

export async function writeHistory(owner: string | null, id: string, snapshot: Conversation): Promise<HistoryEntry> {
  const entry = { id, title: (snapshot.turns[0]?.query || snapshot.draft || "New conversation").slice(0, 120), updatedAt: new Date().toISOString(), archived: false };
  if (owner) {
    const { error } = await supabase!.from("conversations").upsert({ id, user_id: owner, title: entry.title, snapshot, archived: false });
    if (error) throw new Error("Conversation was not synced: " + error.message);
  } else {
    const rows = local().filter(r => r.id !== id);
    const encoded = JSON.stringify([{ ...entry, snapshot }, ...rows]);
    if (encoded.length > 4_000_000) throw new Error("Browser history is full. Your current conversation remains in this tab; sign in for account storage.");
    localStorage.setItem(KEY, encoded);
  }
  return entry;
}

export async function archiveHistory(owner: string | null, id: string, archived: boolean): Promise<void> {
  if (owner) {
    const { error } = await supabase!.from("conversations").update({ archived }).eq("user_id", owner).eq("id", id);
    if (error) throw new Error(error.message);
  } else localStorage.setItem(KEY, JSON.stringify(local().map(r => r.id === id ? { ...r, archived } : r)));
}
