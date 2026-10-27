"use client";

import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { ExternalLink, Trash2 } from "lucide-react";
import type { Session } from "@supabase/supabase-js";
import { AccountPanel } from "@/components/AccountPanel";
import { addExternalOpportunity, importLocalItems, loadSavedItems, removeSavedItem, updateSavedItem } from "@/lib/saved";
import { loadTasks } from "@/lib/tasks";
import { PlanTasks } from "@/components/PlanTasks";
import { safeSourceUrl } from "@/lib/compass-conversation";
import { supabase } from "@/lib/supabase";
import type { SavedItem, PlanTask } from "@/lib/types";

const statuses: SavedItem["status"][] = ["interested", "preparing", "contacted", "applied", "attended", "completed"];

export default function PlanPage() {
  const [items, setItems] = useState<SavedItem[]>([]);
  const [session, setSession] = useState<Session | null>(null);
  const [error, setError] = useState("");
  const [tasks, setTasks] = useState<PlanTask[]>([]);
  const [adding, setAdding] = useState(false);
  const [loading, setLoading] = useState(true);
  const accountEpoch = useRef(0);
  const [external, setExternal] = useState({ title: "", organization: "", url: "", deadline: "", notes: "" });

  const refresh = useCallback(async () => {
    const epoch = accountEpoch.current;
    try {
      const [saved, steps] = await Promise.all([loadSavedItems(), loadTasks()]);
      if (epoch !== accountEpoch.current) return;
      setItems(saved); setTasks(steps);
      setError("");
    } catch (err) {
      if (epoch !== accountEpoch.current) return;
      setError(err instanceof Error ? err.message : "Could not load your plan.");
    } finally { if (epoch === accountEpoch.current) setLoading(false); }
  }, []);

  useEffect(() => {
    if (!supabase) {
      void refresh();
      return;
    }
    let lastUser: string | null | undefined;
    const { data } = supabase.auth.onAuthStateChange((event, next) => {
      const user = next?.user.id || null;
      if (user === lastUser) return;
      lastUser = user;
      accountEpoch.current++; setLoading(true);
      setSession(next);
      setItems([]); setTasks([]);
      // Bring demo items from this browser into the account once the student signs in.
      const ready = next && (event === "SIGNED_IN" || event === "INITIAL_SESSION") ? importLocalItems().then(() => undefined) : Promise.resolve();
      void ready.then(refresh).catch(async (err) => { await refresh(); setError(err.message); });
    });
    return () => data.subscription.unsubscribe();
  }, [refresh]);

  async function change(id: string, patch: Parameters<typeof updateSavedItem>[1]) {
    setItems((current) => current.map((item) => (item.id === id ? { ...item, ...patch } : item)));
    try {
      await updateSavedItem(id, patch, items.find(item => item.id === id)?.itemType);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save the change.");
      void refresh();
    }
  }

  async function remove(id: string) {
    try {
      await removeSavedItem(id, items.find(item => item.id === id)?.itemType);
      setItems((current) => current.filter((item) => item.id !== id));
      setTasks(current => current.filter(task => task.itemId !== id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not remove the item.");
    }
  }

  async function addExternal(event: FormEvent) {
    event.preventDefault(); setAdding(true);
    try {
      await addExternalOpportunity(external);
      setExternal({ title: "", organization: "", url: "", deadline: "", notes: "" }); await refresh();
    } catch (err) { setError(err instanceof Error ? err.message : "Could not save opportunity."); }
    finally { setAdding(false); }
  }

  return (
    <div className="content-page">
      <header className="page-heading">
        <p className="eyebrow">Your academic and career workspace</p>
        <h1>My Plan</h1>
        <p>Keep promising people, events, resources, and internship links together with the next action.</p>
      </header>
      <AccountPanel session={session} />
      {error && <div className="plan-note" role="alert">{error}</div>}
      <details className="external-opportunity-form"><summary>Add an external internship or opportunity</summary>
        <p>Save a link you found yourself. Compass does not access private postings or apply for you.</p>
        <form onSubmit={addExternal}>
          <label>Opportunity title<input required maxLength={240} value={external.title} onChange={e => setExternal({ ...external, title: e.target.value })} /></label>
          <label>Company or organization<input maxLength={240} value={external.organization} onChange={e => setExternal({ ...external, organization: e.target.value })} /></label>
          <label>Opportunity URL<input required type="url" value={external.url} onChange={e => setExternal({ ...external, url: e.target.value })} placeholder="https://…" /></label>
          <label>Application deadline<input type="date" value={external.deadline} onChange={e => setExternal({ ...external, deadline: e.target.value })} onBlur={e => setExternal({ ...external, deadline: e.target.value })} /></label>
          <label>Opportunity notes<textarea maxLength={4000} value={external.notes} onChange={e => setExternal({ ...external, notes: e.target.value })} /></label>
          <button disabled={loading || adding || !external.title.trim() || !external.url.trim()}>Save opportunity</button>
        </form>
      </details>
      <section className="plan-list">
        {loading && <p role="status">Loading your plan…</p>}
        {!loading && items.length === 0 && <div className="empty-state"><h2>Your plan is empty.</h2><p>Save a result from Explore or Ask Compass to begin.</p></div>}
        {items.map((item) => (
          <article className="plan-item" key={item.id}>
            <div><span className="type-chip">{item.itemType.replaceAll("_", " ")}</span><h2>{item.title}</h2>{item.organization && <p>{item.organization}</p>}</div>
            <label>Status<select value={item.status} onChange={(event) => void change(item.id, { status: event.target.value as SavedItem["status"] })}>{statuses.map((status) => <option key={status}>{status}</option>)}</select></label>
            <label>Personal deadline<input type="date" value={item.personalDeadline || ""} onChange={(event) => void change(item.id, { personalDeadline: event.target.value })} onBlur={event => { if (event.target.value !== (item.personalDeadline || "")) void change(item.id, { personalDeadline: event.target.value }); }} /></label>
            <label>Notes<input value={item.notes || ""} placeholder="Next step" onChange={(event) => setItems((current) => current.map((i) => (i.id === item.id ? { ...i, notes: event.target.value } : i)))} onBlur={(event) => void change(item.id, { notes: event.target.value })} /></label>
            {safeSourceUrl(item.sourceUrl) && <a href={safeSourceUrl(item.sourceUrl)!} target="_blank" rel="noreferrer">Source <ExternalLink size={14} /></a>}
            <button className="icon-button" onClick={() => void remove(item.id)} aria-label="Remove"><Trash2 size={17} /></button>
            <PlanTasks item={item} tasks={tasks.filter(task => task.itemId === item.id)} refresh={refresh} onError={setError} />
          </article>
        ))}
      </section>
    </div>
  );
}
