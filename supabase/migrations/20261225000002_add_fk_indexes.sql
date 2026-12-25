-- Performance advisor fix: covering indexes for all foreign keys used in
-- per-relative lookups and ON DELETE CASCADE operations.

create index if not exists idx_conversation_notes_relative_id on public.conversation_notes (relative_id);
create index if not exists idx_elder_links_relative_id on public.elder_links (relative_id);
create index if not exists idx_elder_responses_owner_id on public.elder_responses (owner_id);
create index if not exists idx_elder_responses_relative_id on public.elder_responses (relative_id);
create index if not exists idx_memories_relative_id on public.memories (relative_id);
create index if not exists idx_timeline_events_relative_id on public.timeline_events (relative_id);
