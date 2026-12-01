-- THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
-- A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
-- - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

-- Database tests for the "Send me a test email" limits (20261117000000_test_emails.sql).
-- Run with tests/sql/run_sql_tests.sh against a disposable database.

\set ON_ERROR_STOP 1
begin;

create or replace function pg_temp.check(ok boolean, label text) returns void language plpgsql as $$
begin
  if not coalesce(ok, false) then raise exception 'FAILED: %', label; end if;
  raise notice 'ok - %', label;
end $$;

insert into auth.users (id, email) values
  ('00000000-0000-0000-0000-0000000000d1', 'dana@emory.edu'),
  ('00000000-0000-0000-0000-0000000000e2', 'eli@emory.edu');

create temp table first_claim as select * from public.claim_test_email('00000000-0000-0000-0000-0000000000d1');
select pg_temp.check((select send_id is not null and wait_seconds = 0 from first_claim), 'first test email is allowed');
select pg_temp.check((select send_id is null and wait_seconds between 590 and 600
  from public.claim_test_email('00000000-0000-0000-0000-0000000000d1')), 'a second one within 10 minutes is refused with a wait time');
select pg_temp.check((select send_id is not null from public.claim_test_email('00000000-0000-0000-0000-0000000000e2')),
  'one student''s limit does not block another student');

-- A failed send does not use up the 10-minute window.
update public.email_test_sends set status = 'failed' where id = (select send_id from first_claim);
select pg_temp.check((select send_id is not null from public.claim_test_email('00000000-0000-0000-0000-0000000000d1')),
  'after a failed send the student can try again');

-- At most 5 per day, even when spaced out.
update public.email_test_sends set created_at = now() - interval '1 hour' where user_id = '00000000-0000-0000-0000-0000000000d1';
insert into public.email_test_sends (user_id, status, created_at)
  select '00000000-0000-0000-0000-0000000000d1', 'sent', now() - (n || ' hours')::interval from generate_series(2, 4) n;
select pg_temp.check((select count(*) = 5 from public.email_test_sends where user_id = '00000000-0000-0000-0000-0000000000d1'), 'five sends today');
select pg_temp.check((select send_id is null and wait_seconds > 3600
  from public.claim_test_email('00000000-0000-0000-0000-0000000000d1')), 'a sixth send in 24 hours is refused');
update public.email_test_sends set created_at = created_at - interval '1 day' where user_id = '00000000-0000-0000-0000-0000000000d1';
select pg_temp.check((select send_id is not null from public.claim_test_email('00000000-0000-0000-0000-0000000000d1')),
  'the daily limit resets after 24 hours');

do $$ begin
  begin
    perform public.claim_test_email(null);
    raise exception 'FAILED: null user accepted';
  exception when raise_exception then
    if sqlerrm like 'FAILED%' then raise; end if;
    raise notice 'ok - a user is required';
  end;
end $$;

-- Students see only their own rows and cannot claim, insert or change sends themselves.
set local role authenticated;
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-0000000000e2', true);
select pg_temp.check((select count(*) = 1 and bool_and(user_id = '00000000-0000-0000-0000-0000000000e2') from public.email_test_sends),
  'students only see their own test sends');
do $$ begin
  begin
    perform public.claim_test_email('00000000-0000-0000-0000-0000000000e2');
    raise exception 'FAILED: students can run the claim function';
  exception when insufficient_privilege then raise notice 'ok - students cannot run the claim function';
  end;
  begin
    insert into public.email_test_sends (user_id) values ('00000000-0000-0000-0000-0000000000e2');
    raise exception 'FAILED: students can insert sends';
  exception when insufficient_privilege then raise notice 'ok - students cannot insert sends';
  end;
end $$;
reset role;

rollback;
\echo 'test email SQL tests passed'
