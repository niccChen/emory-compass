/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

"use client";

import { useState } from "react";
import { AlertTriangle, BookmarkCheck, BookmarkPlus, CalendarDays, Clock, ExternalLink, MapPin, ShieldCheck, Users } from "lucide-react";
import { eventEligibility } from "@/lib/eligibility";
import { useSavedRecords } from "@/components/SavedRecordsProvider";
import { saveRecord } from "@/lib/saved";
import { safeSourceUrl } from "@/lib/compass-conversation";
import type { OpportunityRecord } from "@/lib/types";

const labels: Record<OpportunityRecord["record_type"], string> = {
  faculty: "Research",
  academic_event: "Academic event",
  career_event: "Career event",
  career_resource: "Career resource",
};

export function OpportunityCard({ record }: { record: OpportunityRecord }) {
  const savedRecords = useSavedRecords();
  const scope = `${savedRecords.generation}:${record.id}`;
  const [pendingSave, setPendingSave] = useState<{ scope: string; state: "saving" | "error" | "idle" }>({ scope: "", state: "idle" });
  const saveState = pendingSave.scope === scope ? pendingSave.state : "idle";
  const isSaved = savedRecords.ids.has(record.id);
  async function save() {
    if (!savedRecords.ready || savedRecords.owner === undefined || isSaved || saveState === "saving") return;
    const actor = savedRecords.generation;
    setPendingSave({ scope, state: "saving" });
    try {
      await saveRecord(record, savedRecords.owner);
      savedRecords.markSaved(record.id, actor);
      setPendingSave({ scope, state: "idle" });
    } catch {
      setPendingSave({ scope, state: "error" });
    }
  }
  const date = record.event_start
    ? new Intl.DateTimeFormat("en-US", { dateStyle: "medium", timeStyle: "short", timeZone: "America/New_York" }).format(new Date(record.event_start))
    : null;
  const StatusIcon = record.lifecycle_status === "stale" ? AlertTriangle : record.lifecycle_status === "expired" ? Clock : ShieldCheck;
  const statusLabel = record.lifecycle_status === "stale" ? "Needs re-verification" : record.lifecycle_status === "expired" ? "Expired" : "Active";
  const eligibility = eventEligibility(record);
  const lab = safeSourceUrl(record.lab_url), personal = safeSourceUrl(record.personal_url);
  const profile = safeSourceUrl(record.profile_url || record.source_url), registration = safeSourceUrl(record.registration_url);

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
      {date && <p className="meta-line"><CalendarDays size={15} />{date} (Eastern)</p>}
      {record.location && <p className="meta-line"><MapPin size={15} />{record.location}</p>}
      {eligibility && <div className={`eligibility-line${eligibility.limited ? " eligibility-limited" : ""}`}>
        <Users size={15} aria-hidden="true" />
        {eligibility.audience && <span><strong>Who can attend:</strong> {eligibility.audience}</span>}
        {eligibility.inviteOnly && <span className="eligibility-chip">Invite-only</span>}
        {eligibility.registrationRequired && <span className="eligibility-chip">Registration required</span>}
      </div>}
      <div className="tags">{record.tags.slice(0, 4).map((tag) => <span key={tag}>{tag}</span>)}</div>
      <details>
        <summary>Source evidence</summary>
        <blockquote>{record.source_excerpt}</blockquote>
      </details>
      <div className="card-actions">
        {savedRecords.error ? <button onClick={savedRecords.retry}><BookmarkPlus size={16} />Retry saved status</button> : <button onClick={() => void save()} disabled={!savedRecords.ready || saveState === "saving" || isSaved}>
          {isSaved ? <><BookmarkCheck size={16} />Saved</> : <><BookmarkPlus size={16} />{!savedRecords.ready ? "Checking saved status…" : saveState === "saving" ? "Saving…" : saveState === "error" ? "Retry save" : "Save to My Space"}</>}
        </button>}
        {lab && <a href={lab} target="_blank" rel="noreferrer">Lab website<ExternalLink size={15} /></a>}
        {personal && <a href={personal} target="_blank" rel="noreferrer">Personal website<ExternalLink size={15} /></a>}
        {!lab && !personal && profile && <a href={profile} target="_blank" rel="noreferrer">{record.profile_url ? "Official profile" : "Official source"}<ExternalLink size={15} /></a>}
        {registration && record.lifecycle_status !== "expired" && <a href={registration} target="_blank" rel="noreferrer">Registration details<ExternalLink size={15} /></a>}
      </div>
    </article>
  );
}
