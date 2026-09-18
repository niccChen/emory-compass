create extension if not exists "pgcrypto";

create type public.compass_record_type as enum ('faculty', 'academic_event', 'career_event', 'career_resource');
create type public.plan_status as enum ('interested', 'preparing', 'contacted', 'applied', 'attended', 'completed');

create table public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text,
  major text,
  graduation_year integer,
  research_interests text[] not null default '{}',
  career_interests text[] not null default '{}',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.catalog_records (
  id text primary key,
  record_type public.compass_record_type not null,
  title text not null,
  organization text not null,
  department text,
  summary text not null,
  tags text[] not null default '{}',
  audience text[] not null default '{}',
  event_start timestamptz,
  event_end timestamptz,
  location text,
  source_name text not null,
  source_url text not null,
  source_excerpt text not null,
  source_passages text[] not null default '{}',
  contact_url text,
  registration_url text,
  last_verified_at date not null,
  published boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.saved_items (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  catalog_record_id text references public.catalog_records(id) on delete cascade,
  item_type text not null,
  title text not null,
  source_url text not null,
  status public.plan_status not null default 'interested',
  personal_deadline date,
  notes text not null default '',
  created_at timestamptz not null default now(),
  unique(user_id, catalog_record_id)
);

create table public.external_opportunities (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null,
  organization text,
  external_url text not null,
  deadline date,
  status public.plan_status not null default 'interested',
  notes text not null default '',
  created_at timestamptz not null default now()
);

create table public.tasks (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  saved_item_id uuid references public.saved_items(id) on delete cascade,
  external_opportunity_id uuid references public.external_opportunities(id) on delete cascade,
  title text not null,
  due_date date,
  completed boolean not null default false,
  created_at timestamptz not null default now(),
  check ((saved_item_id is not null) <> (external_opportunity_id is not null))
);

alter table public.profiles enable row level security;
alter table public.catalog_records enable row level security;
alter table public.saved_items enable row level security;
alter table public.external_opportunities enable row level security;
alter table public.tasks enable row level security;

create policy "Published catalog is public" on public.catalog_records for select using (published = true);
create policy "Users read own profile" on public.profiles for select using (auth.uid() = id);
create policy "Users update own profile" on public.profiles for all using (auth.uid() = id) with check (auth.uid() = id);
create policy "Users manage own saved items" on public.saved_items for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "Users manage own external opportunities" on public.external_opportunities for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "Users manage own tasks" on public.tasks for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
