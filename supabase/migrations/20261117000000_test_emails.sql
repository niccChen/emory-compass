-- THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
-- A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
-- - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

-- "Send me a test email" in My profile · Message center.
--
-- A signed-in student can email themselves one sample of what Compass emails look like.
-- The send-test-email Edge Function verifies the student's sign-in token, reads the
-- recipient from that verified account (never from the request), and claims a send here
-- first, so each student gets at most one test email per 10 minutes and 5 per day.

create table if not exists public.email_test_sends (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  status text not null default 'processing' check (status in ('processing', 'sent', 'failed')),
  provider_message_id text,
  last_error text,
  created_at timestamptz not null default now()
);

create index if not exists email_test_sends_user_idx on public.email_test_sends (user_id, created_at desc);

alter table public.email_test_sends enable row level security;

drop policy if exists "Users view own test email sends" on public.email_test_sends;
create policy "Users view own test email sends"
  on public.email_test_sends for select
  using (auth.uid() = user_id);

revoke all on public.email_test_sends from anon, authenticated;
grant select on public.email_test_sends to authenticated;

-- Returns the new send id, or null with the seconds to wait when the student is over the limit.
create or replace function public.claim_test_email(p_user_id uuid)
returns table (send_id uuid, wait_seconds integer)
language plpgsql
security definer
set search_path = public
as $$
declare
  v_last timestamptz;
  v_today integer;
begin
  if p_user_id is null then
    raise exception 'user required';
  end if;
  -- Serialize claims per student so two quick clicks cannot both pass the check.
  perform pg_advisory_xact_lock(hashtextextended('email_test_sends:' || p_user_id::text, 0));

  select max(created_at) into v_last
    from public.email_test_sends
    where user_id = p_user_id and status <> 'failed';
  select count(*) into v_today
    from public.email_test_sends
    where user_id = p_user_id and created_at > now() - interval '24 hours';

  if v_last is not null and v_last > now() - interval '10 minutes' then
    return query select null::uuid, ceil(extract(epoch from (v_last + interval '10 minutes' - now())))::integer;
    return;
  end if;
  if v_today >= 5 then
    return query select null::uuid, ceil(extract(epoch from (
      (select min(created_at) from (select created_at from public.email_test_sends
         where user_id = p_user_id and created_at > now() - interval '24 hours'
         order by created_at desc limit 5) recent) + interval '24 hours' - now())))::integer;
    return;
  end if;

  return query
    with inserted as (
      insert into public.email_test_sends (user_id) values (p_user_id) returning id
    )
    select inserted.id, 0 from inserted;
end;
$$;

revoke all on function public.claim_test_email(uuid) from public, anon, authenticated;
grant execute on function public.claim_test_email(uuid) to service_role;

comment on table public.email_test_sends is
  'One row per "Send me a test email" click; limits each student to one per 10 minutes and 5 per day.';
