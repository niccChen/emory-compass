/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import { escapeHtml, mySpaceUrl } from "../send-email-reminders/email.ts";
import { unsubscribeHeaders, unsubscribeLabel, unsubscribeLine, type UnsubscribeLink } from "../send-email-reminders/unsubscribe.ts";

export type Channel = "in_app" | "email";
export type Categories = Record<string, Partial<Record<Channel, boolean>>>;
export type TestProfile = {
  display_name: string | null;
  notification_channels: Channel[];
  notification_categories: Categories | null;
};
export type VerifiedUser = { id: string; email: string; email_confirmed: boolean };

/** Email-capable message kinds, in My profile order, with the SQL defaults from notification_default(). */
export const EMAIL_KINDS = [
  { id: "deadline_reminders", label: "Deadline reminders", default: true },
  { id: "overdue_alerts", label: "Overdue alerts", default: true },
  { id: "daily_summary", label: "Daily summary", default: false },
  { id: "new_matches", label: "New for you", default: false },
  { id: "event_changes", label: "Event changes", default: true },
] as const;

export function emailKindsOn(profile: TestProfile): string[] {
  if (!profile.notification_channels.includes("email")) return [];
  return EMAIL_KINDS.filter(kind => profile.notification_categories?.[kind.id]?.email ?? kind.default).map(kind => kind.label);
}

export function testEmailCopy(profile: TestProfile, appUrl: string, unsubscribe?: UnsubscribeLink) {
  const firstName = profile.display_name?.trim().split(/\s+/)[0] || "there";
  const planUrl = mySpaceUrl(appUrl);
  const settingsUrl = `${planUrl}?section=profile`;
  const on = emailKindsOn(profile);
  const off = EMAIL_KINDS.map(kind => kind.label).filter(label => !on.includes(label));
  const subject = "Test email from Emory Compass";
  const text = [
    `Hi ${firstName},`,
    "",
    "You asked for a test email, so here it is. This is what Compass emails look like.",
    "",
    on.length ? `You get these by email: ${on.join(", ")}.` : "You have no kinds of email turned on yet.",
    off.length ? `Turned off: ${off.join(", ")}.` : "",
    "",
    `Open My Space: ${planUrl}`,
    `Change which messages you get: ${settingsUrl}`,
    unsubscribe ? unsubscribeLine(unsubscribe) : "",
  ].filter((line, index, lines) => line || lines[index - 1]).join("\n");
  const list = (items: string[]) => items.map(item => `<li>${escapeHtml(item)}</li>`).join("");
  const html = `
    <p>Hi ${escapeHtml(firstName)},</p>
    <p>You asked for a test email, so here it is. This is what Compass emails look like.</p>
    ${on.length ? `<p><strong>You get these by email:</strong></p><ul>${list(on)}</ul>` : "<p>You have no kinds of email turned on yet.</p>"}
    ${off.length ? `<p style="color:#6b7480">Turned off: ${escapeHtml(off.join(", "))}</p>` : ""}
    <p><a href="${escapeHtml(planUrl)}">Open My Space</a></p>
    <p style="color:#6b7480;font-size:12px">Change which messages you get in <a href="${escapeHtml(settingsUrl)}">My profile · Message center</a>.${
      unsubscribe ? ` <a href="${escapeHtml(unsubscribe.pageUrl)}">${escapeHtml(unsubscribeLabel(unsubscribe))}</a>` : ""}</p>
  `;
  return { subject, text, html };
}

export type Deps = {
  appUrl: string;
  allowedOrigins: string[];
  getUser: (token: string) => Promise<VerifiedUser | null>;
  loadProfile: (userId: string) => Promise<TestProfile | null>;
  claim: (userId: string) => Promise<{ send_id: string | null; wait_seconds: number }>;
  /** Signed "turn off all Compass email" link for this student. */
  unsubscribeLink: (userId: string) => Promise<UnsubscribeLink>;
  send: (to: string, copy: { subject: string; text: string; html: string }, idempotencyKey: string,
    headers: Record<string, string>) => Promise<string | undefined>;
  record: (sendId: string, result: { status: "sent" | "failed"; provider_message_id?: string; last_error?: string }) => Promise<void>;
};

const EMORY_EMAIL = /^[^@\s]+@emory\.edu$/i;

function corsHeaders(origin: string | null, allowed: string[]): Record<string, string> {
  const headers: Record<string, string> = { "vary": "origin" };
  if (origin && allowed.includes(origin)) {
    headers["access-control-allow-origin"] = origin;
    headers["access-control-allow-headers"] = "authorization, x-client-info, apikey, content-type";
    headers["access-control-allow-methods"] = "POST, OPTIONS";
  }
  return headers;
}

/**
 * Sends one sample email to the signed-in student. The recipient always comes from the
 * verified sign-in token, never from the request body, so nobody can email someone else.
 */
export async function handleTestEmail(request: Request, deps: Deps): Promise<Response> {
  const cors = corsHeaders(request.headers.get("origin"), deps.allowedOrigins);
  const json = (body: unknown, status = 200) =>
    new Response(JSON.stringify(body), { status, headers: { ...cors, "content-type": "application/json" } });
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });
  if (request.method !== "POST") return json({ error: "Method not allowed" }, 405);
  try {
    return await sendForVerifiedUser(request, deps, json);
  } catch {
    return json({ error: "The test email could not be sent. Please try again in a moment." }, 500);
  }
}

async function sendForVerifiedUser(request: Request, deps: Deps, json: (body: unknown, status?: number) => Response) {
  const token = request.headers.get("authorization")?.match(/^Bearer\s+(.+)$/i)?.[1];
  const user = token ? await deps.getUser(token) : null;
  if (!user) return json({ error: "Sign in to send a test email." }, 401);
  if (!user.email_confirmed || !EMORY_EMAIL.test(user.email)) {
    return json({ error: "Confirm your Emory email before sending a test email." }, 403);
  }
  const profile = await deps.loadProfile(user.id);
  if (!profile || !profile.notification_channels.includes("email")) {
    return json({ error: "Turn on Email reminders and save your profile first." }, 403);
  }
  const claimed = await deps.claim(user.id);
  if (!claimed.send_id) {
    const minutes = Math.max(1, Math.ceil(claimed.wait_seconds / 60));
    return json({ error: `You can send another test email in ${minutes} minute${minutes === 1 ? "" : "s"}.`, wait_seconds: claimed.wait_seconds }, 429);
  }
  try {
    const link = await deps.unsubscribeLink(user.id);
    const id = await deps.send(user.email, testEmailCopy(profile, deps.appUrl, link), `test/${claimed.send_id}`,
      unsubscribeHeaders(link));
    await deps.record(claimed.send_id, { status: "sent", provider_message_id: id });
    return json({ sent: true, to: user.email });
  } catch (error) {
    const message = error instanceof Error ? error.message : "Unknown email error";
    await deps.record(claimed.send_id, { status: "failed", last_error: message.slice(0, 1000) });
    return json({ error: "The test email could not be sent. Please try again in a moment." }, 502);
  }
}
