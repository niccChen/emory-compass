/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import type { EventSnapshot, OpportunityRecord, SavedItem } from "@/lib/types";
import { safeSourceUrl } from "@/lib/compass-conversation";
import { supabase } from "@/lib/supabase";

const KEY = "emory-compass-plan";
export const SAVED_ITEMS_CHANGED = "compass:saved-items-changed";
function notifySavedItemsChanged() {
  if (typeof window !== "undefined") {
    window.dispatchEvent?.(new Event(SAVED_ITEMS_CHANGED));
    // Invalidate other tabs without broadcasting account IDs or saved content.
    try { window.localStorage.setItem(SAVED_ITEMS_CHANGED, crypto.randomUUID()); } catch { /* Focus/online refresh remains available. */ }
  }
}

/** Read only catalog IDs for card status; do not load private notes or external items. */
export async function loadSavedRecordIds(userId: string | null): Promise<Set<string>> {
  if (!userId) return new Set(loadLocal().filter(item => item.itemType !== "external_internship").map(item => item.itemId));
  const { data, error } = await supabase!.from("saved_items").select("catalog_record_id").eq("user_id", userId);
  if (error) throw new Error(error.message);
  return new Set((data || []).map(row => row.catalog_record_id as string));
}

// Signed-in students' items live in Supabase (saved_items, private by row-level security);
// everyone else gets the browser-local demo plan.

type SavedRow = {
  id: string;
  catalog_record_id: string;
  status: SavedItem["status"];
  personal_deadline: string | null;
  notes: string;
  event_snapshot: EventSnapshot | null;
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
    const items = JSON.parse(window.localStorage.getItem(KEY) || "[]");
    if (!Array.isArray(items) || items.some(item => !item || typeof item.id !== "string" || typeof item.itemId !== "string"))
      throw new Error("Invalid saved items.");
    return items as SavedItem[];
  } catch {
    throw new Error("Your browser plan could not be read. The original data has been kept; retry when browser storage is available.");
  }
}

function storeLocal(items: SavedItem[]): SavedItem[] {
  window.localStorage.setItem(KEY, JSON.stringify(items));
  notifySavedItemsChanged();
  return items;
}

export async function currentUserId(): Promise<string | null> {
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
    eventSnapshot: row.event_snapshot ?? null,
  };
}

export async function loadSavedItems(): Promise<SavedItem[]> {
  if (!(await currentUserId())) return loadLocal();
  const { data, error } = await supabase!
    .from("saved_items")
    .select("id, catalog_record_id, status, personal_deadline, notes, event_snapshot, catalog_records(title, record_type, source_url, profile_url, lab_url, personal_url)")
    .order("created_at", { ascending: true });
  if (error) throw new Error(error.message);
  const external = await supabase!.from("external_opportunities").select("id,title,organization,external_url,deadline,status,notes").order("created_at");
  if (external.error) throw new Error(external.error.message);
  return [...(data as unknown as SavedRow[]).map(fromRow), ...(external.data || []).map(row => ({
    id: row.id, itemId: row.id, itemType: "external_internship" as const, title: row.title,
    organization: row.organization || "", sourceUrl: row.external_url, personalDeadline: row.deadline || "", status: row.status, notes: row.notes,
  }))];
}

export async function addExternalOpportunity(input: { title: string; organization: string; url: string; deadline: string; notes: string }): Promise<void> {
  const url = safeSourceUrl(input.url.trim());
  if (!url || !input.title.trim()) throw new Error("Enter a title and a valid http or https opportunity URL without credentials.");
  const id = crypto.randomUUID(), userId = await currentUserId();
  if (userId) {
    const { error } = await supabase!.from("external_opportunities").insert({ id, user_id: userId,
      title: input.title.trim(), organization: input.organization.trim(), external_url: url, deadline: input.deadline || null, notes: input.notes });
    if (error) throw new Error(error.message);
  } else storeLocal([...loadLocal(), { id, itemId: id, itemType: "external_internship", title: input.title.trim(),
    organization: input.organization.trim(), sourceUrl: url, personalDeadline: input.deadline, notes: input.notes, status: "interested" }]);
}

export async function saveRecord(record: OpportunityRecord, expectedUserId?: string | null): Promise<void> {
  const userId = await currentUserId();
  if (expectedUserId !== undefined && userId !== expectedUserId) throw new Error("Your account changed. Please save again.");
  if (userId) {
    // Saving twice is a no-op: (user_id, catalog_record_id) is unique.
    const { error } = await supabase!
      .from("saved_items")
      .upsert({ user_id: userId, catalog_record_id: record.id }, { onConflict: "user_id,catalog_record_id", ignoreDuplicates: true });
    if (error) throw new Error(error.message);
    notifySavedItemsChanged();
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
      // Signed-in saves get the same snapshot from a database trigger.
      eventSnapshot: isEvent(record) ? { event_start: record.event_start, event_end: record.event_end, location: record.location } : null,
    },
  ]);
}

function isEvent(record: Pick<OpportunityRecord, "record_type">): boolean {
  return record.record_type === "academic_event" || record.record_type === "career_event";
}

/** Marks an event change as seen by storing the current time and place, or stops tracking a removed event. */
export async function acknowledgeEventChange(item: SavedItem, record: OpportunityRecord | null): Promise<void> {
  const snapshot: EventSnapshot | null = record ? { event_start: record.event_start, event_end: record.event_end, location: record.location } : null;
  if (await currentUserId()) {
    const { error } = await supabase!.from("saved_items").update({ event_snapshot: snapshot }).eq("id", item.id);
    if (error) throw new Error(error.message);
    return;
  }
  storeLocal(loadLocal().map(entry => entry.id === item.id ? { ...entry, eventSnapshot: snapshot } : entry));
}

export async function updateSavedItem(id: string, patch: Partial<Pick<SavedItem, "status" | "personalDeadline" | "notes">>, itemType?: SavedItem["itemType"]): Promise<void> {
  if (await currentUserId()) {
    const row: Record<string, string | null> = {};
    if (patch.status !== undefined) row.status = patch.status;
    if (patch.personalDeadline !== undefined) row[itemType === "external_internship" ? "deadline" : "personal_deadline"] = patch.personalDeadline || null;
    if (patch.notes !== undefined) row.notes = patch.notes;
    const { error } = await supabase!.from(itemType === "external_internship" ? "external_opportunities" : "saved_items").update(row).eq("id", id);
    if (error) throw new Error(error.message);
    return;
  }
  storeLocal(loadLocal().map((item) => (item.id === id ? { ...item, ...patch } : item)));
}

export async function removeSavedItem(id: string, itemType?: SavedItem["itemType"]): Promise<void> {
  if (await currentUserId()) {
    const { error } = await supabase!.from(itemType === "external_internship" ? "external_opportunities" : "saved_items").delete().eq("id", id);
    if (error) throw new Error(error.message);
    notifySavedItemsChanged();
    return;
  }
  storeLocal(loadLocal().filter((item) => item.id !== id));
  const tasks = JSON.parse(localStorage.getItem("emory-compass-tasks") || "[]");
  localStorage.setItem("emory-compass-tasks", JSON.stringify(tasks.filter((task: { itemId: string }) => task.itemId !== id)));
}

/** After sign-in, move demo items saved in this browser into the student's account. */
export async function importLocalItems(expectedUserId?: string): Promise<number> {
  const userId = await currentUserId();
  const local = loadLocal();
  if (expectedUserId && userId !== expectedUserId) throw new Error("Your account changed. Please retry importing your browser plan.");
  if (!userId || local.length === 0) return 0;
  const checkOwner = async () => {
    if (await currentUserId() !== userId) throw new Error("Your account changed. Your browser plan has been kept.");
  };
  const catalogItems = local.filter(item => item.itemType !== "external_internship");
  const externalItems = local.filter(item => item.itemType === "external_internship");
  if (catalogItems.length) {
  const { error } = await supabase!.from("saved_items").upsert(
    catalogItems.map((item) => ({
      user_id: userId,
      catalog_record_id: item.itemId,
      status: item.status,
      personal_deadline: item.personalDeadline || null,
      notes: item.notes ?? "",
    })),
    { onConflict: "user_id,catalog_record_id", ignoreDuplicates: true },
  );
  if (error) throw new Error(error.message);
  }
  if (externalItems.length) {
    await checkOwner();
    const { error } = await supabase!.from("external_opportunities").upsert(externalItems.map(item => ({
      id: item.id, user_id: userId, title: item.title, organization: item.organization || "", external_url: item.sourceUrl,
      deadline: item.personalDeadline || null, status: item.status, notes: item.notes || "",
    })), { onConflict: "id", ignoreDuplicates: true });
    if (error) throw new Error(error.message);
  }
  const tasks = JSON.parse(localStorage.getItem("emory-compass-tasks") || "[]");
  if (tasks.length) {
    await checkOwner();
    const cloud = await loadSavedItems();
    await checkOwner();
    const rows = tasks.map((task: { id: string; itemId: string; title: string; dueDate?: string; completed: boolean }) => {
      const parent = local.find(item => item.id === task.itemId);
      const target = parent && cloud.find(item => item.itemId === parent.itemId && item.itemType === parent.itemType);
      if (!target) throw new Error("A task's saved opportunity is missing; local plan was kept.");
      return { id: task.id, user_id: userId, title: task.title, due_date: task.dueDate || null, completed: task.completed,
        saved_item_id: target.itemType === "external_internship" ? null : target.id,
        external_opportunity_id: target.itemType === "external_internship" ? target.id : null };
    });
    const { error } = await supabase!.from("tasks").upsert(rows, { onConflict: "id", ignoreDuplicates: true });
    if (error) throw new Error(error.message);
    await checkOwner();
    const importedTasks = new Set(tasks.map((task: unknown) => JSON.stringify(task)));
    const currentTasks = JSON.parse(localStorage.getItem("emory-compass-tasks") || "[]");
    const remainingTasks = currentTasks.filter((task: unknown) => !importedTasks.has(JSON.stringify(task)));
    if (remainingTasks.length) localStorage.setItem("emory-compass-tasks", JSON.stringify(remainingTasks));
    else localStorage.removeItem("emory-compass-tasks");
  }
  await checkOwner();
  // Another tab can add or edit browser items while remote writes are pending.
  // Only clear the exact snapshots acknowledged by this import.
  const importedItems = new Set(local.map(item => JSON.stringify(item)));
  storeLocal(loadLocal().filter(item => !importedItems.has(JSON.stringify(item))));
  return local.length;
}
