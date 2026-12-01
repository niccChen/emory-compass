-- THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
-- A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
-- - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

-- Dedicated link checker: no catalog or user-data access and no human-review writes.
do $$ begin
  if not exists (select 1 from pg_roles where rolname = 'compass_link_checker') then
    create role compass_link_checker nologin noinherit nosuperuser nocreatedb nocreaterole noreplication nobypassrls;
  end if;
end $$;
grant usage on schema public to compass_link_checker;
grant select (id, name, url, layer, status, recheck_interval_days,
    last_link_checked_at, link_checked_url, link_status, link_http_status,
    link_final_url, link_error) on public.sources to compass_link_checker;
grant update (last_link_checked_at, link_checked_url, link_status,
    link_http_status, link_final_url, link_error) on public.sources to compass_link_checker;
create policy "Link checker reads active entry points" on public.sources
  as restrictive for select to compass_link_checker
  using (layer = 'entry_point' and status <> 'retired');
create policy "Link checker updates active entry points" on public.sources
  for update to compass_link_checker
  using (layer = 'entry_point' and status <> 'retired')
  with check (layer = 'entry_point' and status <> 'retired');
-- Login/password is provisioned separately; never store passwords in migrations.
