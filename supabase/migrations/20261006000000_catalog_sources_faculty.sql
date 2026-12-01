-- THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
-- A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
-- - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

-- Public catalog: source inventory, departments, faculty research profiles and the search catalog.
-- Rows are loaded by scripts/load_supabase.py with the service role; the public can only read.

create extension if not exists "pgcrypto";

create type public.source_layer as enum ('entry_point', 'evidence_page');
create type public.source_status as enum ('ok', 'not_found', 'unreachable', 'private', 'retired', 'moved');
-- How a source was last confirmed: registry review, a build-script quote check, a browser quote
-- check (pages that block scripts), or only that the link loads.
create type public.check_method as enum ('registry_review', 'quote_script', 'quote_browser', 'link_checked');
create type public.appointment_type as enum ('tenure_track', 'teaching');
-- student: faculty-written notes about students; status: leave, lab closed, not taking students;
-- appointment: secondary departments.
create type public.faculty_note_kind as enum ('student', 'status', 'appointment');
create type public.compass_record_type as enum ('faculty', 'academic_event', 'career_event', 'career_resource');

create or replace function public.set_updated_at() returns trigger
language plpgsql as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

-- Two layers: entry points mirror docs/SOURCE_REGISTRY.csv; evidence pages are generated from
-- faculty data and point back to the entry point(s) they were found from.
create table public.sources (
  id text primary key,
  layer public.source_layer not null,
  kind text not null,
  name text,
  unit text,
  url text not null,
  status public.source_status not null default 'ok',
  check_method public.check_method not null,
  last_checked date not null,
  recheck_interval_days integer check (recheck_interval_days > 0),
  check_scope text,
  notes text,
  also_relevant_to text[] not null default '{}',
  affiliation_basis text,
  affiliation_evidence_url text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (id ~ '^[A-Z]+-[0-9A-Za-z]+$'),
  check (url ~ '^https?://'),
  -- Only entry points carry a re-check schedule; evidence pages inherit their entry point's.
  check ((layer = 'entry_point') = (recheck_interval_days is not null))
);
create index sources_url_idx on public.sources (url);

create table public.source_entry_points (
  evidence_source_id text not null references public.sources(id) on delete cascade,
  entry_source_id text not null references public.sources(id) on delete cascade,
  primary key (evidence_source_id, entry_source_id)
);
create index source_entry_points_entry_idx on public.source_entry_points (entry_source_id);

create table public.departments (
  id text primary key,
  name text not null unique,
  directory_url text not null,
  entry_source_id text not null references public.sources(id),
  check (id ~ '^[a-z]+$')
);

create table public.research_areas (
  id bigint generated always as identity primary key,
  department_id text not null references public.departments(id) on delete cascade,
  name text not null,
  unique (department_id, name)
);

create table public.faculty (
  id text primary key,
  department_id text not null references public.departments(id),
  name text not null,
  title text not null,
  rank text,
  appointment_type public.appointment_type not null,
  admin_roles text[] not null default '{}',
  office text,
  email text,
  directory_url text not null,
  profile_url text not null,
  lab_name text,
  lab_url text,
  personal_url text,
  scholar_url text,
  entry_source_id text not null references public.sources(id),
  research_statement text,
  research_statement_source_id text references public.sources(id),
  courses text[] not null default '{}',
  last_verified_at date not null,
  published boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (id ~ '^faculty-[a-z0-9-]+$'),
  check ((research_statement is null) = (research_statement_source_id is null))
);
create index faculty_department_idx on public.faculty (department_id);

create table public.faculty_research_areas (
  faculty_id text not null references public.faculty(id) on delete cascade,
  research_area_id bigint not null references public.research_areas(id) on delete cascade,
  primary key (faculty_id, research_area_id)
);
create index faculty_research_areas_area_idx on public.faculty_research_areas (research_area_id);

-- Every keyword keeps the verbatim quote that supports it and the page it came from.
create table public.faculty_keywords (
  id bigint generated always as identity primary key,
  faculty_id text not null references public.faculty(id) on delete cascade,
  position integer not null,
  keyword text not null,
  evidence_text text not null,
  source_id text not null references public.sources(id),
  check_method public.check_method not null,
  unique (faculty_id, position)
);
create index faculty_keywords_keyword_idx on public.faculty_keywords (lower(keyword));
create index faculty_keywords_source_idx on public.faculty_keywords (source_id);

create table public.faculty_notes (
  id bigint generated always as identity primary key,
  faculty_id text not null references public.faculty(id) on delete cascade,
  kind public.faculty_note_kind not null,
  text text not null,
  source_id text not null references public.sources(id),
  check_method public.check_method not null
);
create index faculty_notes_faculty_idx on public.faculty_notes (faculty_id, kind);

-- Searchable catalog used by the agent. Faculty rows mirror public.faculty through faculty_id.
create table public.catalog_records (
  id text primary key,
  record_type public.compass_record_type not null,
  faculty_id text references public.faculty(id) on delete cascade,
  title text not null,
  organization text not null,
  department text,
  summary text not null,
  tags text[] not null default '{}',
  audience text[] not null default '{}',
  event_start timestamptz,
  event_end timestamptz,
  location text,
  source_name text not null,
  source_url text not null,
  source_excerpt text not null,
  source_passages text[] not null default '{}',
  contact_url text,
  registration_url text,
  lab_url text,
  personal_url text,
  profile_url text,
  last_verified_at date not null,
  published boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (id ~ '^[a-z0-9-]+$'),
  check (source_url ~ '^https?://'),
  -- Mirrors OpportunityRecord: events need a timezone-aware end that is not before the start.
  check (record_type not in ('academic_event', 'career_event') or event_end is not null),
  check (event_start is null or event_end is null or event_end >= event_start),
  check ((record_type = 'faculty') = (faculty_id is not null))
);
create index catalog_records_type_idx on public.catalog_records (record_type) where published;
create index catalog_records_department_idx on public.catalog_records (department) where published;
create index catalog_records_event_end_idx on public.catalog_records (event_end) where record_type in ('academic_event', 'career_event');

create trigger sources_updated_at before update on public.sources
  for each row execute function public.set_updated_at();
create trigger faculty_updated_at before update on public.faculty
  for each row execute function public.set_updated_at();
create trigger catalog_records_updated_at before update on public.catalog_records
  for each row execute function public.set_updated_at();

-- Public, read-only access to published catalog data. Writes go through the service role.
alter table public.sources enable row level security;
alter table public.source_entry_points enable row level security;
alter table public.departments enable row level security;
alter table public.research_areas enable row level security;
alter table public.faculty enable row level security;
alter table public.faculty_research_areas enable row level security;
alter table public.faculty_keywords enable row level security;
alter table public.faculty_notes enable row level security;
alter table public.catalog_records enable row level security;

create policy "Sources are public" on public.sources for select using (true);
create policy "Source links are public" on public.source_entry_points for select using (true);
create policy "Departments are public" on public.departments for select using (true);
create policy "Research areas are public" on public.research_areas for select using (true);
create policy "Published faculty are public" on public.faculty for select using (published);
create policy "Faculty areas follow faculty" on public.faculty_research_areas for select
  using (exists (select 1 from public.faculty f where f.id = faculty_id and f.published));
create policy "Faculty keywords follow faculty" on public.faculty_keywords for select
  using (exists (select 1 from public.faculty f where f.id = faculty_id and f.published));
create policy "Faculty notes follow faculty" on public.faculty_notes for select
  using (exists (select 1 from public.faculty f where f.id = faculty_id and f.published));
create policy "Published catalog is public" on public.catalog_records for select using (published);
