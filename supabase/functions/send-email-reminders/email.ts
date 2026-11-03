export type ClaimedReminder = {
  delivery_id: string;
  recipient_email: string;
  recipient_name: string | null;
  deadline_kind: "saved_item" | "external_opportunity" | "task";
  deadline_id: string;
  item_title: string;
  item_context: string;
  deadline_date: string;
  reminder_days_before: number;
};

export function easternDate(now = new Date()): string {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/New_York",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(now);
}

export function escapeHtml(value: string): string {
  return value.replace(/[&<>'"]/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    "'": "&#39;",
    '"': "&quot;",
  }[character] ?? character));
}

export function mySpaceUrl(appUrl: string): string {
  const url = new URL(appUrl);
  if (!['http:', 'https:'].includes(url.protocol)) throw new Error('APP_URL must use HTTP or HTTPS');
  url.pathname = `${url.pathname.replace(/\/$/, '')}/plan`;
  url.search = '';
  url.hash = '';
  return url.toString();
}

export function reminderCopy(reminder: ClaimedReminder, appUrl: string) {
  const firstName = reminder.recipient_name?.trim().split(/\s+/)[0] || "there";
  const days = reminder.reminder_days_before;
  const timing = days === 1 ? "tomorrow" : `in ${days} days`;
  const planUrl = mySpaceUrl(appUrl);
  const subject = `Reminder: ${reminder.item_title} is due ${timing}`;
  const text = [
    `Hi ${firstName},`,
    "",
    `This is your Emory Compass reminder that \"${reminder.item_title}\" is due ${timing} (${reminder.deadline_date}).`,
    reminder.item_context ? `Related to: ${reminder.item_context}` : "",
    "",
    `Open My Space to continue working on your plan: ${planUrl}`,
  ].filter(Boolean).join("\n");
  const html = `
    <p>Hi ${escapeHtml(firstName)},</p>
    <p>This is your Emory Compass reminder that <strong>${escapeHtml(reminder.item_title)}</strong>
    is due ${escapeHtml(timing)} (${escapeHtml(reminder.deadline_date)}).</p>
    ${reminder.item_context ? `<p>Related to: ${escapeHtml(reminder.item_context)}</p>` : ""}
    <p>Click <a href="${escapeHtml(planUrl)}">Open My Space</a> to continue working on your plan.</p>
  `;
  return { subject, text, html };
}
