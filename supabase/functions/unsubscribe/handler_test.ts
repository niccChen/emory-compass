/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import assert from "node:assert/strict";
import { handleUnsubscribe, type UnsubscribeDeps } from "./handler.ts";
import { signUnsubscribe, unsubscribeHeaders, unsubscribeLink, verifyUnsubscribe } from "../send-email-reminders/unsubscribe.ts";

const SECRET = "test-secret-value";
const USER = "00000000-0000-4000-8000-0000000000a1";
const OTHER = "00000000-0000-4000-8000-0000000000b2";
const BASE = "https://x.supabase.co/functions/v1/unsubscribe";

function deps(found = true) {
  const calls: Array<{ userId: string; scope: string; source: string }> = [];
  const value: UnsubscribeDeps = {
    secret: SECRET,
    unsubscribe: async (userId, scope, source) => { calls.push({ userId, scope, source }); return found; },
  };
  return { value, calls };
}

async function params(userId = USER, scope: "overdue_alerts" | "all" = "overdue_alerts") {
  return { u: userId, c: scope, s: await signUnsubscribe(SECRET, userId, scope) };
}

Deno.test("signatures verify only for the same student and category", async () => {
  const p = await params();
  assert.equal(await verifyUnsubscribe(SECRET, p.u, p.c, p.s), true);
  assert.equal(await verifyUnsubscribe(SECRET, OTHER, p.c, p.s), false);
  assert.equal(await verifyUnsubscribe(SECRET, p.u, "all", p.s), false);
  assert.equal(await verifyUnsubscribe("another-secret", p.u, p.c, p.s), false);
  assert.equal(await verifyUnsubscribe(SECRET, p.u, "marketing", p.s), false);
  assert.equal(await verifyUnsubscribe(SECRET, "not-a-uuid", p.c, p.s), false);
});

Deno.test("GET checks the link without changing anything", async () => {
  const d = deps();
  const p = await params();
  const response = await handleUnsubscribe(new Request(`${BASE}?${new URLSearchParams(p)}`), d.value);
  assert.equal(response.status, 200);
  assert.deepEqual(await response.json(), { valid: true, scope: "overdue_alerts", label: "overdue alert" });
  assert.deepEqual(d.calls, []);
});

Deno.test("GET rejects an edited link", async () => {
  const p = await params();
  const response = await handleUnsubscribe(new Request(`${BASE}?${new URLSearchParams({ ...p, u: OTHER })}`), deps().value);
  assert.equal(response.status, 400);
});

Deno.test("page button turns off one category", async () => {
  const d = deps();
  const response = await handleUnsubscribe(new Request(BASE, {
    method: "POST", headers: { "content-type": "application/json" },
    body: JSON.stringify({ ...await params(), scope: "category" }),
  }), d.value);
  assert.equal(response.status, 200);
  assert.deepEqual(await response.json(), { unsubscribed: true, scope: "overdue_alerts", label: "overdue alert" });
  assert.deepEqual(d.calls, [{ userId: USER, scope: "overdue_alerts", source: "link" }]);
});

Deno.test("page button can turn off all email from a category link", async () => {
  const d = deps();
  const response = await handleUnsubscribe(new Request(BASE, {
    method: "POST", headers: { "content-type": "application/json" },
    body: JSON.stringify({ ...await params(), scope: "all" }),
  }), d.value);
  assert.equal(response.status, 200);
  assert.deepEqual(d.calls, [{ userId: USER, scope: "all", source: "link" }]);
});

Deno.test("mail app one-click POST uses the link's own category", async () => {
  const d = deps();
  const response = await handleUnsubscribe(new Request(`${BASE}?${new URLSearchParams(await params())}`, {
    method: "POST", headers: { "content-type": "application/x-www-form-urlencoded" }, body: "List-Unsubscribe=One-Click",
  }), d.value);
  assert.equal(response.status, 200);
  assert.deepEqual(d.calls, [{ userId: USER, scope: "overdue_alerts", source: "one_click" }]);
});

Deno.test("an invalid signature changes nothing", async () => {
  const d = deps();
  const response = await handleUnsubscribe(new Request(BASE, {
    method: "POST", headers: { "content-type": "application/json" },
    body: JSON.stringify({ ...await params(), s: "forged", scope: "all" }),
  }), d.value);
  assert.equal(response.status, 400);
  assert.deepEqual(d.calls, []);
});

Deno.test("an unknown scope is refused", async () => {
  const d = deps();
  const response = await handleUnsubscribe(new Request(BASE, {
    method: "POST", headers: { "content-type": "application/json" },
    body: JSON.stringify({ ...await params(), scope: "everything" }),
  }), d.value);
  assert.equal(response.status, 400);
  assert.deepEqual(d.calls, []);
});

Deno.test("a deleted account returns 404", async () => {
  const response = await handleUnsubscribe(new Request(BASE, {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(await params()),
  }), deps(false).value);
  assert.equal(response.status, 404);
});

Deno.test("links and RFC 8058 headers carry the signed parameters", async () => {
  const link = await unsubscribeLink({ secret: SECRET, pageUrl: "https://example.org/unsubscribe/", functionUrl: BASE }, USER, "all");
  const page = new URL(link.pageUrl);
  assert.equal(page.origin + page.pathname, "https://example.org/unsubscribe/");
  assert.equal(await verifyUnsubscribe(SECRET, page.searchParams.get("u"), page.searchParams.get("c"), page.searchParams.get("s")), true);
  assert.deepEqual(unsubscribeHeaders(link), {
    "List-Unsubscribe": `<${link.oneClickUrl}>`,
    "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
  });
  assert.ok(link.oneClickUrl.startsWith(`${BASE}?`));
});
