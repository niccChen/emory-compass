-- THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
-- A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
-- - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

-- One-click unsubscribe from Compass emails, without signing in.
--
-- Every email carries a signed link for its own category. The unsubscribe Edge Function
-- checks the signature, then calls this function with the service role. It either turns
-- off one category's email switch in My profile · Message center, or turns email off
-- entirely by removing 'email' from notification_channels (My Space switches stay as they are).

create table if not exists public.email_unsubscribes (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  scope text not null check (scope in ('category', 'all')),
  category text,
  source text not null default 'link' check (source in ('link', 'one_click')),
  created_at timestamptz not null default now()
);

create index if not exists email_unsubscribes_user_idx on public.email_unsubscribes (user_id, created_at desc);

alter table public.email_unsubscribes enable row level security;

drop policy if exists "Users view own unsubscribes" on public.email_unsubscribes;
create policy "Users view own unsubscribes"
  on public.email_unsubscribes for select
  using (auth.uid() = user_id);

revoke all on public.email_unsubscribes from anon, authenticated;
grant select on public.email_unsubscribes to authenticated;

-- Returns true when the student's profile was found and updated.
create or replace function public.unsubscribe_email(p_user_id uuid, p_category text, p_source text default 'link')
returns boolean
language plpgsql
security definer
set search_path = public
as $$
declare
  v_found boolean;
begin
  if p_category = 'all' then
    update public.profiles
      set notification_channels = array_remove(notification_channels, 'email')
      where id = p_user_id;
  elsif p_category in ('deadline_reminders', 'overdue_alerts', 'daily_summary', 'new_matches', 'event_changes') then
    update public.profiles
      set notification_categories = jsonb_set(
        coalesce(notification_categories, '{}'::jsonb)
          || jsonb_build_object(p_category, coalesce(notification_categories -> p_category, '{}'::jsonb)),
        array[p_category, 'email'], 'false'::jsonb)
      where id = p_user_id;
  else
    raise exception 'unknown email category: %', p_category;
  end if;
  v_found := found;
  if v_found then
    insert into public.email_unsubscribes (user_id, scope, category, source)
      values (p_user_id, case when p_category = 'all' then 'all' else 'category' end,
              nullif(p_category, 'all'), case when p_source = 'one_click' then 'one_click' else 'link' end);
  end if;
  return v_found;
end;
$$;

revoke all on function public.unsubscribe_email(uuid, text, text) from public, anon, authenticated;
grant execute on function public.unsubscribe_email(uuid, text, text) to service_role;

comment on table public.email_unsubscribes is
  'One row per unsubscribe from an email link or a mail app''s one-click Unsubscribe button.';
