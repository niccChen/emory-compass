/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import { supabase } from "@/lib/supabase";
import { currentUserId } from "@/lib/saved";

export type StudentProfile = {
  display_name: string;
  major: string;
  graduation_year: number | null;
  research_interests: string[];
  career_interests: string[];
  notification_channels: NotificationChannel[];
  reminder_days_before: number[];
  notification_categories: NotificationCategories;
};

export type NotificationChannel = "in_app" | "email";
export const STANDARD_REMINDER_DAYS = [30, 14, 7, 3, 1] as const;

/** Message center categories. Order is the order shown in My profile. */
export const NOTIFICATION_CATEGORIES = [
  { id: "deadline_reminders", label: "Deadline reminders", description: "Reminders at the times you pick below.", channels: ["in_app", "email"] },
  { id: "overdue_alerts", label: "Overdue alerts", description: "A deadline passed and the item is not finished.", channels: ["in_app", "email"] },
  { id: "daily_summary", label: "Daily summary", description: "One morning email with everything due in the next 7 days.", channels: ["email"] },
  { id: "new_matches", label: "New for you", description: "New professors, events or resources that match your major or interests.", channels: ["in_app", "email"] },
  { id: "event_changes", label: "Event changes", description: "A saved event changes time or place, or is removed.", channels: ["in_app", "email"] },
] as const satisfies ReadonlyArray<{ id: string; label: string; description: string; channels: readonly NotificationChannel[] }>;

export type NotificationCategory = typeof NOTIFICATION_CATEGORIES[number]["id"];
export type NotificationCategories = Partial<Record<NotificationCategory, Partial<Record<NotificationChannel, boolean>>>>;

/** Mirrors public.notification_default() in supabase/migrations/20261109000000_message_center.sql. */
export const DEFAULT_NOTIFICATION_CATEGORIES: Record<NotificationCategory, Partial<Record<NotificationChannel, boolean>>> = {
  deadline_reminders: { in_app: true, email: true },
  overdue_alerts: { in_app: true, email: true },
  daily_summary: { email: false },
  new_matches: { in_app: true, email: false },
  event_changes: { in_app: true, email: true },
};

export function categorySupports(category: NotificationCategory, channel: NotificationChannel): boolean {
  return (NOTIFICATION_CATEGORIES.find(entry => entry.id === category)?.channels as readonly string[] | undefined)?.includes(channel) ?? false;
}

/** A category reaches a channel only when the channel itself is turned on, like notification_enabled() in SQL. */
export function notificationEnabled(profile: Pick<StudentProfile, "notification_channels" | "notification_categories">,
  category: NotificationCategory, channel: NotificationChannel): boolean {
  if (!categorySupports(category, channel) || !profile.notification_channels.includes(channel)) return false;
  return profile.notification_categories?.[category]?.[channel] ?? DEFAULT_NOTIFICATION_CATEGORIES[category][channel] ?? false;
}

export const emptyProfile: StudentProfile = {
  display_name: "", major: "", graduation_year: null, research_interests: [], career_interests: [],
  notification_channels: ["in_app"], reminder_days_before: [...STANDARD_REMINDER_DAYS],
  notification_categories: structuredCloneCategories(DEFAULT_NOTIFICATION_CATEGORIES),
};

function structuredCloneCategories(value: NotificationCategories): NotificationCategories {
  return Object.fromEntries(Object.entries(value).map(([key, channels]) => [key, { ...channels }])) as NotificationCategories;
}
const KEY = "emory-compass-profile";
const COLUMNS = "display_name,major,graduation_year,research_interests,career_interests,notification_channels,reminder_days_before,notification_categories";

export function normalizeProfile(profile: StudentProfile): StudentProfile {
  const text = (value: string, limit: number) => {
    if (typeof value !== "string" || value.trim().length > limit) throw new Error(`Please keep text within ${limit} characters.`);
    return value.trim();
  };
  const interests = (values: string[]) => {
    if (!Array.isArray(values) || values.length > 12) throw new Error("Add up to 12 interests in each category.");
    return [...new Set(values.map(value => text(value, 80)).filter(Boolean))];
  };
  const year = profile.graduation_year;
  if (year !== null && (!Number.isInteger(year) || year < 2000 || year > 2100)) {
    throw new Error("Choose a graduation year between 2000 and 2100.");
  }
  const allowedChannels = new Set<NotificationChannel>(["in_app", "email"]);
  if (!Array.isArray(profile.notification_channels)
      || profile.notification_channels.some(channel => !allowedChannels.has(channel))) {
    throw new Error("Choose a valid reminder method.");
  }
  if (!Array.isArray(profile.reminder_days_before) || profile.reminder_days_before.length > 10
      || profile.reminder_days_before.some(day => !Number.isInteger(day) || day < 1 || day > 365)) {
    throw new Error("Choose up to 10 reminder times between 1 and 365 days before a deadline.");
  }
  const reminderDays = [...new Set(profile.reminder_days_before)].sort((a, b) => b - a);
  const categories = normalizeCategories(profile.notification_categories);
  if (profile.notification_channels.length && !reminderDays.length) {
    throw new Error("Choose at least one reminder time, or turn reminders off.");
  }
  return {
    display_name: text(profile.display_name, 80), major: text(profile.major, 120), graduation_year: year,
    research_interests: interests(profile.research_interests), career_interests: interests(profile.career_interests),
    notification_channels: [...new Set(profile.notification_channels)], reminder_days_before: reminderDays,
    notification_categories: categories,
  };
}

/** Accepts only known categories and channels, filling gaps with defaults. Mirrors valid_notification_categories(). */
export function normalizeCategories(value: unknown): NotificationCategories {
  if (value === undefined || value === null) return structuredCloneCategories(DEFAULT_NOTIFICATION_CATEGORIES);
  const invalid = () => new Error("Choose valid message settings.");
  if (typeof value !== "object" || Array.isArray(value)) throw invalid();
  const input = value as Record<string, unknown>;
  if (Object.keys(input).some(key => !NOTIFICATION_CATEGORIES.some(entry => entry.id === key))) throw invalid();
  const result: NotificationCategories = {};
  for (const { id } of NOTIFICATION_CATEGORIES) {
    const raw = input[id] ?? {};
    if (typeof raw !== "object" || raw === null || Array.isArray(raw)) throw invalid();
    const settings = raw as Record<string, unknown>;
    if (Object.keys(settings).some(channel => !(channel === "in_app" || channel === "email") || !categorySupports(id, channel))) throw invalid();
    const entry: Partial<Record<NotificationChannel, boolean>> = {};
    for (const channel of ["in_app", "email"] as const) {
      if (!categorySupports(id, channel)) continue;
      const setting = settings[channel];
      if (setting !== undefined && typeof setting !== "boolean") throw invalid();
      entry[channel] = (setting as boolean | undefined) ?? DEFAULT_NOTIFICATION_CATEGORIES[id][channel] ?? false;
    }
    result[id] = entry;
  }
  return result;
}

export function profileProgress(profile: StudentProfile): number {
  return [profile.display_name, profile.major, profile.graduation_year,
    profile.research_interests.length, profile.career_interests.length].filter(Boolean).length;
}

export function hasBasicProfile(profile: StudentProfile): boolean {
  return Boolean(profile.display_name.trim() && profile.major.trim()
    && Number.isInteger(profile.graduation_year) && profile.graduation_year! >= 2000 && profile.graduation_year! <= 2100);
}

export function requireBasicProfile(profile: StudentProfile): StudentProfile {
  const cleaned = normalizeProfile(profile);
  if (!cleaned.display_name) throw new Error("Enter your name.");
  if (!cleaned.major) throw new Error("Enter your major or academic program. Undecided is welcome too.");
  if (cleaned.graduation_year === null) throw new Error("Enter your expected graduation year.");
  return cleaned;
}

/** Categories a student can choose to get by email when creating an account, in message center order. */
export const SIGNUP_EMAIL_CATEGORIES = NOTIFICATION_CATEGORIES.filter(category => categorySupports(category.id, "email"));

/** Keep only known, email-capable category ids; anything malformed counts as no choice. */
export function normalizeSignupEmailChoices(value: unknown): NotificationCategory[] {
  if (!Array.isArray(value) || value.length > SIGNUP_EMAIL_CATEGORIES.length) return [];
  if (!value.every(item => typeof item === "string" && SIGNUP_EMAIL_CATEGORIES.some(category => category.id === item))) return [];
  return SIGNUP_EMAIL_CATEGORIES.map(category => category.id).filter(id => value.includes(id));
}

/** Emails start off. Choosing any at sign-up turns on email for exactly those kinds and no others. */
export function applySignupEmailChoices(profile: StudentProfile, value: unknown): StudentProfile {
  const choices = normalizeSignupEmailChoices(value);
  if (!choices.length) return profile;
  const categories = structuredCloneCategories({ ...DEFAULT_NOTIFICATION_CATEGORIES, ...profile.notification_categories });
  for (const category of SIGNUP_EMAIL_CATEGORIES) {
    categories[category.id] = { ...categories[category.id], email: choices.includes(category.id) };
  }
  const channels = profile.notification_channels.includes("email") ? profile.notification_channels
    : [...profile.notification_channels, "email" as const];
  return { ...profile, notification_channels: channels, notification_categories: categories };
}

// Registration metadata survives email confirmation. Only fill missing basics;
// later profile edits and interests always take precedence over signup values.
export function mergeRegistrationProfile(profile: StudentProfile, metadata: unknown): StudentProfile {
  if (hasBasicProfile(profile) || !metadata || typeof metadata !== "object") return profile;
  const candidate = (metadata as Record<string, unknown>).compass_profile;
  if (!candidate || typeof candidate !== "object") return profile;
  let registered: StudentProfile;
  try {
    const fields = candidate as Record<string, unknown>;
    registered = requireBasicProfile({ ...emptyProfile, display_name: fields.display_name as string,
      major: fields.major as string, graduation_year: fields.graduation_year as number });
  } catch { return profile; }
  const merged = { ...profile, display_name: profile.display_name || registered.display_name,
    major: profile.major || registered.major, graduation_year: profile.graduation_year ?? registered.graduation_year };
  return applySignupEmailChoices(merged, (candidate as Record<string, unknown>).email_categories);
}

async function assertOwner(owner: string | null) {
  if (await currentUserId() !== owner) throw new Error("Your account changed. Reload your workspace before saving.");
}

export async function loadStudentProfile(owner: string | null): Promise<StudentProfile> {
  await assertOwner(owner);
  if (!owner) {
    const raw = localStorage.getItem(KEY);
    return raw ? normalizeProfile({ ...emptyProfile, ...JSON.parse(raw) }) : { ...emptyProfile };
  }
  const { data, error } = await supabase!.from("profiles").select(COLUMNS).eq("id", owner).maybeSingle();
  if (error) throw new Error("Could not load your profile: " + error.message);
  const stored = normalizeProfile({ ...emptyProfile, ...Object.fromEntries(Object.entries(data || {}).filter(([, value]) => value !== null)) });
  if (hasBasicProfile(stored)) return stored;
  const { data: auth } = await supabase!.auth.getSession();
  if (auth.session?.user.id !== owner) throw new Error("Your account changed. Reload your workspace before saving.");
  const restored = mergeRegistrationProfile(stored, auth.session.user.user_metadata);
  return restored === stored ? stored : saveStudentProfile(restored, owner);
}

export async function saveStudentProfile(profile: StudentProfile, owner: string | null): Promise<StudentProfile> {
  const cleaned = normalizeProfile(profile);
  await assertOwner(owner);
  if (!owner) localStorage.setItem(KEY, JSON.stringify(cleaned));
  else {
    const { error } = await supabase!.from("profiles").upsert({ id: owner, ...cleaned }, { onConflict: "id" });
    if (error) throw new Error("Could not save your profile: " + error.message);
  }
  return cleaned;
}

/** Asks the send-test-email Edge Function to email the signed-in student one sample. Returns the address it went to. */
export async function sendTestEmail(): Promise<string> {
  const fallback = "The test email could not be sent. Please try again in a moment.";
  if (!supabase) throw new Error("Sign in to send a test email.");
  const { data, error } = await supabase.functions.invoke("send-test-email", { body: {} });
  if (error) {
    const context = (error as { context?: unknown }).context;
    let message = fallback;
    if (context instanceof Response) {
      try { const body = await context.json(); if (typeof body?.error === "string") message = body.error; } catch { /* keep fallback */ }
    }
    throw new Error(message);
  }
  if (!data || typeof data.to !== "string") throw new Error(fallback);
  return data.to;
}
