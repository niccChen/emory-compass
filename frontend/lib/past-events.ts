/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

// Saved events that have already ended. They stay in My Space as the student's history,
// marked Past and grouped at the bottom, instead of looking like upcoming plans.

type EventLike = { id: string; record_type: string; event_start: string | null; event_end: string | null; lifecycle_status?: string };
type SavedLike = { id: string; itemId: string; itemType: string; eventSnapshot?: { event_start: string | null; event_end: string | null } | null };

const EVENT_TYPES = new Set(["academic_event", "career_event"]);

/** Saved item id → when the event ended, for every saved event that is over. */
export function pastEvents(items: SavedLike[], catalog: EventLike[] | null, now: Date): Map<string, string> {
  const records = new Map((catalog ?? []).map(record => [record.id, record]));
  const past = new Map<string, string>();
  for (const item of items) {
    if (!EVENT_TYPES.has(item.itemType)) continue;
    const record = records.get(item.itemId);
    // The current catalog time wins; the time saved with the item covers events no longer listed.
    const end = record?.event_end ?? record?.event_start ?? item.eventSnapshot?.event_end ?? item.eventSnapshot?.event_start ?? null;
    if (!end) continue;
    const ended = Date.parse(end);
    if (Number.isNaN(ended)) continue;
    if (ended <= now.getTime() || record?.lifecycle_status === "expired") past.set(item.id, end);
  }
  return past;
}

/** "Ended Nov 18" in Emory's time zone; adds the year when it is not the current one. */
export function endedLabel(end: string, now: Date): string {
  const zone = "America/New_York";
  const year = (date: Date) => new Intl.DateTimeFormat("en-US", { year: "numeric", timeZone: zone }).format(date);
  const date = new Date(end);
  const sameYear = year(date) === year(now);
  return `Ended ${new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", ...(sameYear ? {} : { year: "numeric" }), timeZone: zone }).format(date)}`;
}
