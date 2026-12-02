/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

// Signed unsubscribe links. A link names one student and one email category ("all" turns
// every Compass email off). The signature is an HMAC of both with UNSUBSCRIBE_SECRET, so a
// link cannot be edited to unsubscribe someone else, and nobody has to sign in to use it.

export const EMAIL_CATEGORIES = [
  "deadline_reminders",
  "overdue_alerts",
  "daily_summary",
  "new_matches",
  "event_changes",
] as const;
export type EmailCategory = typeof EMAIL_CATEGORIES[number];
export type UnsubscribeScope = EmailCategory | "all";

export const CATEGORY_LABELS: Record<UnsubscribeScope, string> = {
  deadline_reminders: "deadline reminder",
  overdue_alerts: "overdue alert",
  daily_summary: "daily summary",
  new_matches: "New for you",
  event_changes: "event change",
  all: "Compass",
};

export function isScope(value: unknown): value is UnsubscribeScope {
  return value === "all" || (EMAIL_CATEGORIES as readonly unknown[]).includes(value);
}

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function base64url(bytes: ArrayBuffer): string {
  return btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export async function signUnsubscribe(secret: string, userId: string, scope: UnsubscribeScope): Promise<string> {
  if (!secret) throw new Error("UNSUBSCRIBE_SECRET is missing");
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const signature = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(`unsubscribe:${userId.toLowerCase()}:${scope}`));
  return base64url(signature);
}

export async function verifyUnsubscribe(secret: string, userId: unknown, scope: unknown, signature: unknown): Promise<boolean> {
  if (typeof userId !== "string" || !UUID.test(userId) || !isScope(scope) || typeof signature !== "string" || !secret) return false;
  const expected = await signUnsubscribe(secret, userId, scope);
  if (expected.length !== signature.length) return false;
  let difference = 0;
  for (let i = 0; i < expected.length; i++) difference |= expected.charCodeAt(i) ^ signature.charCodeAt(i);
  return difference === 0;
}

export type UnsubscribeConfig = {
  secret: string;
  /** Public page with the Unsubscribe buttons (opened from the link in the email). */
  pageUrl: string;
  /** The unsubscribe Edge Function, used by mail apps' one-click Unsubscribe button. */
  functionUrl: string;
};

export type UnsubscribeLink = { pageUrl: string; oneClickUrl: string; scope: UnsubscribeScope };

function withParams(base: string, params: Record<string, string>): string {
  const url = new URL(base);
  if (!["http:", "https:"].includes(url.protocol)) throw new Error("Unsubscribe URLs must use HTTP or HTTPS");
  for (const [key, value] of Object.entries(params)) url.searchParams.set(key, value);
  return url.toString();
}

export async function unsubscribeLink(config: UnsubscribeConfig, userId: string, scope: UnsubscribeScope): Promise<UnsubscribeLink> {
  const params = { u: userId, c: scope, s: await signUnsubscribe(config.secret, userId, scope) };
  return { pageUrl: withParams(config.pageUrl, params), oneClickUrl: withParams(config.functionUrl, params), scope };
}

/** RFC 8058 headers so Gmail, Outlook and Apple Mail show their own one-click Unsubscribe button. */
export function unsubscribeHeaders(link: UnsubscribeLink): Record<string, string> {
  return {
    "List-Unsubscribe": `<${link.oneClickUrl}>`,
    "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
  };
}

export function unsubscribeLine(link: UnsubscribeLink): string {
  return link.scope === "all"
    ? `Unsubscribe from all Compass emails: ${link.pageUrl}`
    : `Unsubscribe from ${CATEGORY_LABELS[link.scope]} emails: ${link.pageUrl}`;
}

export function unsubscribeLabel(link: UnsubscribeLink): string {
  return link.scope === "all" ? "Unsubscribe from all Compass emails" : `Unsubscribe from ${CATEGORY_LABELS[link.scope]} emails`;
}
