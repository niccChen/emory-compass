import type { OpportunityRecord, SavedItem } from "@/lib/types";

const KEY = "emory-compass-plan";

export function loadSavedItems(): SavedItem[] {
  if (typeof window === "undefined") return [];
  try {
    return JSON.parse(window.localStorage.getItem(KEY) || "[]") as SavedItem[];
  } catch {
    return [];
  }
}

export function saveRecord(record: OpportunityRecord): SavedItem[] {
  const current = loadSavedItems();
  if (current.some((item) => item.itemId === record.id)) return current;
  const next: SavedItem[] = [
    ...current,
    {
      id: crypto.randomUUID(),
      itemId: record.id,
      itemType: record.record_type,
      title: record.title,
      sourceUrl: record.source_url,
      status: "interested",
    },
  ];
  window.localStorage.setItem(KEY, JSON.stringify(next));
  return next;
}

export function updateSavedItem(id: string, patch: Partial<SavedItem>): SavedItem[] {
  const next = loadSavedItems().map((item) => (item.id === id ? { ...item, ...patch } : item));
  window.localStorage.setItem(KEY, JSON.stringify(next));
  return next;
}

export function removeSavedItem(id: string): SavedItem[] {
  const next = loadSavedItems().filter((item) => item.id !== id);
  window.localStorage.setItem(KEY, JSON.stringify(next));
  return next;
}

