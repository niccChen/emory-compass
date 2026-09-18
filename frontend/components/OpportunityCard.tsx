"use client";

import { BookmarkPlus, CalendarDays, ExternalLink, MapPin, ShieldCheck } from "lucide-react";
import { saveRecord } from "@/lib/saved";
import type { OpportunityRecord } from "@/lib/types";

const labels: Record<OpportunityRecord["record_type"], string> = {
  faculty: "Research",
  academic_event: "Academic event",
  career_event: "Career event",
  career_resource: "Career resource",
};

export function OpportunityCard({ record }: { record: OpportunityRecord }) {
  const date = record.event_start
    ? new Intl.DateTimeFormat("en-US", { dateStyle: "medium", timeStyle: "short" }).format(new Date(record.event_start))
    : null;

  return (
    <article className="opportunity-card">
      <div className="card-topline">
        <span className={`type-chip type-${record.record_type}`}>{labels[record.record_type]}</span>
        <span className="verified"><ShieldCheck size={14} /> Verified {record.last_verified_at}</span>
      </div>
      <h3>{record.title}</h3>
      <p className="organization">{record.department || record.organization}</p>
      <p>{record.summary}</p>
      {date && <p className="meta-line"><CalendarDays size={15} />{date}</p>}
      {record.location && <p className="meta-line"><MapPin size={15} />{record.location}</p>}
      <div className="tags">{record.tags.slice(0, 4).map((tag) => <span key={tag}>{tag}</span>)}</div>
      <details>
        <summary>Why this is verified</summary>
        <blockquote>{record.source_excerpt}</blockquote>
      </details>
      <div className="card-actions">
        <button onClick={() => saveRecord(record)}><BookmarkPlus size={16} />Save to My Plan</button>
        <a href={record.source_url} target="_blank" rel="noreferrer">Official source<ExternalLink size={15} /></a>
      </div>
    </article>
  );
}

