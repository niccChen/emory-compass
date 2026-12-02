/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

"use client";
import { useState, type FormEvent } from "react";
import type { PlanTask, SavedItem } from "@/lib/types";
import { addTask, removeTask, updateTask } from "@/lib/tasks";

export function PlanTasks({ item, tasks, refresh, onError }: { item: SavedItem; tasks: PlanTask[]; refresh: () => Promise<void>; onError: (message: string) => void }) {
  const [title, setTitle] = useState(""), [due, setDue] = useState(""), [busy, setBusy] = useState(false);
  async function mutate(action: () => Promise<void>) {
    setBusy(true);
    try { await action(); await refresh(); }
    catch (err) { onError(err instanceof Error ? err.message : "Could not save task."); }
    finally { setBusy(false); }
  }
  function submit(event: FormEvent) {
    event.preventDefault();
    void mutate(async () => { await addTask(item, title, due); setTitle(""); setDue(""); });
  }
  return <section className="plan-tasks" aria-label={`Tasks for ${item.title}`}><h3>Next steps</h3>
    <ul>{tasks.map(task => <li key={task.id}>
      <label><input type="checkbox" checked={task.completed} disabled={busy} onChange={e => void mutate(() => updateTask(task.id, { completed: e.target.checked }))} />{task.title}</label>
      <label>Due date<input type="date" aria-label={`Due date for ${task.title}`} value={task.dueDate || ""} disabled={busy} onChange={e => { const value = e.target.value; void mutate(() => updateTask(task.id, { dueDate: value })); }} onBlur={e => { const value = e.target.value; if (value !== (task.dueDate || "")) void mutate(() => updateTask(task.id, { dueDate: value })); }} /></label>
      <button disabled={busy} onClick={() => void mutate(() => removeTask(task.id))} aria-label={`Remove task ${task.title}`}>Remove task</button>
    </li>)}</ul>
    {!tasks.length && <p>No tasks yet. Add a concrete next step.</p>}
    <form onSubmit={submit}><label>Task<input required maxLength={240} placeholder="For example: prepare my resume" value={title} onChange={e => setTitle(e.target.value)} /></label>
      <label>Task due date<input type="date" value={due} onChange={e => setDue(e.target.value)} onBlur={e => setDue(e.target.value)} /></label>
      <button disabled={busy || !title.trim()}>Add task</button>
    </form>
  </section>;
}
