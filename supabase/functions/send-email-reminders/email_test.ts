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
