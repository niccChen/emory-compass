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
};

export type NotificationChannel = "in_app" | "email";
export const STANDARD_REMINDER_DAYS = [30, 14, 7, 3, 1] as const;

export const emptyProfile: StudentProfile = {
  display_name: "", major: "", graduation_year: null, research_interests: [], career_interests: [],
  notification_channels: ["in_app"], reminder_days_before: [...STANDARD_REMINDER_DAYS],
};
const KEY = "emory-compass-profile";
const COLUMNS = "display_name,major,graduation_year,research_interests,career_interests,notification_channels,reminder_days_before";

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
  if (profile.notification_channels.length && !reminderDays.length) {
    throw new Error("Choose at least one reminder time, or turn reminders off.");
  }
  return {
    display_name: text(profile.display_name, 80), major: text(profile.major, 120), graduation_year: year,
    research_interests: interests(profile.research_interests), career_interests: interests(profile.career_interests),
    notification_channels: [...new Set(profile.notification_channels)], reminder_days_before: reminderDays,
  };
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
  return { ...profile, display_name: profile.display_name || registered.display_name,
    major: profile.major || registered.major, graduation_year: profile.graduation_year ?? registered.graduation_year };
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
