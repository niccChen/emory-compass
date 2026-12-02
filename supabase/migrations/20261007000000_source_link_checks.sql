-- THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
-- A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
-- - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

-- Automated URL availability is separate from human verification and source status.
alter table public.sources
  add column last_link_checked_at timestamptz,
  add column link_checked_url text,
  add column link_status text check (link_status in ('reachable', 'broken', 'needs_review')),
  add column link_http_status integer check (link_http_status between 100 and 599),
  add column link_final_url text,
  add column link_error text;

comment on column public.sources.last_link_checked_at is
  'Automatic availability check only; never replaces last_checked or catalog last_verified_at.';
comment on column public.sources.link_checked_url is
  'URL actually checked. If different from url, the result is outdated until the next run.';
