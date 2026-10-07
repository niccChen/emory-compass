"use client";

import { useState } from "react";
import { AlertTriangle, BookmarkCheck, BookmarkPlus, CalendarDays, Clock, ExternalLink, MapPin, ShieldCheck } from "lucide-react";
import { saveRecord } from "@/lib/saved";
import type { OpportunityRecord } from "@/lib/types";

const labels: Record<OpportunityRecord["record_type"], string> = {
  faculty: "Research",
  academic_event: "Academic event",
  career_event: "Career event",
  career_resource: "Career resource",
};

export function OpportunityCard({ record }: { record: OpportunityRecord }) {
  const [saveState, setSaveState] = useState<"idle" | "saving" | "saved" | "error">("idle");
  async function save() {
    setSaveState("saving");
    try {
      await saveRecord(record);
      setSaveState("saved");
    } catch {
      setSaveState("error");
    }
  }
  const date = record.event_start
    ? new Intl.DateTimeFormat("en-US", { dateStyle: "medium", timeStyle: "short", timeZone: "America/New_York" }).format(new Date(record.event_start))
    : null;
  const StatusIcon = record.lifecycle_status === "stale" ? AlertTriangle : record.lifecycle_status === "expired" ? Clock : ShieldCheck;
  const statusLabel = record.lifecycle_status === "stale" ? "Needs re-verification" : record.lifecycle_status === "expired" ? "Expired" : "Active";

  return (
    <article className="opportunity-card">
      <div className="card-topline">
        <span className={`type-chip type-${record.record_type}`}>{labels[record.record_type]}</span>
        <span className={`lifecycle-badge lifecycle-${record.lifecycle_status}`}><StatusIcon size={14} aria-hidden="true" />{statusLabel}</span>
      </div>
      <p className="last-verified">Last verified: {record.last_verified_at}</p>
      <h3>{record.title}</h3>
      <p className="organization">{record.department || record.organization}</p>
      <p>{record.summary}</p>
      {date && <p className="meta-line"><CalendarDays size={15} />{date}</p>}
      {record.location && <p className="meta-line"><MapPin size={15} />{record.location}</p>}
      <div className="tags">{record.tags.slice(0, 4).map((tag) => <span key={tag}>{tag}</span>)}</div>
      <details>
        <summary>Source evidence</summary>
        <blockquote>{record.source_excerpt}</blockquote>
      </details>
      <div className="card-actions">
        <button onClick={() => void save()} disabled={saveState === "saving" || saveState === "saved"}>
          {saveState === "saved" ? <><BookmarkCheck size={16} />Saved</> : <><BookmarkPlus size={16} />{saveState === "error" ? "Retry save" : "Save to My Plan"}</>}
        </button>
        {record.lab_url && <a href={record.lab_url} target="_blank" rel="noreferrer">Lab website<ExternalLink size={15} /></a>}
        {record.personal_url && <a href={record.personal_url} target="_blank" rel="noreferrer">Personal website<ExternalLink size={15} /></a>}
        {!record.lab_url && !record.personal_url && <a href={record.profile_url || record.source_url} target="_blank" rel="noreferrer">{record.profile_url ? "Official profile" : "Official source"}<ExternalLink size={15} /></a>}
      </div>
    </article>
  );
}
