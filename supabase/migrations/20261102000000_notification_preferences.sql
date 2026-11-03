-- Students choose how deadline reminders reach them. An empty array turns reminders off.
alter table public.profiles
  add column if not exists notification_channels text[] not null default array['in_app']::text[];

alter table public.profiles
  drop constraint if exists profiles_notification_channels_check;

alter table public.profiles
  add constraint profiles_notification_channels_check check (
    notification_channels <@ array['in_app', 'email']::text[]
  );

comment on column public.profiles.notification_channels is
  'User-selected deadline reminder channels. Allowed values: in_app and email; empty disables reminders.';
