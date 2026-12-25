-- Aangan — Canonical Supabase PostgreSQL Schema & Row Level Security
-- Target: Supabase PostgreSQL 15+ (tested against Postgres 17 conventions)
-- Security invariants:
--   * RLS enabled on every table in `public`.
--   * Policies explicitly target `TO authenticated` (never deprecated `auth.role()`).
--   * Ownership checks use `(select auth.uid()) = owner_id` for planner caching.
--   * UPDATE policies specify BOTH `USING` and `WITH CHECK`.
--   * Public elder links are NOT readable by `anon`; the backend verifies opaque
--     SHA-256 token hashes server-side and returns strictly scoped payloads.

create extension if not exists "pgcrypto";

-- ── Family Spaces / User Profiles ───────────────────────────────────────────
create table if not exists public.family_spaces (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null unique references auth.users (id) on delete cascade,
  display_name text not null check (char_length(display_name) between 1 and 120),
  family_name text not null default 'Our Aangan' check (char_length(family_name) between 1 and 120),
  preferred_language text not null default 'en-IN',
  onboarding_completed boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- ── Relatives ───────────────────────────────────────────────────────────────
create table if not exists public.relatives (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users (id) on delete cascade,
  full_name text not null check (char_length(full_name) between 1 and 120),
  nickname text check (nickname is null or char_length(nickname) <= 80),
  is_self boolean not null default false,
  gender text not null default 'unspecified' check (gender in ('female', 'male', 'non_binary', 'unspecified')),
  relationship_label text check (relationship_label is null or char_length(relationship_label) <= 100),
  relationship_override text check (relationship_override is null or char_length(relationship_override) <= 100),
  birth_date date,
  preferred_language text not null default 'hi-IN',
  phone text check (phone is null or char_length(phone) <= 40),
  email text check (email is null or char_length(email) <= 160),
  city text check (city is null or char_length(city) <= 100),
  notes text check (notes is null or char_length(notes) <= 2000),
  last_contacted_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_relatives_owner_id on public.relatives (owner_id);
create index if not exists idx_relatives_owner_self on public.relatives (owner_id, is_self) where is_self = true;

-- ── Structured Relationship Edges ───────────────────────────────────────────
-- Directed semantics for 'parent': from_relative_id IS PARENT OF to_relative_id.
-- Symmetric semantics for 'spouse' and 'sibling'.
create table if not exists public.relationships (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users (id) on delete cascade,
  from_relative_id uuid not null references public.relatives (id) on delete cascade,
  to_relative_id uuid not null references public.relatives (id) on delete cascade,
  relation_type text not null check (relation_type in ('parent', 'spouse', 'sibling')),
  label_override text check (label_override is null or char_length(label_override) <= 80),
  notes text check (notes is null or char_length(notes) <= 500),
  created_at timestamptz not null default now(),
  constraint chk_no_self_edge check (from_relative_id <> to_relative_id),
  constraint uq_relationship_edge unique (owner_id, from_relative_id, to_relative_id, relation_type)
);

create index if not exists idx_relationships_owner_id on public.relationships (owner_id);
create index if not exists idx_relationships_from on public.relationships (from_relative_id);
create index if not exists idx_relationships_to on public.relationships (to_relative_id);

-- ── Important Dates ─────────────────────────────────────────────────────────
create table if not exists public.important_dates (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users (id) on delete cascade,
  relative_id uuid not null references public.relatives (id) on delete cascade,
  title text not null check (char_length(title) between 1 and 120),
  date_value date not null,
  is_recurring_yearly boolean not null default true,
  notes text check (notes is null or char_length(notes) <= 500),
  created_at timestamptz not null default now()
);

create index if not exists idx_important_dates_owner on public.important_dates (owner_id);
create index if not exists idx_important_dates_relative on public.important_dates (relative_id);

-- ── Reminders ───────────────────────────────────────────────────────────────
create table if not exists public.reminders (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users (id) on delete cascade,
  relative_id uuid not null references public.relatives (id) on delete cascade,
  title text not null check (char_length(title) between 1 and 160),
  context_note text check (context_note is null or char_length(context_note) <= 500),
  cadence text not null default 'weekly' check (cadence in ('once', 'daily', 'weekly', 'biweekly', 'monthly', 'quarterly', 'yearly')),
  next_due_at timestamptz not null,
  last_completed_at timestamptz,
  is_paused boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_reminders_owner_due on public.reminders (owner_id, is_paused, next_due_at);
create index if not exists idx_reminders_relative on public.reminders (relative_id);

-- ── Conversation Notes ──────────────────────────────────────────────────────
create table if not exists public.conversation_notes (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users (id) on delete cascade,
  relative_id uuid not null references public.relatives (id) on delete cascade,
  content text not null check (char_length(content) between 1 and 4000),
  original_transcript text check (original_transcript is null or char_length(original_transcript) <= 4000),
  source text not null default 'typed' check (source in ('typed', 'voice')),
  language_code text not null default 'en-IN',
  voice_duration_seconds numeric(5, 2) check (voice_duration_seconds is null or (voice_duration_seconds >= 0 and voice_duration_seconds <= 30.5)),
  recording_consent_given boolean not null default false,
  transcription_provider text check (transcription_provider is null or char_length(transcription_provider) <= 60),
  created_at timestamptz not null default now()
);

create index if not exists idx_notes_owner_relative on public.conversation_notes (owner_id, relative_id, created_at desc);

-- ── Memories (Proposals & Approved Facts) ───────────────────────────────────
create table if not exists public.memories (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users (id) on delete cascade,
  relative_id uuid not null references public.relatives (id) on delete cascade,
  source_note_id uuid references public.conversation_notes (id) on delete cascade,
  content text not null check (char_length(content) between 1 and 600),
  category text not null default 'life_update' check (category in ('health', 'interest', 'milestone', 'preference', 'family', 'life_update', 'followup')),
  status text not null default 'pending' check (status in ('pending', 'approved', 'rejected')),
  is_ai_generated boolean not null default false,
  provider text not null default 'user' check (char_length(provider) <= 60),
  confidence_note text check (confidence_note is null or char_length(confidence_note) <= 240),
  reviewed_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_memories_owner_relative_status on public.memories (owner_id, relative_id, status);
create index if not exists idx_memories_source_note on public.memories (source_note_id);

-- ── Relationship / Timeline Events ──────────────────────────────────────────
create table if not exists public.timeline_events (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users (id) on delete cascade,
  relative_id uuid not null references public.relatives (id) on delete cascade,
  event_type text not null check (event_type in ('relationship_updated', 'contacted', 'note_added', 'memory_approved', 'elder_replied')),
  summary text not null check (char_length(summary) between 1 and 400),
  reference_id uuid,
  created_at timestamptz not null default now()
);

create index if not exists idx_timeline_owner_relative on public.timeline_events (owner_id, relative_id, created_at desc);

-- ── Scoped Expiring Elder Links ─────────────────────────────────────────────
create table if not exists public.elder_links (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users (id) on delete cascade,
  relative_id uuid not null references public.relatives (id) on delete cascade,
  token_hash text not null unique,
  display_message text not null check (char_length(display_message) between 1 and 800),
  language_code text not null default 'hi-IN',
  sender_display_name text not null check (char_length(sender_display_name) between 1 and 120),
  expires_at timestamptz not null,
  revoked_at timestamptz,
  last_accessed_at timestamptz,
  created_at timestamptz not null default now()
);

create index if not exists idx_elder_links_owner on public.elder_links (owner_id, relative_id);

create table if not exists public.elder_responses (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users (id) on delete cascade,
  elder_link_id uuid not null references public.elder_links (id) on delete cascade,
  relative_id uuid not null references public.relatives (id) on delete cascade,
  response_type text not null default 'message' check (response_type in ('doing_well', 'call_me', 'thinking_of_you', 'message')),
  message text check (message is null or char_length(message) <= 600),
  created_at timestamptz not null default now()
);

create index if not exists idx_elder_responses_link on public.elder_responses (elder_link_id, created_at desc);

-- ── Enable Row Level Security on ALL tables ─────────────────────────────────
alter table public.family_spaces enable row level security;
alter table public.relatives enable row level security;
alter table public.relationships enable row level security;
alter table public.important_dates enable row level security;
alter table public.reminders enable row level security;
alter table public.conversation_notes enable row level security;
alter table public.memories enable row level security;
alter table public.timeline_events enable row level security;
alter table public.elder_links enable row level security;
alter table public.elder_responses enable row level security;

-- ── RLS Policies (Strict owner isolation for authenticated users) ───────────
create policy "family_spaces_select_own" on public.family_spaces
  for select to authenticated using ((select auth.uid()) = owner_id);
create policy "family_spaces_insert_own" on public.family_spaces
  for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "family_spaces_update_own" on public.family_spaces
  for update to authenticated using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
create policy "family_spaces_delete_own" on public.family_spaces
  for delete to authenticated using ((select auth.uid()) = owner_id);

create policy "relatives_select_own" on public.relatives
  for select to authenticated using ((select auth.uid()) = owner_id);
create policy "relatives_insert_own" on public.relatives
  for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "relatives_update_own" on public.relatives
  for update to authenticated using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
create policy "relatives_delete_own" on public.relatives
  for delete to authenticated using ((select auth.uid()) = owner_id);

create policy "relationships_select_own" on public.relationships
  for select to authenticated using ((select auth.uid()) = owner_id);
create policy "relationships_insert_own" on public.relationships
  for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "relationships_update_own" on public.relationships
  for update to authenticated using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
create policy "relationships_delete_own" on public.relationships
  for delete to authenticated using ((select auth.uid()) = owner_id);

create policy "important_dates_select_own" on public.important_dates
  for select to authenticated using ((select auth.uid()) = owner_id);
create policy "important_dates_insert_own" on public.important_dates
  for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "important_dates_update_own" on public.important_dates
  for update to authenticated using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
create policy "important_dates_delete_own" on public.important_dates
  for delete to authenticated using ((select auth.uid()) = owner_id);

create policy "reminders_select_own" on public.reminders
  for select to authenticated using ((select auth.uid()) = owner_id);
create policy "reminders_insert_own" on public.reminders
  for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "reminders_update_own" on public.reminders
  for update to authenticated using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
create policy "reminders_delete_own" on public.reminders
  for delete to authenticated using ((select auth.uid()) = owner_id);

create policy "conversation_notes_select_own" on public.conversation_notes
  for select to authenticated using ((select auth.uid()) = owner_id);
create policy "conversation_notes_insert_own" on public.conversation_notes
  for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "conversation_notes_update_own" on public.conversation_notes
  for update to authenticated using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
create policy "conversation_notes_delete_own" on public.conversation_notes
  for delete to authenticated using ((select auth.uid()) = owner_id);

create policy "memories_select_own" on public.memories
  for select to authenticated using ((select auth.uid()) = owner_id);
create policy "memories_insert_own" on public.memories
  for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "memories_update_own" on public.memories
  for update to authenticated using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
create policy "memories_delete_own" on public.memories
  for delete to authenticated using ((select auth.uid()) = owner_id);

create policy "timeline_events_select_own" on public.timeline_events
  for select to authenticated using ((select auth.uid()) = owner_id);
create policy "timeline_events_insert_own" on public.timeline_events
  for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "timeline_events_delete_own" on public.timeline_events
  for delete to authenticated using ((select auth.uid()) = owner_id);

create policy "elder_links_select_own" on public.elder_links
  for select to authenticated using ((select auth.uid()) = owner_id);
create policy "elder_links_insert_own" on public.elder_links
  for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "elder_links_update_own" on public.elder_links
  for update to authenticated using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
create policy "elder_links_delete_own" on public.elder_links
  for delete to authenticated using ((select auth.uid()) = owner_id);

create policy "elder_responses_select_own" on public.elder_responses
  for select to authenticated using ((select auth.uid()) = owner_id);
create policy "elder_responses_insert_own" on public.elder_responses
  for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "elder_responses_delete_own" on public.elder_responses
  for delete to authenticated using ((select auth.uid()) = owner_id);

-- Explicit deny-by-default for anon on all private tables (no anon grants)
revoke all on public.family_spaces, public.relatives, public.relationships,
  public.important_dates, public.reminders, public.conversation_notes,
  public.memories, public.timeline_events, public.elder_links,
  public.elder_responses from anon;
