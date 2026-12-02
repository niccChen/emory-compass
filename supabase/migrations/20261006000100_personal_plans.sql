-- THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
-- A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
-- - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

-- Signed-in students' profiles and plans. Every row belongs to one auth user and is private to them.

create type public.plan_status as enum ('interested', 'preparing', 'contacted', 'applied', 'attended', 'completed');

create table public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text,
  major text,
  graduation_year integer check (graduation_year between 2000 and 2100),
  research_interests text[] not null default '{}',
  career_interests text[] not null default '{}',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.saved_items (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  catalog_record_id text not null references public.catalog_records(id) on delete cascade,
  status public.plan_status not null default 'interested',
  personal_deadline date,
  notes text not null default '',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  -- catalog_record_id is required, so this really prevents saving the same record twice.
  unique (user_id, catalog_record_id)
);
create index saved_items_user_idx on public.saved_items (user_id);

-- Links a student found elsewhere (e.g. Handshake); never scraped, always user-entered.
create table public.external_opportunities (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null,
  organization text,
  external_url text not null check (external_url ~ '^https?://'),
  deadline date,
  status public.plan_status not null default 'interested',
  notes text not null default '',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index external_opportunities_user_idx on public.external_opportunities (user_id);

create table public.tasks (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  saved_item_id uuid references public.saved_items(id) on delete cascade,
  external_opportunity_id uuid references public.external_opportunities(id) on delete cascade,
  title text not null,
  due_date date,
  completed boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check ((saved_item_id is not null) <> (external_opportunity_id is not null))
);
create index tasks_user_idx on public.tasks (user_id);

-- A task may only hang off the same user's saved item or external opportunity.
create or replace function public.check_task_owner() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if new.saved_item_id is not null and not exists (
       select 1 from public.saved_items s where s.id = new.saved_item_id and s.user_id = new.user_id) then
    raise exception 'saved item does not belong to this user';
  end if;
  if new.external_opportunity_id is not null and not exists (
       select 1 from public.external_opportunities e where e.id = new.external_opportunity_id and e.user_id = new.user_id) then
    raise exception 'external opportunity does not belong to this user';
  end if;
  return new;
end;
$$;
create trigger tasks_owner before insert or update on public.tasks
  for each row execute function public.check_task_owner();

create trigger profiles_updated_at before update on public.profiles
  for each row execute function public.set_updated_at();
create trigger saved_items_updated_at before update on public.saved_items
  for each row execute function public.set_updated_at();
create trigger external_opportunities_updated_at before update on public.external_opportunities
  for each row execute function public.set_updated_at();
create trigger tasks_updated_at before update on public.tasks
  for each row execute function public.set_updated_at();

-- Create an empty profile when someone signs up.
create or replace function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  insert into public.profiles (id) values (new.id) on conflict (id) do nothing;
  return new;
end;
$$;
create trigger on_auth_user_created after insert on auth.users
  for each row execute function public.handle_new_user();

alter table public.profiles enable row level security;
alter table public.saved_items enable row level security;
alter table public.external_opportunities enable row level security;
alter table public.tasks enable row level security;

create policy "Users manage own profile" on public.profiles for all
  using (auth.uid() = id) with check (auth.uid() = id);
create policy "Users manage own saved items" on public.saved_items for all
  using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "Users manage own external opportunities" on public.external_opportunities for all
  using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "Users manage own tasks" on public.tasks for all
  using (auth.uid() = user_id) with check (auth.uid() = user_id);
