"use client";

import { useEffect, useState } from "react";
import { ExternalLink, Trash2 } from "lucide-react";
import { loadSavedItems, removeSavedItem, updateSavedItem } from "@/lib/saved";
import type { SavedItem } from "@/lib/types";

const statuses: SavedItem["status"][] = ["interested", "preparing", "contacted", "applied", "attended", "completed"];

export default function PlanPage() {
  const [items, setItems] = useState<SavedItem[]>([]);
  useEffect(() => setItems(loadSavedItems()), []);

  return (
    <div className="content-page">
      <header className="page-heading">
        <p className="eyebrow">Your academic and career workspace</p>
        <h1>My Plan</h1>
        <p>Keep promising people, events, resources, and internship links together with the next action.</p>
      </header>
      <div className="plan-note">Demo mode stores items in this browser. Connect Supabase to sync a signed-in student across devices.</div>
      <section className="plan-list">
        {items.length === 0 && <div className="empty-state"><h2>Your plan is empty.</h2><p>Save a result from Explore or Ask Compass to begin.</p></div>}
        {items.map((item) => (
          <article className="plan-item" key={item.id}>
            <div><span className="type-chip">{item.itemType.replaceAll("_", " ")}</span><h2>{item.title}</h2></div>
            <label>Status<select value={item.status} onChange={(event) => setItems(updateSavedItem(item.id, { status: event.target.value as SavedItem["status"] }))}>{statuses.map((status) => <option key={status}>{status}</option>)}</select></label>
            <label>Personal deadline<input type="date" value={item.personalDeadline || ""} onChange={(event) => setItems(updateSavedItem(item.id, { personalDeadline: event.target.value }))} /></label>
            <a href={item.sourceUrl} target="_blank" rel="noreferrer">Source <ExternalLink size={14} /></a>
            <button className="icon-button" onClick={() => setItems(removeSavedItem(item.id))} aria-label="Remove"><Trash2 size={17} /></button>
          </article>
        ))}
      </section>
    </div>
  );
}

