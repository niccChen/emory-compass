import { createClient } from "npm:@supabase/supabase-js@2";
import {
  easternDate,
  groupMessages,
  messageCopy,
  reminderCopy,
  type ClaimedMessage,
  type ClaimedReminder,
} from "./email.ts";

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
  if (!supabaseUrl || !serviceRoleKey || !resendKey || !fromEmail || !appUrl) {
    return json({ error: "Email reminder secrets are incomplete" }, 500);
  }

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

  async function send(to: string, copy: { subject: string; text: string; html: string }, idempotencyKey: string) {
    const response = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: {
        authorization: `Bearer ${resendKey}`,
        "content-type": "application/json",
        "idempotency-key": idempotencyKey,
      },
      body: JSON.stringify({ from: fromEmail, to: [to], subject: copy.subject, text: copy.text, html: copy.html }),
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
  for (const reminder of reminders) {
    try {
      const id = await send(reminder.recipient_email, reminderCopy(reminder, appUrl), `deadline/${reminder.delivery_id}`);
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
      const id = await send(group.recipient_email, messageCopy(group, appUrl, runDate),
        `${group.category}/${runDate}/${[...ids].sort().join(",").slice(0, 200)}`);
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
