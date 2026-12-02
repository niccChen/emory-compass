-- THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
-- A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
-- - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

-- Private conversation snapshots; archived conversations can be restored.
create table if not exists public.conversations (
  id uuid primary key,
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null check (char_length(title) between 1 and 120),
  snapshot jsonb not null check (jsonb_typeof(snapshot) = 'object' and octet_length(snapshot::text) <= 2000000),
  archived boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists conversations_user_updated_idx on public.conversations(user_id, updated_at desc);
alter table public.conversations enable row level security;
drop policy if exists "Users manage own conversations" on public.conversations;
create policy "Users manage own conversations" on public.conversations for all
  using (auth.uid() = user_id) with check (auth.uid() = user_id);
drop trigger if exists conversations_updated_at on public.conversations;
create trigger conversations_updated_at before update on public.conversations
  for each row execute function public.set_updated_at();
grant select, insert, update, delete on public.conversations to authenticated;
