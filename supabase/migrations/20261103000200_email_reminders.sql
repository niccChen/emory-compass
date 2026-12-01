-- THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
-- A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
-- - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

-- Delivery ledger and claim function for scheduled deadline reminder emails.

create table public.email_reminder_deliveries (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  deadline_kind text not null check (deadline_kind in ('saved_item', 'external_opportunity', 'task')),
  deadline_id text not null,
  deadline_date date not null,
  reminder_days_before integer not null check (reminder_days_before between 1 and 365),
  scheduled_for date not null,
  status text not null default 'processing' check (status in ('processing', 'sent', 'failed')),
  attempt_count integer not null default 1 check (attempt_count between 1 and 3),
  provider_message_id text,
  last_error text,
  sent_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (user_id, deadline_kind, deadline_id, deadline_date, reminder_days_before)
);

create index email_reminder_deliveries_user_idx
  on public.email_reminder_deliveries (user_id, scheduled_for desc);

alter table public.email_reminder_deliveries enable row level security;

create policy "Users view own email reminder deliveries"
  on public.email_reminder_deliveries for select
  using (auth.uid() = user_id);

create trigger email_reminder_deliveries_updated_at
  before update on public.email_reminder_deliveries
  for each row execute function public.set_updated_at();

-- Claims due reminders before the Edge Function sends them. The unique key and
-- conditional retry make concurrent or repeated cron runs safe.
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
  with candidates as (
    select
      p.id as user_id,
      u.email as recipient_email,
      nullif(trim(p.display_name), '') as recipient_name,
      'saved_item'::text as deadline_kind,
      s.id::text as deadline_id,
      c.title as item_title,
      c.organization as item_context,
      s.personal_deadline as deadline_date,
      lead.days_before as reminder_days_before
    from public.profiles p
    join auth.users u on u.id = p.id
    join public.saved_items s on s.user_id = p.id
    join public.catalog_records c on c.id = s.catalog_record_id
    cross join lateral unnest(p.reminder_days_before) as lead(days_before)
    where p.notification_channels @> array['email']::text[]
      and u.email is not null
      and s.personal_deadline is not null
      and s.personal_deadline - lead.days_before = p_run_date

    union all

    select
      p.id,
      u.email,
      nullif(trim(p.display_name), ''),
      'external_opportunity'::text,
      e.id::text,
      e.title,
      coalesce(nullif(trim(e.organization), ''), 'External opportunity'),
      e.deadline,
      lead.days_before
    from public.profiles p
    join auth.users u on u.id = p.id
    join public.external_opportunities e on e.user_id = p.id
    cross join lateral unnest(p.reminder_days_before) as lead(days_before)
    where p.notification_channels @> array['email']::text[]
      and u.email is not null
      and e.deadline is not null
      and e.deadline - lead.days_before = p_run_date

    union all

    select
      p.id,
      u.email,
      nullif(trim(p.display_name), ''),
      'task'::text,
      t.id::text,
      t.title,
      coalesce(c.title, e.title, 'My Space task'),
      t.due_date,
      lead.days_before
    from public.profiles p
    join auth.users u on u.id = p.id
    join public.tasks t on t.user_id = p.id
    left join public.saved_items s on s.id = t.saved_item_id
    left join public.catalog_records c on c.id = s.catalog_record_id
    left join public.external_opportunities e on e.id = t.external_opportunity_id
    cross join lateral unnest(p.reminder_days_before) as lead(days_before)
    where p.notification_channels @> array['email']::text[]
      and u.email is not null
      and not t.completed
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

comment on table public.email_reminder_deliveries is
  'Server-managed delivery ledger for deadline reminder emails; prevents duplicate sends and records failures.';
