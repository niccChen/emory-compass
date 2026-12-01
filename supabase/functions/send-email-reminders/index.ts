/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import { createClient } from "npm:@supabase/supabase-js@2";
import {
  easternDate,
  groupMessages,
  messageCopy,
  reminderCopy,
  type ClaimedMessage,
  type ClaimedReminder,
} from "./email.ts";
import { unsubscribeHeaders, unsubscribeLink, type UnsubscribeConfig, type UnsubscribeScope } from "./unsubscribe.ts";

const jsonHeaders = { "content-type": "application/json" };

function json(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: jsonHeaders });
}

Deno.serve(async (request) => {
  if (request.method !== "POST") return json({ error: "Method not allowed" }, 405);

  const cronSecret = Deno.env.get("EMAIL_REMINDER_CRON_SECRET");
  if (!cronSecret || request.headers.get("x-cron-secret") !== cronSecret) {
    return json({ error: "Unauthorized" }, 401);
  }

  const supabaseUrl = Deno.env.get("SUPABASE_URL");
  const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
  const resendKey = Deno.env.get("RESEND_API_KEY");
  const fromEmail = Deno.env.get("REMINDER_FROM_EMAIL");
  const appUrl = Deno.env.get("APP_URL");
  const unsubscribeSecret = Deno.env.get("UNSUBSCRIBE_SECRET");
  const unsubscribePage = Deno.env.get("UNSUBSCRIBE_PAGE_URL");
  if (!supabaseUrl || !serviceRoleKey || !resendKey || !fromEmail || !appUrl || !unsubscribeSecret || !unsubscribePage) {
    return json({ error: "Email reminder secrets are incomplete" }, 500);
  }
  const unsubscribe: UnsubscribeConfig = {
    secret: unsubscribeSecret,
    pageUrl: unsubscribePage,
    functionUrl: `${supabaseUrl.replace(/\/$/, "")}/functions/v1/unsubscribe`,
  };
  const linkFor = (userId: string, scope: UnsubscribeScope) => unsubscribeLink(unsubscribe, userId, scope);

  let body: { run_date?: string; limit?: number } = {};
  try {
    body = await request.json();
  } catch {
    // Scheduled requests may omit a body.
  }
  const runDate = body.run_date && /^\d{4}-\d{2}-\d{2}$/.test(body.run_date)
    ? body.run_date
    : easternDate();
  const limit = Math.max(1, Math.min(body.limit ?? 100, 500));
  const supabase = createClient(supabaseUrl, serviceRoleKey, {
    auth: { persistSession: false, autoRefreshToken: false },
  });

  async function send(to: string, copy: { subject: string; text: string; html: string }, idempotencyKey: string,
    headers: Record<string, string>) {
    const response = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: {
        authorization: `Bearer ${resendKey}`,
        "content-type": "application/json",
        "idempotency-key": idempotencyKey,
      },
      body: JSON.stringify({ from: fromEmail, to: [to], subject: copy.subject, text: copy.text, html: copy.html, headers }),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(payload?.message || `Resend returned ${response.status}`);
    return payload.id as string | undefined;
  }

  // 1. Lead-time deadline reminders: one email per reminder occurrence.
  const reminderClaim = await supabase.rpc("claim_email_reminders", { p_run_date: runDate, p_limit: limit });
  if (reminderClaim.error) return json({ error: reminderClaim.error.message }, 500);
  const reminders = (reminderClaim.data ?? []) as ClaimedReminder[];
  const reminderResults = [];
  // The claim result has no user id, so read it from the delivery rows to sign the unsubscribe link.
  const owners = new Map<string, string>();
  if (reminders.length) {
    const lookup = await supabase.from("email_reminder_deliveries").select("id,user_id")
      .in("id", reminders.map(reminder => reminder.delivery_id));
    if (lookup.error) return json({ error: lookup.error.message }, 500);
    for (const row of lookup.data ?? []) owners.set(row.id, row.user_id);
  }
  for (const reminder of reminders) {
    try {
      const owner = owners.get(reminder.delivery_id);
      if (!owner) throw new Error("Reminder owner not found");
      const link = await linkFor(owner, "deadline_reminders");
      const id = await send(reminder.recipient_email, reminderCopy(reminder, appUrl, link), `deadline/${reminder.delivery_id}`,
        unsubscribeHeaders(link));
      await supabase.from("email_reminder_deliveries").update({
        status: "sent", provider_message_id: id, sent_at: new Date().toISOString(), last_error: null,
      }).eq("id", reminder.delivery_id);
      reminderResults.push({ delivery_id: reminder.delivery_id, status: "sent" });
    } catch (error) {
      const message = error instanceof Error ? error.message : "Unknown email error";
      await supabase.from("email_reminder_deliveries").update({ status: "failed", last_error: message.slice(0, 1000) })
        .eq("id", reminder.delivery_id);
      reminderResults.push({ delivery_id: reminder.delivery_id, status: "failed", error: message });
    }
  }

  // 2. Message center categories: one email per student and category, listing every claimed item.
  const messageClaim = await supabase.rpc("claim_email_messages", { p_run_date: runDate, p_limit: limit * 2 });
  if (messageClaim.error) {
    return json({ run_date: runDate, claimed: reminders.length, results: reminderResults, messages_error: messageClaim.error.message }, 500);
  }
  const groups = groupMessages((messageClaim.data ?? []) as ClaimedMessage[]);
  const messageResults = [];
  for (const group of groups) {
    const ids = group.items.map(item => item.delivery_id);
    try {
      const link = await linkFor(group.user_id, group.category);
      const id = await send(group.recipient_email, messageCopy(group, appUrl, runDate, link),
        `${group.category}/${runDate}/${[...ids].sort().join(",").slice(0, 200)}`, unsubscribeHeaders(link));
      await supabase.from("email_message_deliveries").update({
        status: "sent", provider_message_id: id, sent_at: new Date().toISOString(), last_error: null,
      }).in("id", ids);
      messageResults.push({ category: group.category, items: ids.length, status: "sent" });
    } catch (error) {
      const message = error instanceof Error ? error.message : "Unknown email error";
      await supabase.from("email_message_deliveries").update({ status: "failed", last_error: message.slice(0, 1000) })
        .in("id", ids);
      messageResults.push({ category: group.category, items: ids.length, status: "failed", error: message });
    }
  }

  return json({
    run_date: runDate,
    claimed: reminders.length,
    results: reminderResults,
    messages_claimed: groups.reduce((total, group) => total + group.items.length, 0),
    message_emails: messageResults,
  });
});
