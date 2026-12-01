/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import { createClient } from "npm:@supabase/supabase-js@2";
import { handleTestEmail, type TestProfile } from "./handler.ts";
import { unsubscribeLink } from "../send-email-reminders/unsubscribe.ts";

// Verify JWT stays on for this function: only a signed-in student can call it.
Deno.serve(async (request) => {
  const supabaseUrl = Deno.env.get("SUPABASE_URL");
  const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
  const resendKey = Deno.env.get("RESEND_API_KEY");
  const fromEmail = Deno.env.get("REMINDER_FROM_EMAIL");
  const appUrl = Deno.env.get("APP_URL");
  const unsubscribeSecret = Deno.env.get("UNSUBSCRIBE_SECRET");
  const unsubscribePage = Deno.env.get("UNSUBSCRIBE_PAGE_URL");
  if (!supabaseUrl || !serviceRoleKey || !resendKey || !fromEmail || !appUrl || !unsubscribeSecret || !unsubscribePage) {
    return new Response(JSON.stringify({ error: "Email settings are incomplete" }), { status: 500, headers: { "content-type": "application/json" } });
  }
  const supabase = createClient(supabaseUrl, serviceRoleKey, { auth: { persistSession: false, autoRefreshToken: false } });
  return handleTestEmail(request, {
    appUrl,
    allowedOrigins: [new URL(appUrl).origin, "http://localhost:3000"],
    async getUser(token) {
      const { data, error } = await supabase.auth.getUser(token);
      if (error || !data.user?.email) return null;
      return { id: data.user.id, email: data.user.email, email_confirmed: Boolean(data.user.email_confirmed_at) };
    },
    async loadProfile(userId) {
      const { data, error } = await supabase.from("profiles")
        .select("display_name,notification_channels,notification_categories").eq("id", userId).maybeSingle();
      if (error) throw new Error(error.message);
      return data as TestProfile | null;
    },
    async claim(userId) {
      const { data, error } = await supabase.rpc("claim_test_email", { p_user_id: userId });
      if (error) throw new Error(error.message);
      const row = (data ?? [])[0] ?? { send_id: null, wait_seconds: 600 };
      return { send_id: row.send_id, wait_seconds: row.wait_seconds };
    },
    unsubscribeLink: userId => unsubscribeLink({
      secret: unsubscribeSecret,
      pageUrl: unsubscribePage,
      functionUrl: `${supabaseUrl.replace(/\/$/, "")}/functions/v1/unsubscribe`,
    }, userId, "all"),
    async send(to, copy, idempotencyKey, headers) {
      const response = await fetch("https://api.resend.com/emails", {
        method: "POST",
        headers: { authorization: `Bearer ${resendKey}`, "content-type": "application/json", "idempotency-key": idempotencyKey },
        body: JSON.stringify({ from: fromEmail, to: [to], subject: copy.subject, text: copy.text, html: copy.html, headers }),
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(payload?.message || `Resend returned ${response.status}`);
      return payload.id as string | undefined;
    },
    async record(sendId, result) {
      await supabase.from("email_test_sends").update(result).eq("id", sendId);
    },
  });
});
