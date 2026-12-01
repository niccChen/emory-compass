/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import { assertEquals, assertStringIncludes } from "jsr:@std/assert@1";
import { easternDate, mySpaceUrl, reminderCopy, type ClaimedReminder } from "./email.ts";

const reminder: ClaimedReminder = {
  delivery_id: "delivery-1",
  recipient_email: "student@emory.edu",
  recipient_name: "Alice Student",
  deadline_kind: "task",
  deadline_id: "task-1",
  item_title: "Submit R&D <application>",
  item_context: "Summer research",
  deadline_date: "2026-12-01",
  reminder_days_before: 3,
};

Deno.test("formats the Emory calendar date across a UTC boundary", () => {
  assertEquals(easternDate(new Date("2026-11-04T02:00:00Z")), "2026-11-03");
});

Deno.test("builds reminder copy and escapes untrusted HTML", () => {
  const copy = reminderCopy(reminder, "https://compass.emory.edu/");
  assertEquals(copy.subject, "Reminder: Submit R&D <application> is due in 3 days");
  assertStringIncludes(copy.text, "Hi Alice,");
  assertStringIncludes(copy.html, "Submit R&amp;D &lt;application&gt;");
  assertStringIncludes(copy.html, 'Click <a href="https://compass.emory.edu/plan">Open My Space</a> to continue working on your plan.');
  assertStringIncludes(copy.text, "https://compass.emory.edu/plan");
  assertEquals(copy.html.includes("<application>"), false);
});

Deno.test("builds a safe My Space link from the configured application URL", () => {
  assertEquals(mySpaceUrl("https://example.org/app/"), "https://example.org/app/plan");
});

Deno.test("reminder emails end with settings and an unsubscribe link", async () => {
  const { unsubscribeLink } = await import("./unsubscribe.ts");
  const link = await unsubscribeLink({ secret: "s", pageUrl: "https://example.github.io/compass-unsubscribe/",
    functionUrl: "https://x.supabase.co/functions/v1/unsubscribe" }, "00000000-0000-4000-8000-0000000000a1", "deadline_reminders");
  const copy = reminderCopy(reminder, "https://compass.emory.edu/", link);
  assertStringIncludes(copy.text, "Change which messages you get: https://compass.emory.edu/plan?section=profile");
  assertStringIncludes(copy.text, "Unsubscribe from deadline reminder emails: https://example.github.io/compass-unsubscribe/?u=");
  assertStringIncludes(copy.html, ">Unsubscribe from deadline reminder emails</a>");
});
