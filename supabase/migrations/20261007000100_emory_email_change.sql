-- THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
-- A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
-- - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

-- Also block email *changes* to non-Emory addresses. Supabase stages a requested change in
-- auth.users.email_change (and emails the new address) before updating email, so the check must
-- run on email_change too; otherwise the request succeeds and a confirmation goes out first.

create or replace function public.require_emory_email() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if new.email is null or lower(new.email) !~ '^[^@]+@emory\.edu$' then
    raise exception 'Only @emory.edu email addresses can use Emory Compass.'
      using errcode = 'check_violation';
  end if;
  if coalesce(new.email_change, '') <> '' and lower(new.email_change) !~ '^[^@]+@emory\.edu$' then
    raise exception 'Only @emory.edu email addresses can use Emory Compass.'
      using errcode = 'check_violation';
  end if;
  return new;
end;
$$;

drop trigger if exists require_emory_email on auth.users;
create trigger require_emory_email before insert or update of email, email_change on auth.users
  for each row execute function public.require_emory_email();
