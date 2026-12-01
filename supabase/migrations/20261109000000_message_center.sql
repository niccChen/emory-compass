-- THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
-- A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
-- - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

-- Message center: students turn each kind of message on or off for My Space and for email.
--
-- Categories (keys of profiles.notification_categories):
--   deadline_reminders  lead-time reminders before a deadline        in_app, email
--   overdue_alerts      a deadline passed and the item is unfinished in_app, email
--   daily_summary       one morning email listing what is coming up  email only
--   new_matches         newly added catalog records that match the
--                       student's major or interests                 in_app, email
--   event_changes       a saved event's time or place changed, or it
--                       was removed from the catalog                 in_app, email
--
-- A category reaches a channel only when that channel is also selected in
-- profiles.notification_channels, so "No reminders" still turns everything off.
-- Missing keys fall back to the defaults in public.notification_default().

create or replace function public.notification_default(category text, channel text)
returns boolean
language sql
immutable
set search_path = ''
as $$
  select case
    when category = 'daily_summary' and channel = 'email' then false
    when category = 'daily_summary' then false
    when category = 'new_matches' and channel = 'email' then false
    when category in ('deadline_reminders', 'overdue_alerts', 'new_matches', 'event_changes')
      and channel in ('in_app', 'email') then true
    else false
  end;
$$;

create or replace function public.valid_notification_categories(prefs jsonb)
returns boolean
language sql
immutable
set search_path = ''
as $$
  select pg_catalog.jsonb_typeof(prefs) = 'object'
    and not exists (
      select 1
      from pg_catalog.jsonb_each(prefs) as category(key, value)
      where category.key not in ('deadline_reminders', 'overdue_alerts', 'daily_summary', 'new_matches', 'event_changes')
        or pg_catalog.jsonb_typeof(category.value) <> 'object'
        or exists (
          select 1
          from pg_catalog.jsonb_each(category.value) as setting(key, value)
          where setting.key not in ('in_app', 'email')
            or pg_catalog.jsonb_typeof(setting.value) <> 'boolean'
            or (category.key = 'daily_summary' and setting.key = 'in_app')
        )
    );
$$;

create or replace function public.notification_enabled(
  channels text[],
  prefs jsonb,
  category text,
  channel text
)
returns boolean
language sql
immutable
set search_path = ''
as $$
  select coalesce(channel = any(channels), false)
    and coalesce((prefs -> category ->> channel)::boolean, public.notification_default(category, channel));
$$;

alter table public.profiles
  add column if not exists notification_categories jsonb not null default '{
    "deadline_reminders": {"in_app": true, "email": true},
    "overdue_alerts": {"in_app": true, "email": true},
    "daily_summary": {"email": false},
    "new_matches": {"in_app": true, "email": false},
    "event_changes": {"in_app": true, "email": true}
  }'::jsonb;

alter table public.profiles drop constraint if exists profiles_notification_categories_check;
alter table public.profiles add constraint profiles_notification_categories_check
  check (public.valid_notification_categories(notification_categories));

comment on column public.profiles.notification_categories is
  'Per-category message settings for My Space (in_app) and email. A channel must also be selected in notification_channels.';

-- New-match alerts need to know when a record entered the catalog. Older records stay null
-- and are never announced as new.
alter table public.catalog_records add column if not exists added_on date;
comment on column public.catalog_records.added_on is
  'Date the record was first added to the published catalog; drives new-match alerts. Null for the original catalog.';

-- Event-change alerts compare a saved event against the time and place the student saw when saving it.
alter table public.saved_items add column if not exists event_snapshot jsonb;
comment on column public.saved_items.event_snapshot is
  'Event start, end and location when the student saved (or last acknowledged) the event.';

create or replace function public.event_snapshot_of(record_id text)
returns jsonb
language sql
stable
security definer
set search_path = public
as $$
  select jsonb_build_object('event_start', c.event_start, 'event_end', c.event_end, 'location', c.location)
  from public.catalog_records c
  where c.id = record_id and c.record_type in ('academic_event', 'career_event');
$$;

create or replace function public.capture_event_snapshot()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  if new.event_snapshot is null then
    new.event_snapshot := public.event_snapshot_of(new.catalog_record_id);
  end if;
  return new;
end;
$$;

drop trigger if exists saved_items_event_snapshot on public.saved_items;
create trigger saved_items_event_snapshot before insert on public.saved_items
  for each row execute function public.capture_event_snapshot();

-- Existing saved events start from their current values, so the update does not report old changes.
update public.saved_items s
set event_snapshot = public.event_snapshot_of(s.catalog_record_id)
where s.event_snapshot is null;

-- Deadline reminder emails now respect the deadline_reminders email toggle.
create or replace function public.claim_email_reminders(
  p_run_date date,
  p_limit integer default 100
)
returns table (
  delivery_id uuid,
  recipient_email text,
  recipient_name text,
  deadline_kind text,
  deadline_id text,
  item_title text,
  item_context text,
  deadline_date date,
  reminder_days_before integer
)
language sql
security definer
set search_path = public, auth
as $$
  with recipients as (
    select p.*, u.email as recipient_email
    from public.profiles p
    join auth.users u on u.id = p.id
    where u.email is not null
      and public.notification_enabled(p.notification_channels, p.notification_categories, 'deadline_reminders', 'email')
  ),
  candidates as (
    select
      p.id as user_id,
      p.recipient_email,
      nullif(trim(p.display_name), '') as recipient_name,
      'saved_item'::text as deadline_kind,
      s.id::text as deadline_id,
      c.title as item_title,
      c.organization as item_context,
      s.personal_deadline as deadline_date,
      lead.days_before as reminder_days_before
    from recipients p
    join public.saved_items s on s.user_id = p.id
    join public.catalog_records c on c.id = s.catalog_record_id
    cross join lateral unnest(p.reminder_days_before) as lead(days_before)
    where s.personal_deadline is not null
      and s.personal_deadline - lead.days_before = p_run_date

    union all

    select
      p.id,
      p.recipient_email,
      nullif(trim(p.display_name), ''),
      'external_opportunity'::text,
      e.id::text,
      e.title,
      coalesce(nullif(trim(e.organization), ''), 'External opportunity'),
      e.deadline,
      lead.days_before
    from recipients p
    join public.external_opportunities e on e.user_id = p.id
    cross join lateral unnest(p.reminder_days_before) as lead(days_before)
    where e.deadline is not null
      and e.deadline - lead.days_before = p_run_date

    union all

    select
      p.id,
      p.recipient_email,
      nullif(trim(p.display_name), ''),
      'task'::text,
      t.id::text,
      t.title,
      coalesce(c.title, e.title, 'My Space task'),
      t.due_date,
      lead.days_before
    from recipients p
    join public.tasks t on t.user_id = p.id
    left join public.saved_items s on s.id = t.saved_item_id
    left join public.catalog_records c on c.id = s.catalog_record_id
    left join public.external_opportunities e on e.id = t.external_opportunity_id
    cross join lateral unnest(p.reminder_days_before) as lead(days_before)
    where not t.completed
      and t.due_date is not null
      and t.due_date - lead.days_before = p_run_date
  ),
  claimed as (
    insert into public.email_reminder_deliveries (
      user_id, deadline_kind, deadline_id, deadline_date,
      reminder_days_before, scheduled_for
    )
    select
      ca.user_id, ca.deadline_kind, ca.deadline_id, ca.deadline_date,
      ca.reminder_days_before, p_run_date
    from candidates ca
    order by ca.deadline_date, ca.item_title
    limit greatest(1, least(coalesce(p_limit, 100), 500))
    on conflict (user_id, deadline_kind, deadline_id, deadline_date, reminder_days_before)
    do update set
      status = 'processing',
      attempt_count = public.email_reminder_deliveries.attempt_count + 1,
      last_error = null,
      updated_at = now()
    where (
        public.email_reminder_deliveries.status = 'failed'
        or (
          public.email_reminder_deliveries.status = 'processing'
          and public.email_reminder_deliveries.updated_at < now() - interval '30 minutes'
        )
      )
      and public.email_reminder_deliveries.attempt_count < 3
    returning id, user_id, deadline_kind, deadline_id, deadline_date, reminder_days_before
  )
  select
    cl.id,
    ca.recipient_email,
    ca.recipient_name,
    cl.deadline_kind,
    cl.deadline_id,
    ca.item_title,
    ca.item_context,
    cl.deadline_date,
    cl.reminder_days_before
  from claimed cl
  join candidates ca using (
    user_id, deadline_kind, deadline_id, deadline_date, reminder_days_before
  );
$$;

revoke all on function public.claim_email_reminders(date, integer) from public, anon, authenticated;
grant execute on function public.claim_email_reminders(date, integer) to service_role;

-- One ledger row per message item. Items for the same student and category are sent together
-- in one email, but each item is recorded so it is never announced twice.
create table if not exists public.email_message_deliveries (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  category text not null check (category in ('overdue_alerts', 'daily_summary', 'new_matches', 'event_changes')),
  dedupe_key text not null check (char_length(dedupe_key) between 1 and 300),
  scheduled_for date not null,
  status text not null default 'processing' check (status in ('processing', 'sent', 'failed')),
  attempt_count integer not null default 1 check (attempt_count between 1 and 3),
  provider_message_id text,
  last_error text,
  sent_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (user_id, category, dedupe_key)
);

create index if not exists email_message_deliveries_user_idx
  on public.email_message_deliveries (user_id, scheduled_for desc);

alter table public.email_message_deliveries enable row level security;

drop policy if exists "Users view own email message deliveries" on public.email_message_deliveries;
create policy "Users view own email message deliveries"
  on public.email_message_deliveries for select
  using (auth.uid() = user_id);
grant select on public.email_message_deliveries to authenticated;

drop trigger if exists email_message_deliveries_updated_at on public.email_message_deliveries;
create trigger email_message_deliveries_updated_at
  before update on public.email_message_deliveries
  for each row execute function public.set_updated_at();

-- Text match between a catalog record and a student's major and interests.
-- Terms shorter than three characters and "Undecided" never match.
create or replace function public.catalog_matches_profile(
  record public.catalog_records,
  major text,
  interests text[]
)
returns boolean
language sql
stable
set search_path = public
as $$
  select exists (
    select 1
    from unnest(array_append(coalesce(interests, '{}'::text[]), major)) as term(value)
    where char_length(trim(coalesce(term.value, ''))) >= 3
      and lower(trim(term.value)) not like 'undecided%'
      and position(
        lower(trim(term.value)) in lower(concat_ws(' ', record.title, record.department, record.summary,
          array_to_string(record.tags, ' ')))
      ) > 0
  );
$$;

create or replace function public.claim_email_messages(
  p_run_date date,
  p_limit integer default 200
)
returns table (
  delivery_id uuid,
  user_id uuid,
  recipient_email text,
  recipient_name text,
  category text,
  dedupe_key text,
  item_title text,
  item_context text,
  item_date date,
  item_url text
)
language sql
security definer
set search_path = public, auth
as $$
  with recipients as (
    select p.*, u.email as recipient_email, nullif(trim(p.display_name), '') as recipient_name
    from public.profiles p
    join auth.users u on u.id = p.id
    where u.email is not null and 'email' = any(p.notification_channels)
  ),
  open_deadlines as (
    select s.user_id, 'saved_item:' || s.id as item_key, c.title, 'Personal deadline' as context,
      s.personal_deadline as due, null::text as url
    from public.saved_items s
    join public.catalog_records c on c.id = s.catalog_record_id
    where s.personal_deadline is not null and s.status not in ('completed', 'attended')
    union all
    select e.user_id, 'external:' || e.id, e.title, coalesce(nullif(trim(e.organization), ''), 'External opportunity'),
      e.deadline, e.external_url
    from public.external_opportunities e
    where e.deadline is not null and e.status not in ('completed', 'attended')
    union all
    select t.user_id, 'task:' || t.id, t.title, coalesce(c.title, e.title, 'My Space task'), t.due_date, null
    from public.tasks t
    left join public.saved_items s on s.id = t.saved_item_id
    left join public.catalog_records c on c.id = s.catalog_record_id
    left join public.external_opportunities e on e.id = t.external_opportunity_id
    where t.due_date is not null and not t.completed
  ),
  candidates as (
    -- Overdue: sent once, the day after the deadline passes.
    select r.id as user_id, r.recipient_email, r.recipient_name, 'overdue_alerts'::text as category,
      d.item_key || ':' || d.due as dedupe_key, d.title as item_title, d.context as item_context,
      d.due as item_date, d.url as item_url
    from recipients r
    join open_deadlines d on d.user_id = r.id
    where public.notification_enabled(r.notification_channels, r.notification_categories, 'overdue_alerts', 'email')
      and d.due = p_run_date - 1

    union all

    -- Daily summary: one email per morning listing deadlines due in the next 7 days and anything overdue.
    select r.id, r.recipient_email, r.recipient_name, 'daily_summary',
      'summary:' || p_run_date || ':' || d.item_key, d.title, d.context, d.due, d.url
    from recipients r
    join open_deadlines d on d.user_id = r.id
    where public.notification_enabled(r.notification_channels, r.notification_categories, 'daily_summary', 'email')
      and d.due between p_run_date - 30 and p_run_date + 6

    union all

    -- New matches: records added in the last 7 days that match the student's major or interests.
    select r.id, r.recipient_email, r.recipient_name, 'new_matches',
      'record:' || c.id, c.title, coalesce(c.department, c.organization), c.event_start::date,
      coalesce(c.registration_url, c.profile_url, c.source_url)
    from recipients r
    join public.catalog_records c on c.published and c.added_on between p_run_date - 7 and p_run_date
    where public.notification_enabled(r.notification_channels, r.notification_categories, 'new_matches', 'email')
      and (c.event_end is null or c.event_end >= p_run_date::timestamptz)
      and public.catalog_matches_profile(c, r.major, r.research_interests || r.career_interests)
      and not exists (select 1 from public.saved_items s where s.user_id = r.id and s.catalog_record_id = c.id)

    union all

    -- Event changes: a saved event moved, changed place, or left the catalog.
    select r.id, r.recipient_email, r.recipient_name, 'event_changes',
      'event:' || c.id || ':' || md5(concat_ws('|', c.published, c.event_start, c.event_end, c.location)),
      c.title,
      case when not c.published then 'Removed from the Compass catalog'
           else concat_ws(' · ', to_char(c.event_start at time zone 'America/New_York', 'Mon DD, HH12:MI AM'), c.location)
      end,
      c.event_start::date, c.source_url
    from recipients r
    join public.saved_items s on s.user_id = r.id and s.event_snapshot is not null
    join public.catalog_records c on c.id = s.catalog_record_id
    where public.notification_enabled(r.notification_channels, r.notification_categories, 'event_changes', 'email')
      and s.status not in ('completed', 'attended')
      and (
        not c.published
        or (s.event_snapshot ->> 'event_start')::timestamptz is distinct from c.event_start
        or (s.event_snapshot ->> 'event_end')::timestamptz is distinct from c.event_end
        or (s.event_snapshot ->> 'location') is distinct from c.location
      )
      and (c.event_end is null or c.event_end >= p_run_date::timestamptz)
  ),
  claimed as (
    insert into public.email_message_deliveries (user_id, category, dedupe_key, scheduled_for)
    select ca.user_id, ca.category, ca.dedupe_key, p_run_date
    from candidates ca
    order by ca.user_id, ca.category, ca.item_date nulls last, ca.item_title
    limit greatest(1, least(coalesce(p_limit, 200), 1000))
    on conflict (user_id, category, dedupe_key)
    do update set
      status = 'processing',
      attempt_count = public.email_message_deliveries.attempt_count + 1,
      last_error = null,
      updated_at = now()
    where (
        public.email_message_deliveries.status = 'failed'
        or (
          public.email_message_deliveries.status = 'processing'
          and public.email_message_deliveries.updated_at < now() - interval '30 minutes'
        )
      )
      and public.email_message_deliveries.attempt_count < 3
    returning id, user_id, category, dedupe_key
  )
  select cl.id, cl.user_id, ca.recipient_email, ca.recipient_name, cl.category, cl.dedupe_key,
    ca.item_title, ca.item_context, ca.item_date, ca.item_url
  from claimed cl
  join candidates ca on ca.user_id = cl.user_id and ca.category = cl.category and ca.dedupe_key = cl.dedupe_key
  order by cl.user_id, cl.category, ca.item_date nulls last, ca.item_title;
$$;

revoke all on function public.claim_email_messages(date, integer) from public, anon, authenticated;
grant execute on function public.claim_email_messages(date, integer) to service_role;

comment on table public.email_message_deliveries is
  'Server-managed ledger for overdue, daily summary, new-match and event-change emails; prevents duplicates and records failures.';
