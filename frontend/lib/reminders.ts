/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import { supabase } from "@/lib/supabase";
import { currentUserId } from "@/lib/saved";
import type { PlanDeadline } from "@/lib/planner";

const LOCAL_KEY = "emory-compass-reminder-receipts";

export type ReminderReceipt = {
  deadline_kind: PlanDeadline["kind"];
  deadline_id: string;
  deadline_date: string;
  reminder_date: string;
  read_at: string;
};

export function reminderOccurrenceKey(deadline: PlanDeadline, reminderDate: string): string {
  return [deadline.kind, deadline.id, deadline.date, reminderDate].join(":");
}

function receiptKey(receipt: Pick<ReminderReceipt, "deadline_kind" | "deadline_id" | "deadline_date" | "reminder_date">) {
  return [receipt.deadline_kind, receipt.deadline_id, receipt.deadline_date, receipt.reminder_date].join(":");
}

async function assertOwner(owner: string | null) {
  if (await currentUserId() !== owner) throw new Error("Your account changed. Reload your workspace before updating reminders.");
}

function localReceipts(): ReminderReceipt[] {
  try {
    const parsed = JSON.parse(localStorage.getItem(LOCAL_KEY) || "[]");
    return Array.isArray(parsed) ? parsed : [];
  } catch { return []; }
}

export async function loadReadReminderKeys(owner: string | null, reminderDate: string): Promise<Set<string>> {
  await assertOwner(owner);
  if (!owner) {
    const recent = localReceipts().filter(receipt => receipt?.reminder_date >= reminderDate);
    localStorage.setItem(LOCAL_KEY, JSON.stringify(recent));
    return new Set(recent.filter(receipt => receipt.reminder_date === reminderDate).map(receiptKey));
  }
  const { data, error } = await supabase!.from("reminder_receipts")
    .select("deadline_kind,deadline_id,deadline_date,reminder_date,read_at")
    .eq("user_id", owner).eq("reminder_date", reminderDate);
  if (error) throw new Error("Could not load reminder status: " + error.message);
  return new Set((data || []).map(receiptKey));
}

export async function markRemindersRead(deadlines: PlanDeadline[], reminderDate: string, owner: string | null): Promise<Set<string>> {
  await assertOwner(owner);
  const readAt = new Date().toISOString();
  const receipts: ReminderReceipt[] = deadlines.map(deadline => ({
    deadline_kind: deadline.kind, deadline_id: deadline.id, deadline_date: deadline.date,
    reminder_date: reminderDate, read_at: readAt,
  }));
  if (!receipts.length) return new Set();
  if (!owner) {
    const merged = new Map(localReceipts().map(receipt => [receiptKey(receipt), receipt]));
    receipts.forEach(receipt => merged.set(receiptKey(receipt), receipt));
    localStorage.setItem(LOCAL_KEY, JSON.stringify([...merged.values()]));
  } else {
    const { error } = await supabase!.from("reminder_receipts").upsert(
      receipts.map(receipt => ({ user_id: owner, ...receipt })),
      { onConflict: "user_id,deadline_kind,deadline_id,deadline_date,reminder_date" },
    );
    if (error) throw new Error("Could not update reminder status: " + error.message);
  }
  return new Set(receipts.map(receiptKey));
}
