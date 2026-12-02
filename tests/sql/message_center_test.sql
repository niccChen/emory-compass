-- THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
-- A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
-- - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

-- Database tests for the message center migration.
-- Run against a disposable database that already has every migration applied:
--   tests/sql/run_sql_tests.sh   (see that script for setup)
-- Each check raises an exception on failure, so psql -v ON_ERROR_STOP=1 exits non-zero.

\set ON_ERROR_STOP 1
begin;

create or replace function pg_temp.check(ok boolean, label text) returns void language plpgsql as $$
begin
  if not coalesce(ok, false) then raise exception 'FAILED: %', label; end if;
  raise notice 'ok - %', label;
end $$;

-- Run date used throughout: Wednesday, November 11, 2026.
insert into auth.users (id, email) values
  ('00000000-0000-0000-0000-00000000000a', 'alice@emory.edu'),
  ('00000000-0000-0000-0000-00000000000b', 'ben@emory.edu'),
  ('00000000-0000-0000-0000-00000000000c', 'cara@emory.edu');

-- 1. Defaults and validation -----------------------------------------------------------
select pg_temp.check(
  (select notification_categories ? 'event_changes' from public.profiles where id = '00000000-0000-0000-0000-00000000000a'),
  'new profiles get default categories');
select pg_temp.check(public.notification_enabled(array['in_app','email'], '{}'::jsonb, 'deadline_reminders', 'email'),
  'missing category falls back to default on');
select pg_temp.check(not public.notification_enabled(array['in_app','email'], '{}'::jsonb, 'daily_summary', 'email'),
  'daily summary defaults to off');
select pg_temp.check(not public.notification_enabled(array['in_app'], '{"overdue_alerts":{"email":true}}', 'overdue_alerts', 'email'),
  'category email toggle needs the email channel');
select pg_temp.check(not public.notification_enabled('{}'::text[], '{}'::jsonb, 'overdue_alerts', 'in_app'),
  'No reminders turns every category off');
select pg_temp.check(not public.valid_notification_categories('{"sms_blast":{"email":true}}'), 'unknown category rejected');
select pg_temp.check(not public.valid_notification_categories('{"overdue_alerts":{"email":"yes"}}'), 'non-boolean rejected');
select pg_temp.check(not public.valid_notification_categories('{"daily_summary":{"in_app":true}}'), 'in-site daily summary rejected');
select pg_temp.check(not public.valid_notification_categories('[]'), 'array rejected');
select pg_temp.check(public.valid_notification_categories('{"new_matches":{"in_app":false,"email":true}}'), 'valid partial settings accepted');

do $$ begin
  begin
    update public.profiles set notification_categories = '{"bogus":{}}' where id = '00000000-0000-0000-0000-00000000000a';
    raise exception 'FAILED: constraint accepted bad categories';
  exception when check_violation then raise notice 'ok - table constraint rejects bad categories';
  end;
end $$;

-- 2. Fixtures ------------------------------------------------------------------------------
update public.profiles set display_name = 'Alice Li', major = 'Computer Science',
  notification_channels = array['in_app','email']
  where id = '00000000-0000-0000-0000-00000000000a';
update public.profiles set display_name = 'Ben Park', major = 'Biology', research_interests = array['natural language processing'],
  notification_channels = array['in_app','email'],
  notification_categories = '{"deadline_reminders":{"in_app":true,"email":false},"daily_summary":{"email":true},"new_matches":{"in_app":true,"email":true}}'
  where id = '00000000-0000-0000-0000-00000000000b';
update public.profiles set display_name = 'Cara Diaz', major = 'Computer Science', notification_channels = array['in_app']
  where id = '00000000-0000-0000-0000-00000000000c';


insert into public.catalog_records (id, record_type, title, organization, department, summary, tags, event_start, event_end,
    location, source_name, source_url, source_excerpt, last_verified_at, published, added_on) values
  ('event-old', 'career_event', 'Resume Workshop', 'Career Center', null, 'Resume help.', array['resume'],
    '2026-11-20 17:00-05', '2026-11-20 18:00-05', 'Room 101', 'Test', 'https://example.edu/a', 'Resume help.', '2026-11-01', true, null),
  ('event-new-nlp', 'academic_event', 'NLP Seminar', 'Computer Science', 'Computer Science', 'A talk on language models.',
    array['natural language processing'], '2026-11-25 16:00-05', '2026-11-25 17:00-05', 'Atwood 240', 'Test',
    'https://example.edu/b', 'A talk.', '2026-11-09', true, '2026-11-09'),
  ('event-new-past', 'academic_event', 'Past CS Talk', 'Computer Science', 'Computer Science', 'Already happened.',
    array['computer science'], '2026-11-05 16:00-05', '2026-11-05 17:00-05', 'Atwood 240', 'Test',
    'https://example.edu/c', 'Past.', '2026-11-09', true, '2026-11-09'),
  ('event-hidden', 'academic_event', 'Unpublished CS Talk', 'Computer Science', 'Computer Science', 'Draft.',
    array['computer science'], '2026-11-26 16:00-05', '2026-11-26 17:00-05', 'Atwood 240', 'Test',
    'https://example.edu/d', 'Draft.', '2026-11-09', false, '2026-11-09');

-- Saving an event captures its time and place.
insert into public.saved_items (id, user_id, catalog_record_id, personal_deadline) values
  ('10000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-00000000000a', 'event-old', '2026-11-12');
select pg_temp.check(
  (select event_snapshot ->> 'location' = 'Room 101' from public.saved_items where id = '10000000-0000-0000-0000-000000000001'),
  'saving an event records its location');

insert into public.external_opportunities (id, user_id, title, organization, external_url, deadline) values
  ('20000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-00000000000b', 'Lab Internship', 'Sample Lab',
    'https://example.org/apply', '2026-11-14');
insert into public.tasks (id, user_id, external_opportunity_id, title, due_date) values
  ('30000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-00000000000b', '20000000-0000-0000-0000-000000000001', 'Ask for a letter', '2026-11-12'),
  ('30000000-0000-0000-0000-000000000002', '00000000-0000-0000-0000-00000000000b', '20000000-0000-0000-0000-000000000001', 'Missed task', '2026-11-10');
insert into public.tasks (id, user_id, saved_item_id, title, due_date) values
  ('30000000-0000-0000-0000-000000000003', '00000000-0000-0000-0000-00000000000a', '10000000-0000-0000-0000-000000000001', 'Print resume', '2026-11-12'),
  ('30000000-0000-0000-0000-000000000004', '00000000-0000-0000-0000-00000000000a', '10000000-0000-0000-0000-000000000001', 'Late task', '2026-11-10');
insert into public.tasks (id, user_id, saved_item_id, title, due_date, completed) values
  ('30000000-0000-0000-0000-000000000005', '00000000-0000-0000-0000-00000000000a', '10000000-0000-0000-0000-000000000001', 'Done late task', '2026-11-10', true);

-- The resume workshop moves to a new room after Alice saved it.
update public.catalog_records set location = 'Room 202' where id = 'event-old';

-- 3. Deadline reminders respect the category toggle ----------------------------------------
create temp table reminders as select * from public.claim_email_reminders('2026-11-11', 100);
select pg_temp.check((select count(*) = 2 from reminders where recipient_email = 'alice@emory.edu'),
  'Alice (defaults) gets her 1-day task and saved-item reminders');
select pg_temp.check((select count(*) = 0 from reminders where recipient_email = 'ben@emory.edu'),
  'Ben turned deadline reminder emails off');
select pg_temp.check((select count(*) = 0 from reminders where recipient_email = 'cara@emory.edu'),
  'Cara has no email channel');

-- 4. Other categories -----------------------------------------------------------------------
create temp table messages as select * from public.claim_email_messages('2026-11-11', 200);

select pg_temp.check((select count(*) = 1 from messages where category = 'overdue_alerts' and recipient_email = 'alice@emory.edu'
  and item_title = 'Late task'), 'Alice gets one overdue alert; the completed task is skipped');
select pg_temp.check((select count(*) = 1 from messages where category = 'overdue_alerts' and recipient_email = 'ben@emory.edu'),
  'Ben gets his overdue alert');
select pg_temp.check((select count(*) = 0 from messages where category = 'daily_summary' and recipient_email = 'alice@emory.edu'),
  'daily summary stays off by default');
select pg_temp.check((select count(*) = 3 from messages where category = 'daily_summary' and recipient_email = 'ben@emory.edu'),
  'Ben''s summary lists his overdue task, upcoming task and deadline');
select pg_temp.check((select array_agg(dedupe_key order by dedupe_key) = array['record:event-new-nlp'] from messages
  where category = 'new_matches' and recipient_email = 'ben@emory.edu'),
  'Ben matches the new NLP seminar by interest; past and unpublished records are skipped');
select pg_temp.check((select count(*) = 0 from messages where category = 'new_matches' and recipient_email = 'alice@emory.edu'),
  'new-match emails are off by default');
select pg_temp.check((select count(*) = 1 from messages where category = 'event_changes' and recipient_email = 'alice@emory.edu'
  and item_context like '%Room 202%'), 'Alice hears that her saved workshop moved');
select pg_temp.check((select count(*) = 0 from messages where recipient_email = 'cara@emory.edu'), 'Cara gets no email at all');

-- 5. Repeated runs never resend; failures retry at most three times --------------------------
select pg_temp.check((select count(*) = 0 from public.claim_email_messages('2026-11-11', 200)), 'second run claims nothing');
select pg_temp.check((select count(*) = 0 from public.claim_email_reminders('2026-11-11', 100)), 'second reminder run claims nothing');

update public.email_message_deliveries set status = 'failed' where category = 'event_changes';
select pg_temp.check((select count(*) = 1 from public.claim_email_messages('2026-11-11', 200)), 'a failed send is claimed again');
update public.email_message_deliveries set status = 'failed' where category = 'event_changes';
select pg_temp.check((select count(*) = 1 from public.claim_email_messages('2026-11-11', 200)), 'third attempt allowed');
update public.email_message_deliveries set status = 'failed' where category = 'event_changes';
select pg_temp.check((select count(*) = 0 from public.claim_email_messages('2026-11-11', 200)), 'no fourth attempt');

-- Acknowledging the change in My Space resets the snapshot, so the next change is a new alert.
update public.saved_items set event_snapshot = public.event_snapshot_of(catalog_record_id)
  where id = '10000000-0000-0000-0000-000000000001';
select pg_temp.check((select count(*) = 0 from public.claim_email_messages('2026-11-12', 200) where category = 'event_changes'),
  'acknowledged change is not reported again');

-- 6. Row-level security ---------------------------------------------------------------------
set local role authenticated;
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000a', true);
select pg_temp.check((select count(*) > 0 and bool_and(user_id = '00000000-0000-0000-0000-00000000000a')
  from public.email_message_deliveries), 'students only see their own delivery rows');
do $$ begin
  begin
    perform public.claim_email_messages('2026-11-11', 10);
    raise exception 'FAILED: students can run the claim function';
  exception when insufficient_privilege then raise notice 'ok - students cannot run the claim function';
  end;
end $$;
reset role;

rollback;
\echo 'message center SQL tests passed'
