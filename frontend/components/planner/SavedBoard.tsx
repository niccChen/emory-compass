/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { ArrowUpRight, Bookmark, CalendarDays, ChevronDown, ExternalLink, History, Plus, Search, Trash2, X } from "lucide-react";
import { PlanTasks } from "@/components/PlanTasks";
import { safeSourceUrl } from "@/lib/compass-conversation";
import { endedLabel } from "@/lib/past-events";
import { deadlineLabel, daysUntil, itemLabels, statusLabels } from "@/lib/planner";
import type { PlanTask, SavedItem } from "@/lib/types";
import styles from "./workspace.module.css";

/** "Nov 16" for a YYYY-MM-DD calendar date, without shifting time zones. */
const shortDate = (day: string) => new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", timeZone: "UTC" }).format(new Date(`${day}T12:00:00Z`));

export type SavedPatch = Partial<Pick<SavedItem, "status" | "personalDeadline" | "notes">>;
export type ExternalInput = { title: string; organization: string; url: string; deadline: string; notes: string };

function SavedCard({ item, tasks, today, ended, onChange, onRemove, refresh, onError }: {
  item: SavedItem; tasks: PlanTask[]; today: string; ended?: string; onChange: (item: SavedItem, patch: SavedPatch) => Promise<void>;
  onRemove: (item: SavedItem) => Promise<void>; refresh: () => Promise<void>; onError: (message: string) => void;
}) {
  const [editing, setEditing] = useState(false), [confirming, setConfirming] = useState(false), [busy, setBusy] = useState(false);
  const [status, setStatus] = useState(item.status), [deadline, setDeadline] = useState(item.personalDeadline || ""), [notes, setNotes] = useState(item.notes || "");
  const url = safeSourceUrl(item.sourceUrl);
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); const submittedDeadline = String(new FormData(event.currentTarget).get("deadline") || ""); setBusy(true);
    try { await onChange(item, { status, personalDeadline: submittedDeadline, notes }); setEditing(false); }
    catch (err) { onError(err instanceof Error ? err.message : "Could not save changes."); }
    finally { setBusy(false); }
  }
  async function remove() {
    setBusy(true);
    try { await onRemove(item); }
    catch (err) { onError(err instanceof Error ? err.message : "Could not remove opportunity."); setBusy(false); }
  }
  return <article className={styles.savedCard} aria-label={item.title}>
    <div className={styles.savedCardTop}><span className={styles.resourceType}>{itemLabels[item.itemType]}</span><span className={styles.badgeRow}>{ended && <span className={styles.pastBadge}><History size={11} aria-hidden="true" />Past · {ended}</span>}<span className={`${styles.statusBadge} ${item.status === "completed" || item.status === "attended" ? styles.finishedBadge : ""}`}>{statusLabels[item.status]}</span></span></div>
    <h3>{item.title}</h3>{item.organization && <p className={styles.description}>{item.organization}</p>}
    <div className={styles.savedMeta}><span className={!ended && !["completed", "attended"].includes(item.status) && daysUntil(item.personalDeadline, today) < 0 ? styles.overdue : ""}><CalendarDays size={14} />{item.personalDeadline ? (ended ? `Deadline was ${shortDate(item.personalDeadline)}` : deadlineLabel(item.personalDeadline, today)) : "No personal deadline"}</span><span>{tasks.filter(task => !task.completed).length} open task{tasks.filter(task => !task.completed).length === 1 ? "" : "s"}</span></div>
    {item.notes && !editing && <p className={styles.savedNotes}>{item.notes}</p>}
    <div className={styles.savedActions}><button className={styles.textButton} aria-expanded={editing} onClick={() => { if (!editing) { setStatus(item.status); setDeadline(item.personalDeadline || ""); setNotes(item.notes || ""); } setEditing(!editing); }}>Manage plan<ChevronDown size={14} className={editing ? styles.rotate : ""} /></button>{url && <a href={url} target="_blank" rel="noreferrer">View source<ArrowUpRight size={14} /></a>}</div>
    {editing && <div className={styles.savedEditor}>
      <form onSubmit={save}><fieldset disabled={busy}><div className={styles.formGrid}>
        <label>Status<select value={status} onChange={e => setStatus(e.target.value as SavedItem["status"])}>{Object.entries(statusLabels).map(([value, label]) => <option value={value} key={value}>{label}</option>)}</select></label>
        <label>Personal deadline<input name="deadline" type="date" value={deadline} onChange={e => setDeadline(e.target.value)} onBlur={e => setDeadline(e.target.value)} /></label>
        <label className={styles.fullWidth}>Notes<textarea rows={3} maxLength={4000} placeholder="Keep an idea, a question, or your next step." value={notes} onChange={e => setNotes(e.target.value)} /></label>
      </div><div className={styles.formFooter}><button type="button" className={styles.textButton} onClick={() => setEditing(false)}>Cancel</button><button className={styles.primaryButton}>{busy ? "Saving…" : "Save changes"}</button></div></fieldset></form>
      <PlanTasks item={item} tasks={tasks} refresh={refresh} onError={onError} />
      <div className={styles.removeRow}>{confirming ? <><span>Remove this opportunity and its tasks?</span><button className={styles.dangerButton} disabled={busy} onClick={() => void remove()}>Remove</button><button className={styles.textButton} onClick={() => setConfirming(false)}>Keep it</button></> : <button className={styles.textButton} onClick={() => setConfirming(true)}><Trash2 size={14} />Remove from my plan</button>}</div>
    </div>}
  </article>;
}

export function SavedBoard({ items, tasks, today, now, past, adding, setAdding, onAdd, onChange, onRemove, refresh, onError }: {
  items: SavedItem[]; tasks: PlanTask[]; today: string; now: Date | null; past: Map<string, string>; adding: boolean; setAdding: (value: boolean) => void;
  onAdd: (input: ExternalInput) => Promise<void>; onChange: (item: SavedItem, patch: SavedPatch) => Promise<void>;
  onRemove: (item: SavedItem) => Promise<void>; refresh: () => Promise<void>; onError: (message: string) => void;
}) {
  const [query, setQuery] = useState(""), [type, setType] = useState("all"), [status, setStatus] = useState("all"), [sort, setSort] = useState("saved");
  const [external, setExternal] = useState<ExternalInput>({ title: "", organization: "", url: "", deadline: "", notes: "" });
  const [busy, setBusy] = useState(false), [error, setError] = useState("");
  const filtered = items.filter(item => (type === "all" || item.itemType === type) && (status === "all" || item.status === status)
    && `${item.title} ${item.organization || ""} ${item.notes || ""}`.toLowerCase().includes(query.toLowerCase().trim()));
  const visible = sort === "deadline" ? [...filtered].sort((a, b) => (a.personalDeadline || "9999").localeCompare(b.personalDeadline || "9999"))
    : sort === "title" ? [...filtered].sort((a, b) => a.title.localeCompare(b.title)) : filtered;
  // Events that already ended move to a Past events section at the bottom, kept as history.
  const upcoming = visible.filter(item => !past.has(item.id)), ended = visible.filter(item => past.has(item.id));
  const card = (item: SavedItem) => <SavedCard key={item.id} item={item} tasks={tasks.filter(task => task.itemId === item.id)} today={today}
    ended={past.has(item.id) && now ? endedLabel(past.get(item.id)!, now) : undefined} onChange={onChange} onRemove={onRemove} refresh={refresh} onError={onError} />;
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); const submittedDeadline = String(new FormData(event.currentTarget).get("deadline") || ""); setBusy(true); setError("");
    try {
      await onAdd({ ...external, deadline: submittedDeadline }); setExternal({ title: "", organization: "", url: "", deadline: "", notes: "" }); setAdding(false);
      setType("all"); setStatus("all"); setQuery("");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not add opportunity."); }
    finally { setBusy(false); }
  }
  return <section aria-labelledby="saved-title">
    <div className={styles.sectionHeading}><div><p className={styles.kicker}>Keep the possibilities close</p><h2 id="saved-title">Saved opportunities</h2></div><button className={styles.primaryButton} onClick={() => setAdding(!adding)} aria-expanded={adding}><Plus size={16} />Add opportunity</button></div>
    <p className={styles.description}>People, events, and resources worth coming back to.</p>
    {adding && <section className={`${styles.panel} ${styles.externalForm}`} aria-labelledby="external-title"><div className={styles.panelHeading}><h3 id="external-title">Add an external opportunity</h3><button className={styles.iconButton} aria-label="Close opportunity form" onClick={() => setAdding(false)}><X size={18} /></button></div><p className={styles.description}>Found an internship or program elsewhere? Save its link and plan your next step.</p>
      <form onSubmit={submit}><fieldset disabled={busy}><div className={styles.formGrid}>
        <label>Opportunity title<input required maxLength={240} placeholder="e.g. Summer internship" value={external.title} onChange={e => setExternal({ ...external, title: e.target.value })} /></label>
        <label>Company or organization<input maxLength={240} placeholder="Organization name" value={external.organization} onChange={e => setExternal({ ...external, organization: e.target.value })} /></label>
        <label className={styles.fullWidth}>Opportunity URL<input required type="url" placeholder="https://…" value={external.url} onChange={e => setExternal({ ...external, url: e.target.value })} /></label>
        <label>Application deadline<input name="deadline" type="date" value={external.deadline} onChange={e => setExternal({ ...external, deadline: e.target.value })} onBlur={e => { const deadline = e.target.value; setExternal(current => ({ ...current, deadline })); }} /></label>
        <label className={styles.fullWidth}>Opportunity notes<textarea rows={2} maxLength={4000} value={external.notes} onChange={e => setExternal({ ...external, notes: e.target.value })} /></label>
      </div><div className={styles.formFooter}><span className={styles.fieldHint}><ExternalLink size={13} />Only links you choose to save.</span><button className={styles.primaryButton} disabled={!external.title.trim() || !external.url.trim()}>{busy ? "Saving…" : "Save opportunity"}</button></div></fieldset>{error && <p className={styles.error} role="alert">{error}</p>}</form>
    </section>}
    {items.length > 0 && <div className={styles.savedFilters}>
      <label className={styles.searchInput}><Search size={17} /><span className="sr-only">Search saved opportunities</span><input placeholder="Search your opportunities…" value={query} onChange={e => setQuery(e.target.value)} /></label>
      <label><span className="sr-only">Resource type</span><select value={type} onChange={e => setType(e.target.value)}><option value="all">All types</option>{Object.entries(itemLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
      <label><span className="sr-only">Opportunity status</span><select value={status} onChange={e => setStatus(e.target.value)}><option value="all">All statuses</option>{Object.entries(statusLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
      <label><span className="sr-only">Sort opportunities</span><select value={sort} onChange={e => setSort(e.target.value)}><option value="saved">Saved order</option><option value="deadline">Deadline first</option><option value="title">Title A–Z</option></select></label>
    </div>}
    {items.length > 0 && <p className={styles.resultCount} aria-live="polite">{visible.length} of {items.length} opportunit{items.length === 1 ? "y" : "ies"}{(query || type !== "all" || status !== "all") && <button className={styles.textButton} onClick={() => { setQuery(""); setType("all"); setStatus("all"); }}>Clear filters</button>}</p>}
    {upcoming.length > 0 && <div className={styles.savedGrid}>{upcoming.map(card)}</div>}
    {ended.length > 0 && <details className={styles.pastSection} open={upcoming.length === 0}>
      <summary><History size={15} aria-hidden="true" />Past events<span className={styles.pastCount}>{ended.length}</span><ChevronDown size={15} className={styles.pastChevron} aria-hidden="true" /></summary>
      <p className={styles.description}>Events you saved that already happened stay here as your history. Mark the ones you went to as Attended.</p>
      <div className={styles.savedGrid}>{ended.map(card)}</div>
    </details>}
    {!visible.length && <div className={`${styles.panel} ${styles.empty}`}><span className={styles.emptyIcon}><Bookmark size={26} /></span><h3>{items.length ? "No opportunities match yet." : "Your next possibility belongs here."}</h3><p>{items.length ? "Try a different filter or search term." : "Save a professor, an event, or a resource from Explore. You can also add a link of your own."}</p>{!items.length && <Link className={styles.primaryButton} href="/explore">Explore opportunities<ArrowUpRight size={15} /></Link>}</div>}
  </section>;
}
