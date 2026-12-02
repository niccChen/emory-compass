-- THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
-- A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
-- - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

-- Reminder lead times are shared across the student's saved opportunities and tasks.
create or replace function public.valid_reminder_days(days integer[])
returns boolean
language sql
immutable
set search_path = ''
as $$
  select pg_catalog.cardinality(days) between 1 and 10
    and not exists (
      select 1 from pg_catalog.unnest(days) as day
      where day is null or day < 1 or day > 365
    );
$$;

alter table public.profiles
  add column if not exists reminder_days_before integer[] not null
  default array[30, 14, 7, 3, 1]::integer[];

alter table public.profiles
  drop constraint if exists profiles_reminder_days_before_check;

alter table public.profiles
  add constraint profiles_reminder_days_before_check check (
    public.valid_reminder_days(reminder_days_before)
  );

comment on column public.profiles.reminder_days_before is
  'User-selected reminder lead times in days. Defaults to 30, 14, 7, 3 and 1 days before each deadline.';
