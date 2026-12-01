/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import { CATEGORY_LABELS, isScope, verifyUnsubscribe, type UnsubscribeScope } from "../send-email-reminders/unsubscribe.ts";

export type UnsubscribeDeps = {
  secret: string;
  /** Turns email off; returns false when no profile exists for this student. */
  unsubscribe: (userId: string, scope: UnsubscribeScope, source: "link" | "one_click") => Promise<boolean>;
};

// The signed link is the only credential, so any origin may call this (no cookies are used).
const CORS = {
  "access-control-allow-origin": "*",
  "access-control-allow-headers": "content-type",
  "access-control-allow-methods": "GET, POST, OPTIONS",
};

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...CORS, "content-type": "application/json" } });

async function readBody(request: Request): Promise<Record<string, string>> {
  const type = request.headers.get("content-type") ?? "";
  const raw = await request.text().catch(() => "");
  if (!raw) return {};
  if (type.includes("application/json")) {
    try {
      const value = JSON.parse(raw);
      return value && typeof value === "object" ? value : {};
    } catch {
      return {};
    }
  }
  return Object.fromEntries(new URLSearchParams(raw));
}

/**
 * GET  ?u&c&s            -> checks a link and says what it unsubscribes from (the page uses this).
 * POST ?u&c&s, form body "List-Unsubscribe=One-Click" -> a mail app's one-click button (RFC 8058).
 * POST JSON {u, c, s, scope: "category" | "all"}    -> the buttons on the unsubscribe page.
 */
export async function handleUnsubscribe(request: Request, deps: UnsubscribeDeps): Promise<Response> {
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
  const query = new URL(request.url).searchParams;

  if (request.method === "GET") {
    const u = query.get("u"), c = query.get("c"), s = query.get("s");
    if (!await verifyUnsubscribe(deps.secret, u, c, s)) return json({ valid: false, error: "This unsubscribe link is not valid." }, 400);
    return json({ valid: true, scope: c, label: CATEGORY_LABELS[c as UnsubscribeScope] });
  }
  if (request.method !== "POST") return json({ error: "Method not allowed" }, 405);

  const body = await readBody(request);
  const oneClick = body["List-Unsubscribe"] === "One-Click";
  const u = body.u ?? query.get("u"), c = body.c ?? query.get("c"), s = body.s ?? query.get("s");
  if (!await verifyUnsubscribe(deps.secret, u, c, s)) return json({ error: "This unsubscribe link is not valid." }, 400);
  if (!oneClick && body.scope !== undefined && body.scope !== "category" && body.scope !== "all") {
    return json({ error: "Choose one category or all emails." }, 400);
  }
  // The link proves the email is theirs, so a category link may also turn off everything.
  const scope: UnsubscribeScope = !oneClick && body.scope === "all" ? "all" : c as UnsubscribeScope;
  if (!isScope(scope)) return json({ error: "Unknown email category." }, 400);
  try {
    const found = await deps.unsubscribe(u as string, scope, oneClick ? "one_click" : "link");
    if (!found) return json({ error: "We could not find this Compass account." }, 404);
  } catch {
    return json({ error: "Something went wrong. Please try again in a moment." }, 500);
  }
  return json({ unsubscribed: true, scope, label: CATEGORY_LABELS[scope] });
}
