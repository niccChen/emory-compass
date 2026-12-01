-- THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
-- A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
-- - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

-- Only @emory.edu addresses may create or switch to an account. Enforced in the database so the
-- rule holds even for clients that skip the sign-in page and call the auth API directly.
-- Email confirmation is off for this project, so this checks the domain, not ownership of the inbox.

create or replace function public.require_emory_email() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if new.email is null or lower(new.email) !~ '^[^@]+@emory\.edu$' then
    raise exception 'Only @emory.edu email addresses can use Emory Compass.'
      using errcode = 'check_violation';
  end if;
  return new;
end;
$$;

create trigger require_emory_email before insert or update of email on auth.users
  for each row execute function public.require_emory_email();
