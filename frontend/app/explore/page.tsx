/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

"use client";

import { useEffect, useDeferredValue, useState } from "react";
import { Search } from "lucide-react";
import { getCatalog } from "@/lib/api";
import type { OpportunityRecord, RecordType } from "@/lib/types";
import { OpportunityCard } from "@/components/OpportunityCard";

const tabs: Array<{ label: string; value: RecordType | "all" }> = [
  { label: "All", value: "all" },
  { label: "Research", value: "faculty" },
  { label: "Academic events", value: "academic_event" },
  { label: "Career events", value: "career_event" },
  { label: "Internship resources", value: "career_resource" },
];

export default function ExplorePage() {
  const [records, setRecords] = useState<OpportunityRecord[]>([]);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [tab, setTab] = useState<RecordType | "all">("all");
  const [loading, setLoading] = useState(true);
  const deferredQuery = useDeferredValue(query.toLowerCase());

  useEffect(() => {
    getCatalog().then(setRecords).catch((err: Error) => setError(err.message)).finally(() => setLoading(false));
  }, []);

  const filtered = records.filter((record) => {
    const matchesTab = tab === "all" || record.record_type === tab;
    const haystack = [record.title, record.department, record.summary, ...record.tags].join(" ").toLowerCase();
    return matchesTab && (!deferredQuery || haystack.includes(deferredQuery));
  });

  return (
    <div className="content-page">
      <header className="page-heading">
        <p className="eyebrow">Verified Emory sources</p>
        <h1>Explore opportunities</h1>
        <p>Browse a deliberately small, inspectable catalog. Every result links back to its official source.</p>
      </header>
      <div className="search-box"><Search size={20} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search NLP, consulting, research, Handshake..." /></div>
      <div className="tab-row">{tabs.map((item) => <button className={tab === item.value ? "active" : ""} onClick={() => setTab(item.value)} key={item.value}>{item.label}</button>)}</div>
      {error && <p className="error-box">{error} Start the FastAPI backend on port 8000.</p>}
      <p className="catalog-note">Past events are hidden. Records needing re-verification remain visible.</p>
      <div className="result-count" aria-live="polite">{loading ? "Loading records…" : `${filtered.length} record${filtered.length === 1 ? "" : "s"}`}</div>
      {!loading && !error && filtered.length === 0 && <div className="empty-state"><h2>No matching opportunities.</h2><p>Try another category or search term. Past events are hidden.</p></div>}
      <section className="card-grid">{filtered.map((record) => <OpportunityCard record={record} key={record.id} />)}</section>
    </div>
  );
}
