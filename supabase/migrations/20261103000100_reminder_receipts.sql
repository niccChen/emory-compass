-- THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
-- A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
-- - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

-- Records only that a student dismissed a specific reminder occurrence.
create table public.reminder_receipts (
  user_id uuid not null references auth.users(id) on delete cascade,
  deadline_kind text not null check (deadline_kind in ('task', 'opportunity')),
  deadline_id text not null,
  deadline_date date not null,
  reminder_date date not null,
  read_at timestamptz not null default now(),
  primary key (user_id, deadline_kind, deadline_id, deadline_date, reminder_date)
);

create index reminder_receipts_user_date_idx on public.reminder_receipts (user_id, reminder_date);
alter table public.reminder_receipts enable row level security;
create policy "Users manage own reminder receipts" on public.reminder_receipts for all
  using (auth.uid() = user_id) with check (auth.uid() = user_id);
