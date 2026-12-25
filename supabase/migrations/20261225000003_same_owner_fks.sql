-- A row may only reference relatives, notes and elder links that belong to the same owner.
-- RLS checks owner_id on the row itself; these keys also cover the rows it points to.

alter table public.relatives add constraint uq_relatives_id_owner unique (id, owner_id);
alter table public.conversation_notes add constraint uq_notes_id_owner unique (id, owner_id);
alter table public.elder_links add constraint uq_elder_links_id_owner unique (id, owner_id);

alter table public.relationships
  add constraint fk_relationships_from_owner foreign key (from_relative_id, owner_id) references public.relatives (id, owner_id) on delete cascade,
  add constraint fk_relationships_to_owner foreign key (to_relative_id, owner_id) references public.relatives (id, owner_id) on delete cascade;
alter table public.important_dates
  add constraint fk_dates_relative_owner foreign key (relative_id, owner_id) references public.relatives (id, owner_id) on delete cascade;
alter table public.reminders
  add constraint fk_reminders_relative_owner foreign key (relative_id, owner_id) references public.relatives (id, owner_id) on delete cascade;
alter table public.conversation_notes
  add constraint fk_notes_relative_owner foreign key (relative_id, owner_id) references public.relatives (id, owner_id) on delete cascade;
alter table public.memories
  add constraint fk_memories_relative_owner foreign key (relative_id, owner_id) references public.relatives (id, owner_id) on delete cascade,
  add constraint fk_memories_note_owner foreign key (source_note_id, owner_id) references public.conversation_notes (id, owner_id) on delete cascade;
alter table public.timeline_events
  add constraint fk_timeline_relative_owner foreign key (relative_id, owner_id) references public.relatives (id, owner_id) on delete cascade;
alter table public.elder_links
  add constraint fk_elder_links_relative_owner foreign key (relative_id, owner_id) references public.relatives (id, owner_id) on delete cascade;
alter table public.elder_responses
  add constraint fk_elder_responses_relative_owner foreign key (relative_id, owner_id) references public.relatives (id, owner_id) on delete cascade,
  add constraint fk_elder_responses_link_owner foreign key (elder_link_id, owner_id) references public.elder_links (id, owner_id) on delete cascade;
