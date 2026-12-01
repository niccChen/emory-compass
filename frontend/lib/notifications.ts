/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import type { EventSnapshot, OpportunityRecord, SavedItem } from "@/lib/types";
import type { StudentProfile } from "@/lib/profile";

/** Days a newly added record stays in "New for you". The email sender uses 7 days for its one-time email. */
export const NEW_MATCH_WINDOW_DAYS = 14;

function dayNumber(date: string): number {
  return Math.floor(Date.parse(`${date.slice(0, 10)}T00:00:00Z`) / 86_400_000);
}

/** Same rule as public.catalog_matches_profile(): a major or interest of 3+ characters appears in the record text. */
export function profileTerms(profile: Pick<StudentProfile, "major" | "research_interests" | "career_interests">): string[] {
  return [...profile.research_interests, ...profile.career_interests, profile.major]
    .map(term => (term || "").trim().toLowerCase())
    .filter(term => term.length >= 3 && !term.startsWith("undecided"));
}

export function matchedTerm(record: OpportunityRecord, terms: string[]): string | null {
  const text = [record.title, record.department || "", record.summary, record.tags.join(" ")].join(" ").toLowerCase();
  return terms.find(term => text.includes(term)) ?? null;
}

export type NewMatch = { record: OpportunityRecord; term: string };

/** Recently added, still-active catalog records that match the profile and are not saved yet. */
export function newMatches(catalog: OpportunityRecord[], profile: StudentProfile, items: SavedItem[], today: string): NewMatch[] {
  const terms = profileTerms(profile);
  if (!terms.length) return [];
  const saved = new Set(items.filter(item => item.itemType !== "external_internship").map(item => item.itemId));
  const todayNumber = dayNumber(today);
  return catalog.flatMap(record => {
    if (!record.added_on || saved.has(record.id) || record.lifecycle_status === "expired") return [];
    const age = todayNumber - dayNumber(record.added_on);
    if (age < 0 || age > NEW_MATCH_WINDOW_DAYS) return [];
    const term = matchedTerm(record, terms);
    return term ? [{ record, term }] : [];
  }).sort((a, b) => (b.record.added_on || "").localeCompare(a.record.added_on || "") || a.record.title.localeCompare(b.record.title));
}

export function snapshotOf(record: Pick<OpportunityRecord, "event_start" | "event_end" | "location">): EventSnapshot {
  return { event_start: record.event_start, event_end: record.event_end, location: record.location };
}

function sameInstant(a: string | null | undefined, b: string | null | undefined): boolean {
  if (!a || !b) return !a && !b;
  return Date.parse(a) === Date.parse(b);
}

export type EventChange = { item: SavedItem; record: OpportunityRecord | null; changes: Array<"time" | "location" | "removed"> };

/** Saved catalog events whose time or place no longer matches what the student saw, or that left the catalog. */
export function eventChanges(items: SavedItem[], catalog: OpportunityRecord[]): EventChange[] {
  const byId = new Map(catalog.map(record => [record.id, record]));
  return items.flatMap<EventChange>(item => {
    if (!item.eventSnapshot || item.itemType === "external_internship" || ["completed", "attended"].includes(item.status)) return [];
    const record = byId.get(item.itemId) ?? null;
    if (!record) return [{ item, record: null, changes: ["removed"] }];
    if (record.lifecycle_status === "expired") return [];
    const changes: EventChange["changes"] = [];
    if (!sameInstant(item.eventSnapshot.event_start, record.event_start) || !sameInstant(item.eventSnapshot.event_end, record.event_end)) changes.push("time");
    if ((item.eventSnapshot.location || "") !== (record.location || "")) changes.push("location");
    return changes.length ? [{ item, record, changes }] : [];
  });
}

export function formatEventTime(value: string | null | undefined): string {
  if (!value) return "Time not listed";
  return new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", hour: "numeric", minute: "2-digit", timeZone: "America/New_York" }).format(new Date(value));
}
