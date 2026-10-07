"use client";

import { useCallback, useEffect, useState } from "react";
import { ExternalLink, Trash2 } from "lucide-react";
import type { Session } from "@supabase/supabase-js";
import { AccountPanel } from "@/components/AccountPanel";
import { importLocalItems, loadSavedItems, removeSavedItem, updateSavedItem } from "@/lib/saved";
import { supabase } from "@/lib/supabase";
import type { SavedItem } from "@/lib/types";

const statuses: SavedItem["status"][] = ["interested", "preparing", "contacted", "applied", "attended", "completed"];

export default function PlanPage() {
  const [items, setItems] = useState<SavedItem[]>([]);
  const [session, setSession] = useState<Session | null>(null);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    try {
      setItems(await loadSavedItems());
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load your plan.");
    }
  }, []);

  useEffect(() => {
    if (!supabase) {
      void refresh();
      return;
    }
    void supabase.auth.getSession().then(({ data }) => setSession(data.session));
    const { data } = supabase.auth.onAuthStateChange((event, next) => {
      setSession(next);
      // Bring demo items from this browser into the account once the student signs in.
      const ready = event === "SIGNED_IN" ? importLocalItems().then(() => undefined) : Promise.resolve();
      void ready.catch((err) => setError(err.message)).finally(refresh);
    });
    return () => data.subscription.unsubscribe();
  }, [refresh]);

  async function change(id: string, patch: Parameters<typeof updateSavedItem>[1]) {
    setItems((current) => current.map((item) => (item.id === id ? { ...item, ...patch } : item)));
    try {
      await updateSavedItem(id, patch);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save the change.");
      void refresh();
    }
  }

  async function remove(id: string) {
    try {
      await removeSavedItem(id);
      setItems((current) => current.filter((item) => item.id !== id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not remove the item.");
    }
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
      <section className="plan-list">
        {items.length === 0 && <div className="empty-state"><h2>Your plan is empty.</h2><p>Save a result from Explore or Ask Compass to begin.</p></div>}
        {items.map((item) => (
          <article className="plan-item" key={item.id}>
            <div><span className="type-chip">{item.itemType.replaceAll("_", " ")}</span><h2>{item.title}</h2></div>
            <label>Status<select value={item.status} onChange={(event) => void change(item.id, { status: event.target.value as SavedItem["status"] })}>{statuses.map((status) => <option key={status}>{status}</option>)}</select></label>
            <label>Personal deadline<input type="date" value={item.personalDeadline || ""} onChange={(event) => void change(item.id, { personalDeadline: event.target.value })} /></label>
            <label>Notes<input value={item.notes || ""} placeholder="Next step" onChange={(event) => setItems((current) => current.map((i) => (i.id === item.id ? { ...i, notes: event.target.value } : i)))} onBlur={(event) => void change(item.id, { notes: event.target.value })} /></label>
            <a href={item.sourceUrl} target="_blank" rel="noreferrer">Source <ExternalLink size={14} /></a>
            <button className="icon-button" onClick={() => void remove(item.id)} aria-label="Remove"><Trash2 size={17} /></button>
          </article>
        ))}
      </section>
    </div>
  );
}
