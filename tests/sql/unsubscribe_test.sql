-- THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
-- A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
-- - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

-- Database tests for one-click unsubscribe (20261120000000_email_unsubscribe.sql).
-- Run with tests/sql/run_sql_tests.sh against a disposable database.

\set ON_ERROR_STOP 1
begin;

create or replace function pg_temp.check(ok boolean, label text) returns void language plpgsql as $$
begin
  if not coalesce(ok, false) then raise exception 'FAILED: %', label; end if;
  raise notice 'ok - %', label;
end $$;

insert into auth.users (id, email) values
  ('00000000-0000-0000-0000-0000000000f1', 'fay@emory.edu'),
  ('00000000-0000-0000-0000-0000000000f2', 'gus@emory.edu');
update public.profiles set notification_channels = array['in_app', 'email'],
  notification_categories = '{"overdue_alerts": {"in_app": true, "email": true}}'::jsonb
  where id in ('00000000-0000-0000-0000-0000000000f1', '00000000-0000-0000-0000-0000000000f2');

select pg_temp.check(public.unsubscribe_email('00000000-0000-0000-0000-0000000000f1', 'overdue_alerts'),
  'unsubscribing from one category returns true');
select pg_temp.check((select notification_categories -> 'overdue_alerts' = '{"in_app": true, "email": false}'::jsonb
  from public.profiles where id = '00000000-0000-0000-0000-0000000000f1'),
  'only the email switch of that category turns off; My Space switch stays on');
select pg_temp.check((select 'email' = any(notification_channels) from public.profiles where id = '00000000-0000-0000-0000-0000000000f1'),
  'other email categories keep working');
select pg_temp.check(not public.notification_enabled(p.notification_channels, p.notification_categories, 'overdue_alerts', 'email')
  and public.notification_enabled(p.notification_channels, p.notification_categories, 'deadline_reminders', 'email'),
  'the daily email run skips the unsubscribed category only')
  from public.profiles p where id = '00000000-0000-0000-0000-0000000000f1';

select pg_temp.check(public.unsubscribe_email('00000000-0000-0000-0000-0000000000f1', 'daily_summary'),
  'a category missing from the saved settings can be turned off');
select pg_temp.check((select notification_categories -> 'daily_summary' ->> 'email' = 'false'
  from public.profiles where id = '00000000-0000-0000-0000-0000000000f1'), 'missing category is saved as off');

select pg_temp.check(public.unsubscribe_email('00000000-0000-0000-0000-0000000000f2', 'all', 'one_click'), 'turning off all email returns true');
select pg_temp.check((select notification_channels = array['in_app'] from public.profiles where id = '00000000-0000-0000-0000-0000000000f2'),
  'all email off keeps in-site reminders');
select pg_temp.check((select scope = 'all' and source = 'one_click' from public.email_unsubscribes
  where user_id = '00000000-0000-0000-0000-0000000000f2'), 'the unsubscribe is logged with its source');
select pg_temp.check(public.unsubscribe_email('00000000-0000-0000-0000-0000000000f2', 'all'), 'unsubscribing twice is harmless');

select pg_temp.check(not public.unsubscribe_email('00000000-0000-0000-0000-0000000000ff', 'all'), 'an unknown student changes nothing');

do $$ begin
  perform public.unsubscribe_email('00000000-0000-0000-0000-0000000000f1', 'marketing');
  raise exception 'FAILED: unknown category was accepted';
exception when others then
  if sqlerrm like 'FAILED%' then raise; end if;
  raise notice 'ok - an unknown category is rejected';
end $$;

select pg_temp.check(not has_function_privilege('anon', 'public.unsubscribe_email(uuid, text, text)', 'execute')
  and not has_function_privilege('authenticated', 'public.unsubscribe_email(uuid, text, text)', 'execute'),
  'only the service role can call unsubscribe_email');

rollback;
