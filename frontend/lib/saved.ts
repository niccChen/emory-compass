import type { OpportunityRecord, SavedItem } from "@/lib/types";
import { supabase } from "@/lib/supabase";

const KEY = "emory-compass-plan";

// Signed-in students' items live in Supabase (saved_items, private by row-level security);
// everyone else gets the browser-local demo plan.

type SavedRow = {
  id: string;
  catalog_record_id: string;
  status: SavedItem["status"];
  personal_deadline: string | null;
  notes: string;
  catalog_records: {
    title: string;
    record_type: SavedItem["itemType"];
    source_url: string;
    profile_url: string | null;
    lab_url: string | null;
    personal_url: string | null;
  } | null;
};

function loadLocal(): SavedItem[] {
  if (typeof window === "undefined") return [];
  try {
    return JSON.parse(window.localStorage.getItem(KEY) || "[]") as SavedItem[];
  } catch {
    return [];
  }
}

function storeLocal(items: SavedItem[]): SavedItem[] {
  window.localStorage.setItem(KEY, JSON.stringify(items));
  return items;
}

async function currentUserId(): Promise<string | null> {
  if (!supabase) return null;
  const { data } = await supabase.auth.getSession();
  return data.session?.user.id ?? null;
}

function fromRow(row: SavedRow): SavedItem {
  const record = row.catalog_records;
  return {
    id: row.id,
    itemId: row.catalog_record_id,
    itemType: record?.record_type ?? "faculty",
    title: record?.title ?? row.catalog_record_id,
    sourceUrl: record?.lab_url || record?.personal_url || record?.profile_url || record?.source_url || "",
    status: row.status,
    personalDeadline: row.personal_deadline ?? undefined,
    notes: row.notes,
  };
}

export async function loadSavedItems(): Promise<SavedItem[]> {
  if (!(await currentUserId())) return loadLocal();
  const { data, error } = await supabase!
    .from("saved_items")
    .select("id, catalog_record_id, status, personal_deadline, notes, catalog_records(title, record_type, source_url, profile_url, lab_url, personal_url)")
    .order("created_at", { ascending: true });
  if (error) throw new Error(error.message);
  return (data as unknown as SavedRow[]).map(fromRow);
}

export async function saveRecord(record: OpportunityRecord): Promise<void> {
  const userId = await currentUserId();
  if (userId) {
    // Saving twice is a no-op: (user_id, catalog_record_id) is unique.
    const { error } = await supabase!
      .from("saved_items")
      .upsert({ user_id: userId, catalog_record_id: record.id }, { onConflict: "user_id,catalog_record_id", ignoreDuplicates: true });
    if (error) throw new Error(error.message);
    return;
  }
  const current = loadLocal();
  if (current.some((item) => item.itemId === record.id)) return;
  storeLocal([
    ...current,
    {
      id: crypto.randomUUID(),
      itemId: record.id,
      itemType: record.record_type,
      title: record.title,
      sourceUrl: record.lab_url || record.personal_url || record.profile_url || record.source_url,
      status: "interested",
    },
  ]);
}

export async function updateSavedItem(id: string, patch: Partial<Pick<SavedItem, "status" | "personalDeadline" | "notes">>): Promise<void> {
  if (await currentUserId()) {
    const row: Record<string, string | null> = {};
    if (patch.status !== undefined) row.status = patch.status;
    if (patch.personalDeadline !== undefined) row.personal_deadline = patch.personalDeadline || null;
    if (patch.notes !== undefined) row.notes = patch.notes;
    const { error } = await supabase!.from("saved_items").update(row).eq("id", id);
    if (error) throw new Error(error.message);
    return;
  }
  storeLocal(loadLocal().map((item) => (item.id === id ? { ...item, ...patch } : item)));
}

export async function removeSavedItem(id: string): Promise<void> {
  if (await currentUserId()) {
    const { error } = await supabase!.from("saved_items").delete().eq("id", id);
    if (error) throw new Error(error.message);
    return;
  }
  storeLocal(loadLocal().filter((item) => item.id !== id));
}

/** After sign-in, move demo items saved in this browser into the student's account. */
export async function importLocalItems(): Promise<number> {
  const userId = await currentUserId();
  const local = loadLocal();
  if (!userId || local.length === 0) return 0;
  const { error } = await supabase!.from("saved_items").upsert(
    local.map((item) => ({
      user_id: userId,
      catalog_record_id: item.itemId,
      status: item.status,
      personal_deadline: item.personalDeadline || null,
      notes: item.notes ?? "",
    })),
    { onConflict: "user_id,catalog_record_id", ignoreDuplicates: true },
  );
  if (error) throw new Error(error.message);
  storeLocal([]);
  return local.length;
}
