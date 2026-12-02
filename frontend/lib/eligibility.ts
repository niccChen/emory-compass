/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

// "Who can attend" on event cards, from the catalog record's audience and summary.
// Mirrors backend/app/agent/eligibility.py so the card and the answer say the same thing.

type EligibilityInput = { record_type: string; audience: string[]; summary: string; source_excerpt: string };

const OPEN_AUDIENCES = new Set(["all students", "emory students", "students", "everyone", "open to all", "public",
  "all emory students", "the public"]);
const INVITE_ONLY = /\binvite[- ]only\b|\binvitation[- ]only\b|\bby invitation\b/i;
const REGISTRATION_REQUIRED = /\bregistration (?:is )?required\b|\b(?:must|need to) register\b|\brequires? (?:advance )?registration\b|\bregistration is mandatory\b|\bsign up in advance\b/i;

export type Eligibility = {
  /** Text after "Who can attend:", or null when the record lists no audience. */
  audience: string | null;
  /** True when the listed audience is a real limit (class year, invite, degree level). */
  limited: boolean;
  inviteOnly: boolean;
  registrationRequired: boolean;
};

export function eventEligibility(record: EligibilityInput): Eligibility | null {
  if (record.record_type !== "academic_event" && record.record_type !== "career_event") return null;
  const text = `${record.summary} ${record.source_excerpt}`;
  const audience = record.audience.map(value => value.trim()).filter(Boolean);
  const limitedValues = audience.filter(value => !OPEN_AUDIENCES.has(value.toLowerCase()));
  const inviteOnly = INVITE_ONLY.test(text);
  const registrationRequired = REGISTRATION_REQUIRED.test(text);
  if (!audience.length && !inviteOnly && !registrationRequired) return null;
  const shown = audience.length ? audience.join("; ") : null;
  return {
    audience: shown ? shown.charAt(0).toUpperCase() + shown.slice(1) : null,
    limited: limitedValues.length > 0 || inviteOnly,
    inviteOnly,
    registrationRequired,
  };
}
