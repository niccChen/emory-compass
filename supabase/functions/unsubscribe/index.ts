/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import { createClient } from "npm:@supabase/supabase-js@2";
import { handleUnsubscribe } from "./handler.ts";

// Verify JWT is OFF for this function: links are clicked from an inbox, with no sign-in.
// The HMAC signature on each link (UNSUBSCRIBE_SECRET) is what authorizes the change.
Deno.serve(async (request) => {
  const supabaseUrl = Deno.env.get("SUPABASE_URL");
  const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
  const secret = Deno.env.get("UNSUBSCRIBE_SECRET");
  if (!supabaseUrl || !serviceRoleKey || !secret) {
    return new Response(JSON.stringify({ error: "Unsubscribe is not configured" }), {
      status: 500, headers: { "content-type": "application/json", "access-control-allow-origin": "*" },
    });
  }
  const supabase = createClient(supabaseUrl, serviceRoleKey, { auth: { persistSession: false, autoRefreshToken: false } });
  return handleUnsubscribe(request, {
    secret,
    async unsubscribe(userId, scope, source) {
      const { data, error } = await supabase.rpc("unsubscribe_email", { p_user_id: userId, p_category: scope, p_source: source });
      if (error) throw new Error(error.message);
      return data === true;
    },
  });
});
