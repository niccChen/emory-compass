/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import { supabase } from "@/lib/supabase";
import { currentUserId } from "@/lib/saved";
import type { PlanTask, SavedItem } from "@/lib/types";
const KEY = "emory-compass-tasks";
function local(): PlanTask[] { return JSON.parse(localStorage.getItem(KEY) || "[]"); }

export async function loadTasks(): Promise<PlanTask[]> {
  if (!(await currentUserId())) return local();
  const { data, error } = await supabase!.from("tasks").select("id,saved_item_id,external_opportunity_id,title,due_date,completed").order("created_at");
  if (error) throw new Error(error.message);
  return (data || []).map(row => ({ id: row.id, itemId: row.saved_item_id || row.external_opportunity_id,
    title: row.title, dueDate: row.due_date || "", completed: row.completed }));
}

export async function addTask(item: SavedItem, title: string, dueDate: string): Promise<void> {
  if (!title.trim()) throw new Error("Enter a task title.");
  const task: PlanTask = { id: crypto.randomUUID(), itemId: item.id, title: title.trim(), dueDate, completed: false };
  const user = await currentUserId();
  if (!user) localStorage.setItem(KEY, JSON.stringify([...local(), task]));
  else {
    const { error } = await supabase!.from("tasks").insert({ id: task.id, user_id: user, title: task.title, due_date: dueDate || null,
      saved_item_id: item.itemType === "external_internship" ? null : item.id,
      external_opportunity_id: item.itemType === "external_internship" ? item.id : null });
    if (error) throw new Error(error.message);
  }
}

export async function updateTask(id: string, patch: Partial<Pick<PlanTask, "completed" | "title" | "dueDate">>): Promise<void> {
  if (patch.title !== undefined && !patch.title.trim()) throw new Error("Enter a task title.");
  if (!(await currentUserId())) localStorage.setItem(KEY, JSON.stringify(local().map(row => row.id === id ? { ...row, ...patch } : row)));
  else {
    const row: Record<string, unknown> = { ...patch };
    if (patch.dueDate !== undefined) { row.due_date = patch.dueDate || null; delete row.dueDate; }
    const { error } = await supabase!.from("tasks").update(row).eq("id", id);
    if (error) throw new Error(error.message);
  }
}

export async function removeTask(id: string): Promise<void> {
  if (!(await currentUserId())) localStorage.setItem(KEY, JSON.stringify(local().filter(t => t.id !== id)));
  else {
    const { error } = await supabase!.from("tasks").delete().eq("id", id);
    if (error) throw new Error(error.message);
  }
}
