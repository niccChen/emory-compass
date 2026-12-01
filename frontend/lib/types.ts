/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

export type RecordType = "faculty" | "academic_event" | "career_event" | "career_resource";
export type LifecycleStatus = "active" | "stale" | "expired";

export type OpportunityRecord = {
  id: string;
  record_type: RecordType;
  title: string;
  organization: string;
  department: string | null;
  summary: string;
  tags: string[];
  audience: string[];
  event_start: string | null;
  event_end: string | null;
  location: string | null;
  source_name: string;
  source_url: string;
  source_excerpt: string;
  contact_url: string | null;
  registration_url: string | null;
  lab_url?: string | null;
  personal_url?: string | null;
  profile_url?: string | null;
  last_verified_at: string;
  added_on?: string | null;
  lifecycle_status: LifecycleStatus;
  source_passages?: string[];
};

export type RankedRecord = {
  record: OpportunityRecord;
  score: number;
  matched_terms: string[];
  features: Record<string, number>;
};

export type SearchAction = "auto" | "new_search" | "compare" | "similar" | "refine";

export type SearchOptions = {
  action?: SearchAction;
  selected_record_ids?: string[];
  name_choices?: Record<string, string>;
};

export type NameResolution = {
  mention_id: string;
  input_text: string;
  status: "exact" | "corrected" | "confirmed" | "ambiguous" | "not_found";
  matched_record_id: string | null;
  matched_name: string | null;
  candidates: Array<{ record_id: string; title: string; department: string | null; source_url: string }>;
};

export type Comparison = {
  record_ids: string[];
  rows: Array<{ label: string; values: Array<{ record_id: string; text: string; source_url: string | null }> }>;
  shared_topics: string[];
  differences: string[];
};

export type AiStatus = {
  provider: "openai";
  model: string;
  mode: string;
  key_configured: boolean;
  status: "disabled" | "not_configured" | "configured";
};

export type SearchResponse = {
  session_id: string;
  plan: { intent: string; action: string; reason: string };
  answer: string;
  results: RankedRecord[];
  evidence: Array<{
    record_id: string;
    link_url?: string | null;
    title?: string;
    source_name: string;
    source_url: string;
    source_excerpt: string;
    last_verified_at: string;
    source: string;
    segment_score: number;
  }>;
  verification: { status: string; reason: string; mode: "heuristic" | "llm" };
  warnings: string[];
  requirements: Array<{ label: string; text: string }>;
  alignment: Array<{
    requirement_label: string;
    requirement_text: string;
    record_id: string;
    source: string;
    source_url: string;
    evidence: string;
    score: number;
    verification: string;
    verification_reason: string;
    verification_mode: string;
  }>;
  trace: Array<{ stage: string; mode: string; detail: string }>;
  effective_query: string;
  comparison?: Comparison | null;
  name_resolutions?: NameResolution[];
  needs_clarification?: boolean;
  name_resolution_query?: string;
  suggested_searches?: Array<{ label: string; query: string; explanation: string }>;
};

export type SavedItem = {
  id: string;
  itemId: string;
  itemType: RecordType | "external_internship";
  title: string;
  sourceUrl: string;
  status: "interested" | "preparing" | "contacted" | "applied" | "attended" | "completed";
  personalDeadline?: string;
  notes?: string;
  organization?: string;
  /** Event time and place when the student saved (or last acknowledged) a catalog event. */
  eventSnapshot?: EventSnapshot | null;
};

export type EventSnapshot = { event_start: string | null; event_end: string | null; location: string | null };

export type PlanTask = { id: string; itemId: string; title: string; dueDate?: string; completed: boolean };
