alter table public.catalog_records
add column if not exists source_passages text[] not null default '{}';
