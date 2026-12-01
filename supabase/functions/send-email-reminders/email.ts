/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import { unsubscribeLabel, unsubscribeLine, type UnsubscribeLink } from "./unsubscribe.ts";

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

/** Footer every Compass email ends with: where to change settings, plus the unsubscribe link. */
function footer(settingsUrl: string, unsubscribe?: UnsubscribeLink) {
  const text = [
    `Change which messages you get: ${settingsUrl}`,
    unsubscribe ? unsubscribeLine(unsubscribe) : "",
  ].filter(Boolean);
  const html = `<p style="color:#6b7480;font-size:12px">You can change which messages you get in <a href="${escapeHtml(settingsUrl)}">My profile · Message center</a>.${
    unsubscribe ? ` <a href="${escapeHtml(unsubscribe.pageUrl)}">${escapeHtml(unsubscribeLabel(unsubscribe))}</a>` : ""}</p>`;
  return { text, html };
}

export function mySpaceUrl(appUrl: string): string {
  const url = new URL(appUrl);
  if (!['http:', 'https:'].includes(url.protocol)) throw new Error('APP_URL must use HTTP or HTTPS');
  url.pathname = `${url.pathname.replace(/\/$/, '')}/plan`;
  url.search = '';
  url.hash = '';
  return url.toString();
}

export function reminderCopy(reminder: ClaimedReminder, appUrl: string, unsubscribe?: UnsubscribeLink) {
  const firstName = reminder.recipient_name?.trim().split(/\s+/)[0] || "there";
  const days = reminder.reminder_days_before;
  const timing = days === 1 ? "tomorrow" : `in ${days} days`;
  const planUrl = mySpaceUrl(appUrl);
  const subject = `Reminder: ${reminder.item_title} is due ${timing}`;
  const end = footer(`${planUrl}?section=profile`, unsubscribe);
  const text = [
    `Hi ${firstName},`,
    "",
    `This is your Emory Compass reminder that \"${reminder.item_title}\" is due ${timing} (${reminder.deadline_date}).`,
    reminder.item_context ? `Related to: ${reminder.item_context}` : "",
    "",
    `Open My Space to continue working on your plan: ${planUrl}`,
    "",
    ...end.text,
  ].filter((line, index, lines) => line || lines[index - 1]).join("\n");
  const html = `
    <p>Hi ${escapeHtml(firstName)},</p>
    <p>This is your Emory Compass reminder that <strong>${escapeHtml(reminder.item_title)}</strong>
    is due ${escapeHtml(timing)} (${escapeHtml(reminder.deadline_date)}).</p>
    ${reminder.item_context ? `<p>Related to: ${escapeHtml(reminder.item_context)}</p>` : ""}
    <p>Click <a href="${escapeHtml(planUrl)}">Open My Space</a> to continue working on your plan.</p>
    ${end.html}
  `;
  return { subject, text, html };
}

export type MessageCategory = "overdue_alerts" | "daily_summary" | "new_matches" | "event_changes";

export type ClaimedMessage = {
  delivery_id: string;
  user_id: string;
  recipient_email: string;
  recipient_name: string | null;
  category: MessageCategory;
  dedupe_key: string;
  item_title: string;
  item_context: string | null;
  item_date: string | null;
  item_url: string | null;
};

export type MessageGroup = {
  user_id: string;
  category: MessageCategory;
  recipient_email: string;
  recipient_name: string | null;
  items: ClaimedMessage[];
};

/** Items for the same student and category go out together in one email. */
export function groupMessages(messages: ClaimedMessage[]): MessageGroup[] {
  const groups = new Map<string, MessageGroup>();
  for (const message of messages) {
    const key = `${message.user_id}:${message.category}`;
    const group = groups.get(key) ?? {
      user_id: message.user_id,
      category: message.category,
      recipient_email: message.recipient_email,
      recipient_name: message.recipient_name,
      items: [],
    };
    group.items.push(message);
    groups.set(key, group);
  }
  return [...groups.values()];
}

function safeLink(value: string | null): string | null {
  if (!value) return null;
  try {
    const url = new URL(value);
    return url.protocol === "https:" || url.protocol === "http:" ? url.toString() : null;
  } catch {
    return null;
  }
}

function dueText(date: string | null, runDate: string): string {
  if (!date) return "";
  const days = Math.round((Date.parse(`${date}T00:00:00Z`) - Date.parse(`${runDate}T00:00:00Z`)) / 86_400_000);
  if (days < 0) return days === -1 ? "1 day overdue" : `${-days} days overdue`;
  if (days === 0) return "due today";
  if (days === 1) return "due tomorrow";
  return `due ${date}`;
}

const HEADINGS: Record<MessageCategory, { subject: (count: number) => string; intro: string }> = {
  overdue_alerts: {
    subject: count => count === 1 ? "Overdue: 1 item in My Space" : `Overdue: ${count} items in My Space`,
    intro: "These deadlines passed yesterday and are not marked complete yet.",
  },
  daily_summary: {
    subject: count => `Your Compass summary: ${count} ${count === 1 ? "deadline" : "deadlines"} to watch`,
    intro: "Here is everything in My Space that is overdue or due in the next 7 days.",
  },
  new_matches: {
    subject: count => count === 1 ? "New on Compass: 1 match for your interests" : `New on Compass: ${count} matches for your interests`,
    intro: "These were recently added to Compass and match your major or interests.",
  },
  event_changes: {
    subject: count => count === 1 ? "A saved event changed" : `${count} saved events changed`,
    intro: "Details changed for events you saved. Please check the official page before you go.",
  },
};

export function messageCopy(group: MessageGroup, appUrl: string, runDate: string, unsubscribe?: UnsubscribeLink) {
  const firstName = group.recipient_name?.trim().split(/\s+/)[0] || "there";
  const planUrl = mySpaceUrl(appUrl);
  const settingsUrl = `${planUrl}?section=profile`;
  const heading = HEADINGS[group.category];
  const lines = group.items.map(item => {
    const when = group.category === "overdue_alerts" || group.category === "daily_summary" ? dueText(item.item_date, runDate) : "";
    return { item, when, link: safeLink(item.item_url) };
  });
  const subject = heading.subject(group.items.length);
  const end = footer(settingsUrl, unsubscribe);
  const text = [
    `Hi ${firstName},`,
    heading.intro,
    ...lines.map(({ item, when, link }) =>
      `- ${item.item_title}${when ? ` (${when})` : ""}${item.item_context ? ` · ${item.item_context}` : ""}${link ? ` · ${link}` : ""}`),
    `Open My Space: ${planUrl}`,
    ...end.text,
  ].join("\n");
  const html = `
    <p>Hi ${escapeHtml(firstName)},</p>
    <p>${escapeHtml(heading.intro)}</p>
    <ul>${lines.map(({ item, when, link }) => `<li><strong>${link ? `<a href="${escapeHtml(link)}">${escapeHtml(item.item_title)}</a>` : escapeHtml(item.item_title)}</strong>${when ? ` (${escapeHtml(when)})` : ""}${item.item_context ? ` · ${escapeHtml(item.item_context)}` : ""}</li>`).join("")}</ul>
    <p><a href="${escapeHtml(planUrl)}">Open My Space</a></p>
    ${end.html}
  `;
  return { subject, text, html };
}
