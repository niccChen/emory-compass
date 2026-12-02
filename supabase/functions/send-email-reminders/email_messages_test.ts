/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import assert from "node:assert/strict";
import { groupMessages, messageCopy, type ClaimedMessage } from "./email.ts";

const base: Omit<ClaimedMessage, "delivery_id" | "category" | "dedupe_key" | "item_title"> = {
  user_id: "user-a",
  recipient_email: "student@emory.edu",
  recipient_name: "Alice Student",
  item_context: "Career Center",
  item_date: "2026-11-10",
  item_url: null,
};

Deno.test("groups items for the same student and category into one email", () => {
  const groups = groupMessages([
    { ...base, delivery_id: "1", category: "overdue_alerts", dedupe_key: "a", item_title: "Late task" },
    { ...base, delivery_id: "2", category: "overdue_alerts", dedupe_key: "b", item_title: "Another late task" },
    { ...base, delivery_id: "3", category: "new_matches", dedupe_key: "c", item_title: "NLP Seminar" },
    { ...base, user_id: "user-b", delivery_id: "4", category: "overdue_alerts", dedupe_key: "d", item_title: "Ben task" },
  ]);
  assert.equal(groups.length, 3);
  assert.deepEqual(groups[0].items.map(item => item.delivery_id), ["1", "2"]);
});

Deno.test("overdue copy counts items, shows days overdue and links to settings", () => {
  const [group] = groupMessages([
    { ...base, delivery_id: "1", category: "overdue_alerts", dedupe_key: "a", item_title: "Submit <form> & letter" },
  ]);
  const copy = messageCopy(group, "https://compass.example.edu/", "2026-11-11");
  assert.equal(copy.subject, "Overdue: 1 item in My Space");
  assert.match(copy.text, /Submit <form> & letter \(1 day overdue\)/);
  assert.ok(copy.html.includes("Submit &lt;form&gt; &amp; letter"));
  assert.equal(copy.html.includes("<form>"), false);
  assert.ok(copy.html.includes("https://compass.example.edu/plan?section=profile"));
});

Deno.test("daily summary pluralizes and labels today, tomorrow and later", () => {
  const [group] = groupMessages([
    { ...base, delivery_id: "1", category: "daily_summary", dedupe_key: "a", item_title: "Today item", item_date: "2026-11-11" },
    { ...base, delivery_id: "2", category: "daily_summary", dedupe_key: "b", item_title: "Tomorrow item", item_date: "2026-11-12" },
    { ...base, delivery_id: "3", category: "daily_summary", dedupe_key: "c", item_title: "Later item", item_date: "2026-11-15" },
  ]);
  const copy = messageCopy(group, "https://compass.example.edu", "2026-11-11");
  assert.equal(copy.subject, "Your Compass summary: 3 deadlines to watch");
  assert.match(copy.text, /Today item \(due today\)/);
  assert.match(copy.text, /Tomorrow item \(due tomorrow\)/);
  assert.match(copy.text, /Later item \(due 2026-11-15\)/);
});

Deno.test("only http and https item links become links", () => {
  const [group] = groupMessages([
    { ...base, delivery_id: "1", category: "new_matches", dedupe_key: "a", item_title: "Safe", item_url: "https://emory.edu/x" },
    { ...base, delivery_id: "2", category: "new_matches", dedupe_key: "b", item_title: "Unsafe", item_url: "javascript:alert(1)" },
  ]);
  const copy = messageCopy(group, "https://compass.example.edu", "2026-11-11");
  assert.ok(copy.html.includes('<a href="https://emory.edu/x">Safe</a>'));
  assert.equal(copy.html.includes("javascript:"), false);
  assert.equal(copy.subject, "New on Compass: 2 matches for your interests");
});

Deno.test("message emails end with an unsubscribe link for their own category", async () => {
  const { unsubscribeLink } = await import("./unsubscribe.ts");
  const [group] = groupMessages([
    { ...base, user_id: "00000000-0000-4000-8000-0000000000a1", delivery_id: "1", category: "event_changes", dedupe_key: "a", item_title: "Seminar" },
  ]);
  const link = await unsubscribeLink({ secret: "s", pageUrl: "https://example.github.io/compass-unsubscribe/",
    functionUrl: "https://x.supabase.co/functions/v1/unsubscribe" }, group.user_id, group.category);
  const copy = messageCopy(group, "https://compass.example.edu", "2026-11-11", link);
  assert.match(copy.text, /Unsubscribe from event change emails: https:\/\/example\.github\.io\/compass-unsubscribe\/\?u=.+&c=event_changes&s=/);
  assert.ok(copy.html.includes(">Unsubscribe from event change emails</a>"));
  assert.ok(copy.html.includes("&amp;c=event_changes"));
});
