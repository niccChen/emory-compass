/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import assert from "node:assert/strict";
import { emailKindsOn, handleTestEmail, testEmailCopy, type Deps, type TestProfile } from "./handler.ts";
import { unsubscribeLink } from "../send-email-reminders/unsubscribe.ts";

const unsubscribeConfig = {
  secret: "test-secret",
  pageUrl: "https://example.github.io/compass-unsubscribe/",
  functionUrl: "https://x.supabase.co/functions/v1/unsubscribe",
};

const profile: TestProfile = {
  display_name: "Peter Chen",
  notification_channels: ["in_app", "email"],
  notification_categories: { daily_summary: { email: true }, overdue_alerts: { in_app: true, email: false } },
};

function deps(overrides: Partial<Deps> = {}) {
  const sent: Array<{ to: string; subject: string; key: string }> = [];
  const headers: Array<Record<string, string>> = [];
  const texts: string[] = [];
  const recorded: Array<{ id: string; status: string }> = [];
  const value: Deps = {
    appUrl: "http://localhost:3000",
    allowedOrigins: ["http://localhost:3000"],
    getUser: async token => token === "good" ? { id: "user-1", email: "peter.chen@emory.edu", email_confirmed: true } : null,
    loadProfile: async () => profile,
    claim: async () => ({ send_id: "send-1", wait_seconds: 0 }),
    unsubscribeLink: userId => unsubscribeLink(unsubscribeConfig, userId, "all"),
    send: async (to, copy, key, extra) => {
      sent.push({ to, subject: copy.subject, key });
      headers.push(extra);
      texts.push(copy.text);
      return "re_123";
    },
    record: async (id, result) => { recorded.push({ id, status: result.status }); },
    ...overrides,
  };
  return { value, sent, recorded, headers, texts };
}

const post = (headers: Record<string, string> = {}, body = "{}") =>
  new Request("https://x.supabase.co/functions/v1/send-test-email", { method: "POST", headers: { origin: "http://localhost:3000", ...headers }, body });

Deno.test("sends one email to the signed-in student's own address", async () => {
  const d = deps();
  const response = await handleTestEmail(post({ authorization: "Bearer good" }), d.value);
  assert.equal(response.status, 200);
  assert.deepEqual(await response.json(), { sent: true, to: "peter.chen@emory.edu" });
  assert.deepEqual(d.sent, [{ to: "peter.chen@emory.edu", subject: "Test email from Emory Compass", key: "test/send-1" }]);
  assert.deepEqual(d.recorded, [{ id: "send-1", status: "sent" }]);
  assert.equal(response.headers.get("access-control-allow-origin"), "http://localhost:3000");
});

Deno.test("ignores any recipient in the request body", async () => {
  const d = deps();
  await handleTestEmail(post({ authorization: "Bearer good" }, JSON.stringify({ to: "someone.else@gmail.com" })), d.value);
  assert.equal(d.sent[0].to, "peter.chen@emory.edu");
});

Deno.test("refuses requests without a valid sign-in", async () => {
  for (const headers of [{}, { authorization: "Bearer bad" }, { authorization: "good" }] as Record<string, string>[]) {
    const d = deps();
    const response = await handleTestEmail(post(headers), d.value);
    assert.equal(response.status, 401);
    assert.equal(d.sent.length, 0);
  }
});

Deno.test("refuses unconfirmed or non-Emory accounts", async () => {
  for (const user of [{ id: "u", email: "peter.chen@emory.edu", email_confirmed: false }, { id: "u", email: "x@gmail.com", email_confirmed: true }]) {
    const d = deps({ getUser: async () => user });
    assert.equal((await handleTestEmail(post({ authorization: "Bearer good" }), d.value)).status, 403);
    assert.equal(d.sent.length, 0);
  }
});

Deno.test("needs Email reminders turned on and saved", async () => {
  const d = deps({ loadProfile: async () => ({ ...profile, notification_channels: ["in_app"] }) });
  const response = await handleTestEmail(post({ authorization: "Bearer good" }), d.value);
  assert.equal(response.status, 403);
  assert.match((await response.json()).error, /Email reminders/);
  assert.equal(d.sent.length, 0);
});

Deno.test("rate limit returns 429 with minutes to wait and sends nothing", async () => {
  const d = deps({ claim: async () => ({ send_id: null, wait_seconds: 125 }) });
  const response = await handleTestEmail(post({ authorization: "Bearer good" }), d.value);
  assert.equal(response.status, 429);
  assert.match((await response.json()).error, /in 3 minutes/);
  assert.equal(d.sent.length, 0);
});

Deno.test("a provider failure is recorded and reported without details", async () => {
  const d = deps({ send: async () => { throw new Error("Resend: invalid api key re_secret"); } });
  const response = await handleTestEmail(post({ authorization: "Bearer good" }), d.value);
  assert.equal(response.status, 502);
  assert.doesNotMatch(JSON.stringify(await response.json()), /re_secret/);
  assert.deepEqual(d.recorded, [{ id: "send-1", status: "failed" }]);
});

Deno.test("unexpected errors still answer with CORS headers", async () => {
  const d = deps({ loadProfile: async () => { throw new Error("db down"); } });
  const response = await handleTestEmail(post({ authorization: "Bearer good" }), d.value);
  assert.equal(response.status, 500);
  assert.equal(response.headers.get("access-control-allow-origin"), "http://localhost:3000");
});

Deno.test("CORS preflight is answered only for allowed origins", async () => {
  const d = deps();
  const ok = await handleTestEmail(new Request("https://x", { method: "OPTIONS", headers: { origin: "http://localhost:3000" } }), d.value);
  assert.equal(ok.status, 204);
  assert.equal(ok.headers.get("access-control-allow-origin"), "http://localhost:3000");
  const other = await handleTestEmail(new Request("https://x", { method: "OPTIONS", headers: { origin: "https://evil.example" } }), d.value);
  assert.equal(other.headers.get("access-control-allow-origin"), null);
  assert.equal((await handleTestEmail(new Request("https://x", { method: "GET" }), d.value)).status, 405);
});

Deno.test("the email lists exactly the kinds the student gets by email", () => {
  assert.deepEqual(emailKindsOn(profile), ["Deadline reminders", "Daily summary", "Event changes"]);
  assert.deepEqual(emailKindsOn({ ...profile, notification_channels: ["in_app"] }), []);
  const copy = testEmailCopy(profile, "http://localhost:3000");
  assert.match(copy.text, /^Hi Peter,/);
  assert.match(copy.text, /You get these by email: Deadline reminders, Daily summary, Event changes\./);
  assert.match(copy.text, /Turned off: Overdue alerts, New for you\./);
  assert.match(copy.text, /http:\/\/localhost:3000\/plan\?section=profile/);
  assert.doesNotMatch(copy.text, /\n\n\n/);
});

Deno.test("names are escaped in the HTML version", () => {
  const copy = testEmailCopy({ ...profile, display_name: "<script>x</script> Lee" }, "http://localhost:3000");
  assert.doesNotMatch(copy.html, /<script>/);
  assert.match(copy.html, /&lt;script&gt;/);
});

Deno.test("the test email carries an unsubscribe link and one-click headers", async () => {
  const d = deps({ getUser: async () => ({ id: "00000000-0000-4000-8000-0000000000a1", email: "peter.chen@emory.edu", email_confirmed: true }) });
  const response = await handleTestEmail(post({ authorization: "Bearer good" }), d.value);
  assert.equal(response.status, 200);
  assert.match(d.texts[0], /Unsubscribe from all Compass emails: https:\/\/example\.github\.io\/compass-unsubscribe\/\?u=/);
  assert.equal(d.headers[0]["List-Unsubscribe-Post"], "List-Unsubscribe=One-Click");
  assert.match(d.headers[0]["List-Unsubscribe"], /^<https:\/\/x\.supabase\.co\/functions\/v1\/unsubscribe\?u=.+&c=all&s=.+>$/);
});

Deno.test("the test email copy keeps working without a link", () => {
  const copy = testEmailCopy(profile, "http://localhost:3000");
  assert.equal(copy.text.includes("Unsubscribe"), false);
});
