export type Gender = 'female' | 'male' | 'non_binary' | 'unspecified';
export type RelationType = 'parent' | 'spouse' | 'sibling';
export type ReminderCadence = 'once' | 'daily' | 'weekly' | 'biweekly' | 'monthly' | 'quarterly' | 'yearly';
export type NoteSource = 'typed' | 'voice';
export type MemoryCategory = 'health' | 'interest' | 'milestone' | 'preference' | 'family' | 'life_update' | 'followup';
export type MemoryStatus = 'pending' | 'approved' | 'rejected';
export type ElderResponseType = 'doing_well' | 'call_me' | 'thinking_of_you' | 'message';

export interface AuthConfig {
  auth_mode: string;
  supabase_url: string | null;
  supabase_anon_key: string | null;
  sarvam_configured: boolean;
  sarvam_models: Record<string, string>;
}

export interface FamilySpace {
  id: string;
  owner_id: string;
  display_name: string;
  family_name: string;
  preferred_language: string;
  onboarding_completed: boolean;
  created_at: string;
}

export interface AuthSession {
  access_token: string;
  token_type: string;
  user_id: string;
  email: string | null;
  family_space: FamilySpace;
}

export interface UserMe {
  user_id: string;
  email: string | null;
  family_space: FamilySpace;
}

export interface KinshipResult {
  from_relative_id: string;
  to_relative_id: string;
  english_label: string;
  indian_label: string | null;
  side: 'paternal' | 'maternal' | 'in_law' | 'direct' | 'extended' | 'unknown';
  confidence: 'exact' | 'partial' | 'ambiguous' | 'override' | 'unknown';
  path_steps: string[];
  path_names: string[];
  explanation: string;
  override_label: string | null;
}

export interface Relative {
  id: string;
  owner_id: string;
  full_name: string;
  nickname: string | null;
  is_self: boolean;
  gender: Gender;
  relationship_label: string | null;
  relationship_override: string | null;
  birth_date: string | null;
  preferred_language: string;
  phone: string | null;
  email: string | null;
  city: string | null;
  notes: string | null;
  last_contacted_at: string | null;
  created_at: string;
  updated_at: string;
  derived_kinship: KinshipResult | null;
  approved_memory_count: number;
  pending_memory_count: number;
  next_due_reminder_at: string | null;
}

export interface ImportantDate {
  id: string;
  relative_id: string;
  title: string;
  date_value: string;
  is_recurring_yearly: boolean;
  notes: string | null;
  days_until: number | null;
  relative_name: string | null;
}

export interface RelationshipEdge {
  id: string;
  from_relative_id: string;
  to_relative_id: string;
  relation_type: RelationType;
  label_override: string | null;
  notes: string | null;
  created_at: string;
}

export interface TreeNode {
  id: string;
  full_name: string;
  nickname: string | null;
  is_self: boolean;
  gender: Gender;
  preferred_language: string;
  city: string | null;
  display_relationship: string;
  indian_label: string | null;
  confidence: string;
  generation: number;
}

export interface TreeEdge {
  id: string;
  source: string;
  target: string;
  relation_type: RelationType;
  label: string;
}

export interface FamilyTree {
  self_relative_id: string | null;
  nodes: TreeNode[];
  edges: TreeEdge[];
}

export interface Reminder {
  id: string;
  relative_id: string;
  relative_name: string | null;
  relationship_display: string | null;
  title: string;
  context_note: string | null;
  cadence: ReminderCadence;
  next_due_at: string;
  last_completed_at: string | null;
  is_paused: boolean;
  is_due: boolean;
  is_overdue: boolean;
  created_at: string;
  updated_at: string;
}

export interface ConversationNote {
  id: string;
  relative_id: string;
  content: string;
  original_transcript: string | null;
  source: NoteSource;
  language_code: string;
  voice_duration_seconds: number | null;
  recording_consent_given: boolean;
  transcription_provider: string | null;
  created_at: string;
}

export interface MemoryItem {
  id: string;
  relative_id: string;
  source_note_id: string | null;
  content: string;
  category: MemoryCategory;
  status: MemoryStatus;
  is_ai_generated: boolean;
  provider: string;
  confidence_note: string | null;
  reviewed_at: string | null;
  created_at: string;
  updated_at: string;
  source_note_preview: string | null;
  source_note_created_at: string | null;
}

export interface ProposeMemoriesResult {
  note_id: string;
  provider: string;
  is_ai_generated: boolean;
  notice: string | null;
  proposals: MemoryItem[];
}

export interface NoteCreateResponse {
  note: ConversationNote;
  proposal_result: ProposeMemoriesResult | null;
}

export interface ConversationStarter {
  text: string;
  basis: string;
  is_ai_generated: boolean;
  provider: string;
}

export interface PrepCard {
  relative: Relative;
  kinship: KinshipResult | null;
  approved_memories: MemoryItem[];
  pending_proposals: MemoryItem[];
  important_dates: ImportantDate[];
  recent_notes: ConversationNote[];
  active_reminders: Reminder[];
  conversation_starters: ConversationStarter[];
  starters_provider: string;
  starters_ai_generated: boolean;
  ai_notice: string | null;
}

export interface TimelineItem {
  id: string;
  item_type: 'note' | 'approved_memory' | 'important_date' | 'relationship_updated' | 'contacted' | 'elder_replied';
  title: string;
  content: string;
  timestamp: string;
  source_note_id: string | null;
  source_note_content: string | null;
  badge: string | null;
  is_ai_generated: boolean;
}

export interface DashboardData {
  family_name: string;
  total_relatives: number;
  due_reminders: Reminder[];
  upcoming_reminders: Reminder[];
  reconnect_suggestions: Relative[];
  recent_notes: Array<{
    id: string;
    relative_id: string;
    relative_name: string;
    content: string;
    source: NoteSource;
    created_at: string;
  }>;
  important_dates: ImportantDate[];
  pending_memory_count: number;
  sarvam_configured: boolean;
}

export interface VoiceStatus {
  sarvam_configured: boolean;
  openai_compat_configured?: boolean;
  active_provider?: string;
  stt_model: string;
  llm_model: string;
  tts_model: string;
  translate_model: string;
  max_duration_seconds: number;
  message: string;
}

export interface TranscribeResponse {
  available: boolean;
  transcript: string | null;
  language_code: string | null;
  provider: string;
  notice: string | null;
}

export interface SynthesizeResponse {
  available: boolean;
  audio_base64: string | null;
  mime_type: string;
  provider: string;
  notice: string | null;
}

export interface ElderResponseItem {
  id: string;
  response_type: ElderResponseType;
  message: string | null;
  created_at: string;
}

export interface ElderLink {
  id: string;
  relative_id: string;
  relative_name: string | null;
  display_message: string;
  language_code: string;
  sender_display_name: string;
  expires_at: string;
  revoked_at: string | null;
  last_accessed_at: string | null;
  created_at: string;
  is_active: boolean;
  responses: ElderResponseItem[];
}

export interface ElderLinkCreated {
  link: ElderLink;
  share_token: string;
  share_url: string;
}

export interface PublicElderView {
  relative_first_name: string;
  sender_display_name: string;
  display_message: string;
  language_code: string;
  expires_at: string;
  sarvam_tts_available: boolean;
}

export interface TranslateResponse {
  available: boolean;
  translated_text: string | null;
  source_language_code: string | null;
  provider: string;
  notice: string | null;
}
