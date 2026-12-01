/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

"use client";

import { useState, type FormEvent } from "react";
import { CalendarDays, Check, CheckCheck, ListTodo, Pencil, Plus, Trash2, X } from "lucide-react";
import { daysUntil, deadlineLabel, sortTasks } from "@/lib/planner";
import type { PlanTask, SavedItem } from "@/lib/types";
import styles from "./workspace.module.css";

export type TaskPatch = Partial<Pick<PlanTask, "completed" | "title" | "dueDate">>;

function TaskRow({ task, parent, today, onUpdate, onRemove }: {
  task: PlanTask; parent: SavedItem; today: string;
  onUpdate: (id: string, patch: TaskPatch) => Promise<void>;
  onRemove: (id: string) => Promise<void>;
}) {
  const [busy, setBusy] = useState(false), [editing, setEditing] = useState(false);
  const [title, setTitle] = useState(task.title), [due, setDue] = useState(task.dueDate || "");
  const [error, setError] = useState("");
  async function mutate(action: () => Promise<void>) {
    setBusy(true); setError("");
    try { await action(); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not update task."); }
    finally { setBusy(false); }
  }
  return <li className={`${styles.taskRow} ${task.completed ? styles.taskComplete : ""}`}>
    <div className={styles.taskLine}>
      <label className={styles.taskCheck}><input type="checkbox" checked={task.completed} disabled={busy} onChange={e => { const completed = e.target.checked; void mutate(() => onUpdate(task.id, { completed })); }} aria-label={`Complete ${task.title}`} /><span>{task.title}</span></label>
      <div className={styles.rowTools}><button type="button" className={styles.iconButton} aria-label={`Edit ${task.title}`} disabled={busy} onClick={() => { setTitle(task.title); setDue(task.dueDate || ""); setEditing(!editing); }}><Pencil size={14} /></button><button type="button" className={styles.iconButton} aria-label={`Delete ${task.title}`} disabled={busy} onClick={() => void mutate(() => onRemove(task.id))}><Trash2 size={14} /></button></div>
    </div>
    <div className={styles.taskMeta}><span className={styles.taskParent}>{parent.title}</span><span className={!task.completed && daysUntil(task.dueDate, today) < 0 ? styles.overdue : ""}><CalendarDays size={12} />{deadlineLabel(task.dueDate, today)}</span></div>
    {editing && <form className={styles.taskEdit} onSubmit={e => { e.preventDefault(); const date = String(new FormData(e.currentTarget).get("dueDate") || ""); void mutate(async () => { await onUpdate(task.id, { title: title.trim(), dueDate: date }); setEditing(false); }); }}>
      <label>Task title<input required maxLength={240} value={title} onChange={e => setTitle(e.target.value)} /></label>
      <label>Due date<input name="dueDate" type="date" value={due} onInput={e => setDue(e.currentTarget.value)} onChange={e => setDue(e.target.value)} onBlur={e => setDue(e.target.value)} /></label>
      <div className={styles.rowTools}><button className={styles.primaryButton} disabled={busy || !title.trim()}><Check size={14} />Save task</button><button type="button" className={styles.iconButton} aria-label="Cancel task edit" onClick={() => setEditing(false)}><X size={16} /></button></div>
    </form>}
    {error && <p className={styles.error} role="alert">{error}</p>}
  </li>;
}

export function TaskList({ tasks, items, today, onUpdate, onRemove }: {
  tasks: PlanTask[]; items: SavedItem[]; today: string;
  onUpdate: (id: string, patch: TaskPatch) => Promise<void>; onRemove: (id: string) => Promise<void>;
}) {
  const parents = new Map(items.map(item => [item.id, item]));
  return <ul className={styles.taskList}>{tasks.filter(task => parents.has(task.itemId)).map(task => <TaskRow key={task.id} task={task} parent={parents.get(task.itemId)!} today={today} onUpdate={onUpdate} onRemove={onRemove} />)}</ul>;
}

export function TaskBoard({ tasks, items, today, initialFilter = "open", onAdd, onUpdate, onRemove }: {
  tasks: PlanTask[]; items: SavedItem[]; today: string;
  initialFilter?: "open" | "completed";
  onAdd: (item: SavedItem, title: string, dueDate: string) => Promise<void>;
  onUpdate: (id: string, patch: TaskPatch) => Promise<void>; onRemove: (id: string) => Promise<void>;
}) {
  const [filter, setFilter] = useState<string>(initialFilter);
  const [adding, setAdding] = useState(false), [busy, setBusy] = useState(false);
  const [itemId, setItemId] = useState(items[0]?.id || ""), [title, setTitle] = useState(""), [due, setDue] = useState("");
  const [error, setError] = useState("");
  const linked = tasks.filter(task => items.some(item => item.id === task.itemId));
  const visible = sortTasks(linked.filter(task => filter === "all" || (filter === "completed" ? task.completed : !task.completed)));
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); const submittedDue = String(new FormData(event.currentTarget).get("dueDate") || ""); setBusy(true); setError("");
    try {
      const parent = items.find(item => item.id === itemId);
      if (!parent) throw new Error("Choose a saved opportunity for this task.");
      await onAdd(parent, title, submittedDue); setTitle(""); setDue(""); setAdding(false); setFilter("open");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not add task."); }
    finally { setBusy(false); }
  }
  return <section className={styles.panel} aria-labelledby="tasks-title">
    <div className={styles.panelHeading}><div><p className={styles.kicker}>Small steps, real progress</p><h2 id="tasks-title">My tasks</h2></div><button className={styles.primaryButton} disabled={!items.length} onClick={() => setAdding(!adding)}><Plus size={16} />Add task</button></div>
    <p className={styles.description}>Every next step, across all your saved opportunities. Earliest deadlines come first.</p>
    {adding && <form className={styles.addTaskForm} onSubmit={submit}><fieldset disabled={busy}><div className={styles.formGrid}>
      <label className={styles.fullWidth}>Task<input required maxLength={240} placeholder="What is your next step?" value={title} onChange={e => setTitle(e.target.value)} /></label>
      <label>Related opportunity<select required value={itemId} onChange={e => setItemId(e.target.value)}><option value="" disabled>Choose an opportunity</option>{items.map(item => <option key={item.id} value={item.id}>{item.title}</option>)}</select></label>
      <label>Task due date<input name="dueDate" type="date" value={due} onInput={e => setDue(e.currentTarget.value)} onChange={e => setDue(e.target.value)} onBlur={e => setDue(e.target.value)} /></label>
    </div><div className={styles.formFooter}><button type="button" className={styles.textButton} onClick={() => setAdding(false)}>Cancel</button><button className={styles.primaryButton} disabled={!title.trim() || !itemId}>{busy ? "Saving…" : "Save task"}</button></div></fieldset>{error && <p className={styles.error} role="alert">{error}</p>}</form>}
    <div className={styles.filterChips} aria-label="Task status">{[{ id: "open", label: "To do", count: linked.filter(task => !task.completed).length }, { id: "completed", label: "Completed", count: linked.filter(task => task.completed).length }, { id: "all", label: "All tasks", count: linked.length }].map(option => <button key={option.id} aria-pressed={filter === option.id} className={filter === option.id ? styles.chipActive : ""} onClick={() => setFilter(option.id)}>{option.label}<span>{option.count}</span></button>)}</div>
    {visible.length ? <TaskList tasks={visible} items={items} today={today} onUpdate={onUpdate} onRemove={onRemove} /> : <div className={styles.empty}><span className={styles.emptyIcon}>{filter === "completed" ? <CheckCheck size={26} /> : <ListTodo size={26} />}</span><h3>{filter === "completed" ? "Progress starts with one step." : linked.length ? "You’re all caught up." : "Give your next step a place."}</h3><p>{!items.length ? "Save an opportunity first, then add a task to move it forward." : "Add a task, choose a deadline, and make a little progress."}</p></div>}
  </section>;
}
