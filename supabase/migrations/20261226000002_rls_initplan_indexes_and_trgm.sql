-- Performance & search readiness migration:
-- 1. Fix auth_rls_initplan WARN on public.calendar_feeds by wrapping auth.uid() in (select ...).
-- 2. Enable pg_trgm extension for typo-tolerant multilingual memory & name search.
-- 3. Add covering composite indexes for the 11 same-owner foreign keys reported by Supabase Advisor.

drop policy if exists "calendar_feeds_owner_all" on public.calendar_feeds;

create policy "calendar_feeds_owner_all"
  on public.calendar_feeds
  for all
  to authenticated
  using ((select auth.uid()) = owner_id)
  with check ((select auth.uid()) = owner_id);

create schema if not exists extensions;
create extension if not exists pg_trgm with schema extensions;

create index if not exists ix_notes_relative_owner on public.conversation_notes (relative_id, owner_id);
create index if not exists ix_elder_links_relative_owner on public.elder_links (relative_id, owner_id);
create index if not exists ix_elder_responses_link_owner on public.elder_responses (elder_link_id, owner_id);
create index if not exists ix_elder_responses_relative_owner on public.elder_responses (relative_id, owner_id);
create index if not exists ix_dates_relative_owner on public.important_dates (relative_id, owner_id);
create index if not exists ix_memories_note_owner on public.memories (source_note_id, owner_id);
create index if not exists ix_memories_relative_owner on public.memories (relative_id, owner_id);
create index if not exists ix_relationships_from_owner on public.relationships (from_relative_id, owner_id);
create index if not exists ix_relationships_to_owner on public.relationships (to_relative_id, owner_id);
create index if not exists ix_reminders_relative_owner on public.reminders (relative_id, owner_id);
create index if not exists ix_timeline_relative_owner on public.timeline_events (relative_id, owner_id);
