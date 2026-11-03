import { createClient } from "npm:@supabase/supabase-js@2";
import { easternDate, reminderCopy, type ClaimedReminder } from "./email.ts";

const jsonHeaders = { "content-type": "application/json" };

Deno.serve(async (request) => {
  if (request.method !== "POST") {
    return new Response(JSON.stringify({ error: "Method not allowed" }), {
      status: 405,
      headers: jsonHeaders,
    });
  }

  const cronSecret = Deno.env.get("EMAIL_REMINDER_CRON_SECRET");
  if (!cronSecret || request.headers.get("x-cron-secret") !== cronSecret) {
    return new Response(JSON.stringify({ error: "Unauthorized" }), {
      status: 401,
      headers: jsonHeaders,
    });
  }

  const supabaseUrl = Deno.env.get("SUPABASE_URL");
  const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
  const resendKey = Deno.env.get("RESEND_API_KEY");
  const fromEmail = Deno.env.get("REMINDER_FROM_EMAIL");
  const appUrl = Deno.env.get("APP_URL");
  if (!supabaseUrl || !serviceRoleKey || !resendKey || !fromEmail || !appUrl) {
    return new Response(JSON.stringify({ error: "Email reminder secrets are incomplete" }), {
      status: 500,
      headers: jsonHeaders,
    });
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

  const { data, error } = await supabase.rpc("claim_email_reminders", {
    p_run_date: runDate,
    p_limit: limit,
  });
  if (error) {
    return new Response(JSON.stringify({ error: error.message }), {
      status: 500,
      headers: jsonHeaders,
    });
  }

  const reminders = (data ?? []) as ClaimedReminder[];
  const results = [];
  for (const reminder of reminders) {
    try {
      const copy = reminderCopy(reminder, appUrl);
      const response = await fetch("https://api.resend.com/emails", {
        method: "POST",
        headers: {
          authorization: `Bearer ${resendKey}`,
          "content-type": "application/json",
          "idempotency-key": `deadline/${reminder.delivery_id}`,
        },
        body: JSON.stringify({
          from: fromEmail,
          to: [reminder.recipient_email],
          subject: copy.subject,
          text: copy.text,
          html: copy.html,
        }),
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload?.message || `Resend returned ${response.status}`);

      await supabase.from("email_reminder_deliveries").update({
        status: "sent",
        provider_message_id: payload.id,
        sent_at: new Date().toISOString(),
        last_error: null,
      }).eq("id", reminder.delivery_id);
      results.push({ delivery_id: reminder.delivery_id, status: "sent" });
    } catch (error) {
      const message = error instanceof Error ? error.message : "Unknown email error";
      await supabase.from("email_reminder_deliveries").update({
        status: "failed",
        last_error: message.slice(0, 1000),
      }).eq("id", reminder.delivery_id);
      results.push({ delivery_id: reminder.delivery_id, status: "failed", error: message });
    }
  }

  return new Response(JSON.stringify({ run_date: runDate, claimed: reminders.length, results }), {
    status: 200,
    headers: jsonHeaders,
  });
});
