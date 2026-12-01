/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

// The status shown next to Save profile. The save row stays on screen while you scroll,
// so a change you have not saved yet is never hidden below the Message center.

export type SaveStatus = { tone: "idle" | "unsaved" | "saving" | "saved"; text: string };

export function saveStatus({ dirty, busy, justSaved }: { dirty: boolean; busy: boolean; justSaved: boolean }): SaveStatus {
  if (busy) return { tone: "saving", text: "Saving…" };
  if (dirty) return { tone: "unsaved", text: "Unsaved changes" };
  if (justSaved) return { tone: "saved", text: "Saved" };
  return { tone: "idle", text: "" };
}

/** Column names in the Message center: what each switch does, not just where. */
export const MESSAGE_COLUMN_LABELS = { in_app: "Show in My Space", email: "Send by email" } as const;
