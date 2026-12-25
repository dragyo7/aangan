# Aangan — Canonical MVP Requirements Specification

## Core Product Loop
1. Remind the user to reconnect with a relative (deterministic due dates, no background worker required).
2. Show a contextual preparation card clearly separating verified facts from AI suggestions.
3. User calls the relative outside the app.
4. User records a short typed or <=30s voice note (with explicit recording consent).
5. Backend AI adapter proposes structured memories linked to the source note.
6. User reviews, edits, approves, or rejects each proposal.
7. Approved memories appear in the profile, future preparation cards, and chronological timeline with source references.

## Functional Domains
- **Auth & Onboarding:** Sign up, sign in, sign out, session persistence, private family space creation, short onboarding.
- **Relatives:** CRUD with name, relationship label/override, optional birth date, preferred language, gender (optional, for accurate kinship terminology), contact info, notes. Full dependent data cascade deletion.
- **Deterministic Kinship Engine:** Parent-child, spouse/partner, sibling, grandparents/grandchildren, aunts/uncles, nieces/nephews, cousins, multi-generation paths, Indian (paternal/maternal) & English terms, graceful ambiguity handling, user overrides. Zero LLM involvement.
- **Family Tree:** Interactive 2D React Flow graph (zoom, pan, select, add relationship edges, mobile usable, empty state).
- **Dashboard:** Due/upcoming reminders, not-recently-contacted relatives, recent interactions, important dates, quick actions. No guilt/streak metrics.
- **Reminders:** Recurring (`daily`, `weekly`, `biweekly`, `monthly`, `quarterly`, `yearly`) and one-time reminders, pause/resume, mark contacted/remembered, contextual note.
- **Conversation Notes & Voice:** Typed notes + explicit-consent <=30s voice recording, Sarvam `saaras:v4` transcription, editable transcript before saving, source tracking (`typed` | `voice`).
- **Memory Extraction & Approval:** Strict JSON schema (`sarvam-105b`), linked to `source_note_id`, states `pending` | `approved` | `rejected`, editable text before/after approval. Only `approved` memories enter persistent profile & preparation cards.
- **Timeline:** Chronological view of notes, approved memories (with inspectable source note), important dates, relationship updates, and elder replies.
- **Elder-Friendly Experience:** Scoped, expiring, revocable link (`token_hash` stored server-side). High contrast, large text, large touch targets, minimal navigation, `bulbul:v4-flash` TTS playback (with Web Speech fallback), simple reply submission. Zero access to private notes or family database.
- **Privacy & Safety:** RLS on all Supabase tables, private by default, server-derived `owner_id`, recording consent, explicit memory approval, cascade delete, clear privacy card.
