/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import type { PlanTask, SavedItem } from "@/lib/types";

export const statusLabels: Record<SavedItem["status"], string> = {
  interested: "Interested", preparing: "Preparing", contacted: "Contacted",
  applied: "Applied", attended: "Attended", completed: "Completed",
};

export const itemLabels: Record<SavedItem["itemType"], string> = {
  faculty: "Research", academic_event: "Academic event", career_event: "Career event",
  career_resource: "Career resource", external_internship: "External opportunity",
};

export function emoryDateKey(now = new Date()): string {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit",
  }).formatToParts(now);
  const part = (name: string) => parts.find(p => p.type === name)!.value;
  return `${part("year")}-${part("month")}-${part("day")}`;
}

// Date-only deadlines are calendar dates, never UTC timestamps shown in local time.
export function daysUntil(value: string | undefined, today: string): number {
  if (!value || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return Infinity;
  const timestamp = (date: string) => Date.parse(`${date}T12:00:00Z`);
  const parsed = timestamp(value);
  if (!Number.isFinite(parsed) || new Date(parsed).toISOString().slice(0, 10) !== value) return Infinity;
  return Math.round((parsed - timestamp(today)) / 86_400_000);
}

export function formatPlanDate(value: string): string {
  return new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", timeZone: "UTC" })
    .format(new Date(`${value}T12:00:00Z`));
}

export function deadlineLabel(value: string | undefined, today: string): string {
  const days = daysUntil(value, today);
  if (!Number.isFinite(days)) return "No due date";
  if (days < 0) return `${Math.abs(days)} day${days === -1 ? "" : "s"} overdue`;
  if (days === 0) return "Due today";
  if (days === 1) return "Due tomorrow";
  return formatPlanDate(value!);
}

export function sortTasks(tasks: PlanTask[]): PlanTask[] {
  return [...tasks].sort((a, b) => Number(a.completed) - Number(b.completed)
    || (a.dueDate || "9999").localeCompare(b.dueDate || "9999")
    || a.title.localeCompare(b.title));
}

export type PlanDeadline = { id: string; title: string; context: string; date: string; kind: "task" | "opportunity" };

export function reminderDeadlines(deadlines: PlanDeadline[], today: string, daysBefore: number[]): PlanDeadline[] {
  const selected = new Set(daysBefore);
  return deadlines.filter(deadline => {
    const days = daysUntil(deadline.date, today);
    return Number.isFinite(days) && (days < 0 || selected.has(days));
  });
}

export function planSummary(items: SavedItem[], tasks: PlanTask[], today: string) {
  const parents = new Map(items.map(item => [item.id, item]));
  const linkedTasks = tasks.filter(task => parents.has(task.itemId));
  const deadlines: PlanDeadline[] = [
    ...items.filter(item => item.personalDeadline && !["completed", "attended"].includes(item.status))
      .map(item => ({ id: item.id, title: item.title, context: "Personal deadline", date: item.personalDeadline!, kind: "opportunity" as const })),
    ...linkedTasks.filter(task => !task.completed && task.dueDate)
      .map(task => ({ id: task.id, title: task.title, context: parents.get(task.itemId)!.title, date: task.dueDate!, kind: "task" as const })),
  ].filter(deadline => Number.isFinite(daysUntil(deadline.date, today)))
    .sort((a, b) => a.date.localeCompare(b.date) || a.title.localeCompare(b.title));
  return {
    saved: items.length,
    openTasks: linkedTasks.filter(task => !task.completed).length,
    completedTasks: linkedTasks.filter(task => task.completed).length,
    dueSoon: deadlines.filter(deadline => { const days = daysUntil(deadline.date, today); return days >= 0 && days < 7; }).length,
    overdue: deadlines.filter(deadline => daysUntil(deadline.date, today) < 0).length,
    deadlines,
  };
}
