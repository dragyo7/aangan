-- Private, revocable RFC 5545 calendar subscription feeds (token-hashed, one per owner).
-- Zero private notes, memories, or phone numbers are ever exposed in the feed output.

create table if not exists public.calendar_feeds (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null unique references auth.users (id) on delete cascade,
  token_hash text not null unique,
  revoked_at timestamptz,
  last_accessed_at timestamptz,
  created_at timestamptz not null default now()
);

create index if not exists ix_calendar_feeds_token_hash on public.calendar_feeds (token_hash);

alter table public.calendar_feeds enable row level security;

create policy "calendar_feeds_owner_all"
  on public.calendar_feeds
  for all
  to authenticated
  using (auth.uid() = owner_id)
  with check (auth.uid() = owner_id);
