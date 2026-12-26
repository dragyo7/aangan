import { useEffect, useState, type FormEvent } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import {
  ArrowLeft,
  Bell,
  CalendarHeart,
  CalendarPlus,
  CheckCircle2,
  Copy,
  Download,
  Edit3,
  ExternalLink,
  History,
  Link2,
  Link2Off,
  Mail,
  MapPin,
  MessageCircle,
  Phone,
  Printer,
  Send,
  Share2,
  ShieldCheck,
  Smartphone,
  Sparkles,
  Trash2,
  Upload,
} from 'lucide-react';
import { api } from '../lib/api';
import type {
  ElderLink,
  ElderLinkCreated,
  Gender,
  PrepCard,
  ReminderCadence,
  TimelineItem,
  TranslateResponse,
} from '../types/api';
import {
  cleanCategory,
  formatDateTime,
  formatDueDate,
  formatRelativeDate,
  formatShortDate,
  LANGUAGE_OPTIONS,
  languageLabel,
  relationshipDisplay,
} from '../lib/utils';
import {
  Avatar,
  Badge,
  Button,
  Card,
  Dialog,
  Input,
  Label,
  Select,
  Textarea,
} from '../components/ui';
import { MemoryProposalList } from '../components/MemoryProposalList';
import { RelativeFormDialog } from '../components/RelativeFormDialog';
import { loadDraft, saveDraft } from '../lib/drafts';
import {
  downloadSingleIcs,
  googleCalendarEventUrl,
  mailtoUrl,
  mapsUrl,
  nativeShareOrCopy,
  smsUrl,
  sourceLanguage,
  telegramShareUrl,
  telUrl,
  whatsappRelativeUrl,
  whatsappShareUrl,
} from '../lib/share';
import { VoiceRecorder } from '../components/VoiceRecorder';
import { WhatsAppComposerDialog } from '../components/WhatsAppComposerDialog';
import { WhatsAppImportDialog } from '../components/WhatsAppImportDialog';

function MutationError({ error }: { error: Error | null }) {
  if (!error) return null;
  return (
    <p role="alert" className="mt-2 rounded-xl bg-clay-red-soft px-3.5 py-2 text-xs text-clay-red">
      {error.message}
    </p>
  );
}

export function RelativeProfilePage() {
  const { id } = useParams<{ id: string }>();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const qc = useQueryClient();

  // Note composer state (also accepts prefill from Android PWA Web Share Target)
  const [noteContent, setNoteContent] = useState(() => {
    const prefill = searchParams.get('prefill');
    return prefill?.trim() ? prefill.trim() : loadDraft(id ?? '');
  });
  const [noteSource, setNoteSource] = useState<'typed' | 'voice'>('typed');
  const [originalTranscript, setOriginalTranscript] = useState<string | null>(null);
  const [voiceDuration, setVoiceDuration] = useState<number | null>(null);
  const [transcriptionProvider, setTranscriptionProvider] = useState<string | null>(null);
  const [consentGiven, setConsentGiven] = useState(false);
  const [noteNotice, setNoteNotice] = useState<string | null>(null);
  const [noteError, setNoteError] = useState<string | null>(null);

  // Dialogs
  const [editOpen, setEditOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [dateOpen, setDateOpen] = useState(false);
  const [remOpen, setRemOpen] = useState(false);
  const [elderOpen, setElderOpen] = useState(false);

  // Sub-forms
  const [dateTitle, setDateTitle] = useState('');
  const [dateValue, setDateValue] = useState('');
  const [remTitle, setRemTitle] = useState('');
  const [remCtx, setRemCtx] = useState('');
  const [remCadence, setRemCadence] = useState<ReminderCadence>('weekly');
  const [remDue, setRemDue] = useState(() => {
    const d = new Date();
    d.setMinutes(0, 0, 0);
    const pad = (n: number) => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
  });
  const [elderMessage, setElderMessage] = useState('');
  const [elderLang, setElderLang] = useState('hi-IN');
  const [elderHours, setElderHours] = useState(72);
  const [freshShare, setFreshShare] = useState<ElderLinkCreated | null>(null);
  const [copiedUrl, setCopiedUrl] = useState(false);

  const [expandedSourceId, setExpandedSourceId] = useState<string | null>(null);
  const [editingMemoryId, setEditingMemoryId] = useState<string | null>(null);
  const [editingMemoryText, setEditingMemoryText] = useState('');
  const [profileError, setProfileError] = useState<string | null>(null);
  const [keepsakeOpen, setKeepsakeOpen] = useState(false);
  const [waComposerOpen, setWaComposerOpen] = useState(false);
  const [waImportOpen, setWaImportOpen] = useState(false);

  useEffect(() => {
    if (id) saveDraft(id, noteContent);
  }, [id, noteContent]);

  const { data: prep, isLoading, error, refetch } = useQuery({
    queryKey: ['prep-card', id],
    queryFn: () => api.get<PrepCard>(`/api/v1/relatives/${id}/prep-card`),
    enabled: Boolean(id),
  });

  const [timelineLimit, setTimelineLimit] = useState(50);

  const { data: timelinePage, isFetching: timelineFetching } = useQuery({
    queryKey: ['timeline', id, timelineLimit],
    queryFn: () => api.getPage<TimelineItem>(`/api/v1/relatives/${id}/timeline?limit=${timelineLimit}&offset=0`),
    enabled: Boolean(id),
  });
  const timeline = timelinePage?.items ?? [];
  const totalTimeline = timelinePage?.totalCount ?? timeline.length;

  const { data: elderLinks = [] } = useQuery({
    queryKey: ['elder-links', id],
    queryFn: () => api.get<ElderLink[]>(`/api/v1/elder-links?relative_id=${id}`),
    enabled: Boolean(id),
  });

  const invalidateAll = () => {
    void qc.invalidateQueries({ queryKey: ['prep-card', id] });
    void qc.invalidateQueries({ queryKey: ['timeline', id] });
    void qc.invalidateQueries({ queryKey: ['relatives'] });
    void qc.invalidateQueries({ queryKey: ['dashboard'] });
    void qc.invalidateQueries({ queryKey: ['reminders'] });
    void qc.invalidateQueries({ queryKey: ['elder-links', id] });
    void qc.invalidateQueries({ queryKey: ['elder-links'] });
    void qc.invalidateQueries({ queryKey: ['tree'] });
  };

  const saveNoteMut = useMutation({
    mutationFn: () =>
      api.post<{ note: { id: string }; proposal_result: { notice: string | null; proposals: unknown[] } | null }>(
        '/api/v1/notes',
        {
          relative_id: id,
          content: noteContent.trim(),
          original_transcript: originalTranscript,
          source: noteSource,
          language_code: prep?.relative.preferred_language ?? 'en-IN',
          voice_duration_seconds: voiceDuration,
          recording_consent_given: consentGiven,
          transcription_provider: transcriptionProvider,
          auto_propose_memories: true,
        }
      ),
    onSuccess: (res) => {
      setNoteContent('');
      setNoteSource('typed');
      setOriginalTranscript(null);
      setVoiceDuration(null);
      setTranscriptionProvider(null);
      setNoteError(null);
      setNoteNotice(
        res.proposal_result?.notice ??
          (res.proposal_result?.proposals.length
            ? `Note saved! Proposed ${res.proposal_result.proposals.length} memory candidate(s) below for your review.`
            : 'Note saved to timeline.')
      );
      invalidateAll();
    },
    onError: (err) => {
      setNoteError(err instanceof Error ? err.message : 'Could not save note.');
    },
  });

  const updateMemoryMut = useMutation({
    mutationFn: (args: { memoryId: string; status?: 'approved' | 'rejected'; content?: string }) =>
      api.patch(`/api/v1/memories/${args.memoryId}`, {
        ...(args.status ? { status: args.status } : {}),
        ...(args.content !== undefined ? { content: args.content } : {}),
      }),
    onSuccess: () => {
      setProfileError(null);
      setEditingMemoryId(null);
      invalidateAll();
    },
    onError: (err) => setProfileError(err instanceof Error ? err.message : 'Could not update memory.'),
  });

  const deleteMemoryMut = useMutation({
    mutationFn: (memoryId: string) => api.del(`/api/v1/memories/${memoryId}`),
    onSuccess: () => { setProfileError(null); invalidateAll(); },
    onError: (err) => setProfileError(err instanceof Error ? err.message : 'Could not delete memory.'),
  });

  const deleteDateMut = useMutation({
    mutationFn: (dateId: string) => api.del(`/api/v1/relatives/${id}/dates/${dateId}`),
    onSuccess: () => { setProfileError(null); invalidateAll(); },
    onError: (err) => setProfileError(err instanceof Error ? err.message : 'Could not delete date.'),
  });

  const editRelativeMut = useMutation({
    mutationFn: (payload: {
      full_name: string;
      nickname?: string;
      gender: Gender;
      relationship_label?: string;
      relationship_override?: string;
      birth_date?: string | null;
      preferred_language: string;
      phone?: string;
      email?: string;
      city?: string;
      notes?: string;
    }) => api.patch(`/api/v1/relatives/${id}`, payload),
    onSuccess: invalidateAll,
  });

  const deleteRelativeMut = useMutation({
    mutationFn: () => api.del(`/api/v1/relatives/${id}`),
    onSuccess: () => {
      if (id) saveDraft(id, '');
      void qc.invalidateQueries({ queryKey: ['relatives'] });
      void qc.invalidateQueries({ queryKey: ['dashboard'] });
      void qc.invalidateQueries({ queryKey: ['tree'] });
      navigate('/relatives');
    },
  });

  const contactedMut = useMutation({
    mutationFn: () => api.post(`/api/v1/relatives/${id}/contacted`),
    onSuccess: () => {
      setProfileError(null);
      invalidateAll();
    },
    onError: (err) => setProfileError(err instanceof Error ? err.message : 'Could not mark as contacted.'),
  });

  const addDateMut = useMutation({
    mutationFn: () =>
      api.post(`/api/v1/relatives/${id}/dates`, {
        title: dateTitle.trim(),
        date_value: dateValue,
        is_recurring_yearly: true,
      }),
    onSuccess: () => {
      setDateOpen(false);
      setDateTitle('');
      setDateValue('');
      invalidateAll();
    },
  });

  const addReminderMut = useMutation({
    mutationFn: () =>
      api.post('/api/v1/reminders', {
        relative_id: id,
        title: remTitle.trim(),
        context_note: remCtx.trim() || undefined,
        cadence: remCadence,
        next_due_at: new Date(remDue).toISOString(),
      }),
    onSuccess: () => {
      setRemOpen(false);
      setRemTitle('');
      setRemCtx('');
      invalidateAll();
    },
  });

  const createElderMut = useMutation({
    mutationFn: () =>
      api.post<ElderLinkCreated>('/api/v1/elder-links', {
        relative_id: id,
        display_message: elderMessage.trim(),
        language_code: elderLang,
        expires_in_hours: elderHours,
      }),
    onSuccess: (created) => {
      setFreshShare(created);
      setElderMessage('');
      invalidateAll();
    },
  });

  const revokeElderMut = useMutation({
    mutationFn: (linkId: string) => api.post(`/api/v1/elder-links/${linkId}/revoke`),
    onSuccess: () => {
      setFreshShare(null);
      setProfileError(null);
      invalidateAll();
    },
    onError: (err) => setProfileError(err instanceof Error ? err.message : 'Could not revoke link.'),
  });

  // Keeps the original so the sender can undo; nothing is sent until they generate the link.
  const [untranslated, setUntranslated] = useState<string | null>(null);
  const translateMut = useMutation({
    mutationFn: async () => {
      const text = elderMessage.trim();
      const res = await api.post<TranslateResponse>('/api/v1/voice/translate', {
        text,
        source_language_code: sourceLanguage(text, elderLang),
        target_language_code: elderLang,
      });
      if (!res.available || !res.translated_text) {
        throw new Error(res.notice ?? 'Translation is unavailable right now. You can write the message yourself.');
      }
      return res.translated_text;
    },
    onSuccess: (translated) => {
      setUntranslated(elderMessage);
      setElderMessage(translated.slice(0, 800));
    },
  });

  const handleNoteSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!noteContent.trim()) return;
    saveNoteMut.mutate();
  };

  const copyShareUrl = async (url: string) => {
    try {
      await navigator.clipboard.writeText(url);
      setCopiedUrl(true);
      window.setTimeout(() => setCopiedUrl(false), 2000);
    } catch {
      // Fallback: input text remains selectable
    }
  };

  if (isLoading) {
    return (
      <div className="space-y-4">
        <div className="h-28 animate-pulse rounded-2xl bg-courtyard" />
        <div className="h-64 animate-pulse rounded-2xl bg-courtyard" />
      </div>
    );
  }

  if (error || !prep) {
    return (
      <Card role="alert" className="p-8 text-center">
        <p className="text-sm text-clay-red">Could not load this relative from your Aangan.</p>
        <div className="mt-4 flex justify-center gap-2">
          <Button variant="outline" onClick={() => void refetch()}>
            Retry
          </Button>
          <Link to="/relatives">
            <Button variant="ghost">Back to family</Button>
          </Link>
        </div>
      </Card>
    );
  }

  const { relative, kinship } = prep;

  return (
    <div className="space-y-6">
      {/* Top breadcrumb + actions */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/relatives"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-ink-muted hover:text-ink"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to family
        </Link>

        <div className="flex flex-wrap gap-2">
          {!relative.is_self && (
            <>
              {relative.phone && telUrl(relative.phone) && (
                <a
                  href={telUrl(relative.phone) ?? undefined}
                  className="inline-flex min-h-[36px] items-center gap-1.5 rounded-xl bg-tulsi px-3 text-xs font-medium text-white hover:opacity-95"
                >
                  <Phone className="h-3.5 w-3.5" />
                  Call
                </a>
              )}
              <Button
                variant="outline"
                size="sm"
                onClick={() => setWaComposerOpen(true)}
                className="border-tulsi/30 bg-tulsi-soft/60 text-tulsi hover:bg-tulsi-soft"
              >
                <MessageCircle className="h-3.5 w-3.5" />
                WhatsApp
              </Button>
              <Button variant="outline" size="sm" onClick={() => contactedMut.mutate()}>
                <CheckCircle2 className="h-4 w-4 text-tulsi" />
                Mark contacted
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  setElderLang(relative.preferred_language);
                  setElderMessage(
                    `Namaste ${relative.nickname ?? relative.full_name.split(' ')[0]}! Thinking of you today—hope you are keeping well.`
                  );
                  setFreshShare(null);
                  setUntranslated(null);
                  translateMut.reset();
                  createElderMut.reset();
                  setElderOpen(true);
                }}
              >
                <Link2 className="h-4 w-4 text-terracotta" />
                Elder link
              </Button>
            </>
          )}
          <Button variant="outline" size="sm" onClick={() => setKeepsakeOpen(true)}>
            <Printer className="h-4 w-4" />
            Keepsake PDF
          </Button>
          <Button variant="outline" size="sm" onClick={() => setEditOpen(true)}>
            <Edit3 className="h-4 w-4" />
            Edit
          </Button>
          {!relative.is_self && (
            <Button variant="ghost" size="sm" onClick={() => setDeleteOpen(true)} aria-label="Delete relative">
              <Trash2 className="h-4 w-4 text-clay-red" />
            </Button>
          )}
        </div>
      </div>

      {/* Profile Header */}
      <Card className="p-6">
        <div className="flex flex-wrap items-start gap-5">
          <Avatar name={relative.full_name} size="lg" highlight={relative.is_self} />
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="font-display text-3xl font-semibold text-ink sm:text-4xl">
                {relative.full_name}
              </h1>
              {relative.nickname && (
                <span className="text-base text-ink-muted">({relative.nickname})</span>
              )}
              {relative.is_self && <Badge tone="tulsi">You</Badge>}
            </div>

            <div className="mt-1.5 flex flex-wrap items-center gap-2">
              <span className="text-base font-medium text-tulsi">
                {relationshipDisplay(relative)}
              </span>
              {kinship && (
                <Badge tone={kinship.confidence === 'exact' || kinship.confidence === 'override' ? 'tulsi' : 'ochre'}>
                  {kinship.confidence === 'exact'
                    ? 'Verified path'
                    : kinship.confidence === 'override'
                    ? 'User override'
                    : kinship.confidence === 'ambiguous'
                    ? 'Needs more detail'
                    : kinship.confidence === 'unknown'
                    ? 'Unconnected'
                    : 'Partial path'}
                </Badge>
              )}
            </div>

            {kinship && !relative.is_self && (
              <p className="mt-1.5 text-xs text-ink-muted">{kinship.explanation}</p>
            )}

            <div className="mt-3 flex flex-wrap gap-3 text-xs text-ink-muted">
              {relative.phone && (
                <a
                  href={`tel:${relative.phone}`}
                  className="inline-flex items-center gap-1 font-medium text-tulsi hover:underline"
                >
                  <Phone className="h-3.5 w-3.5" />
                  {relative.phone}
                </a>
              )}
              {relative.email && mailtoUrl(relative.email) && (
                <a
                  href={mailtoUrl(relative.email) ?? undefined}
                  className="inline-flex items-center gap-1 font-medium text-tulsi hover:underline"
                >
                  <Mail className="h-3.5 w-3.5" />
                  {relative.email}
                </a>
              )}
              {relative.city && mapsUrl(relative.city) && (
                <a
                  href={mapsUrl(relative.city) ?? undefined}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 hover:text-tulsi hover:underline"
                >
                  <MapPin className="h-3.5 w-3.5" />
                  {relative.city}
                </a>
              )}
              <span>{languageLabel(relative.preferred_language)}</span>
              <span>Last contacted: {formatRelativeDate(relative.last_contacted_at)}</span>
            </div>
          </div>
        </div>
      </Card>

      {/* Main 2-column grid */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Left 2 Columns: Preparation Card + Post-call Note + Proposals + Timeline */}
        <div className="min-w-0 space-y-6 lg:col-span-2">
          {/* Conversation Preparation Card */}
          <Card className="p-6">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="font-display text-2xl font-semibold text-ink">
                  Conversation Preparation Card
                </h2>
                <p className="text-xs text-ink-muted">
                  Verified profile facts are kept clearly separate from suggested conversation starters.
                </p>
              </div>
              <Badge tone="tulsi">
                <ShieldCheck className="h-3 w-3" />
                Verified facts first
              </Badge>
            </div>

            {/* Verified Approved Memories */}
            {profileError && (
              <div role="alert" className="mb-3 rounded-xl bg-clay-red-soft px-3.5 py-2 text-xs text-clay-red">
                {profileError}
              </div>
            )}
            <div className="mb-5">
              <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-ink-muted">
                Approved Memories ({prep.approved_memories.length})
              </h3>
              {prep.approved_memories.length === 0 ? (
                <p className="rounded-xl bg-courtyard/60 px-4 py-3 text-sm text-ink-muted">
                  No approved memories yet. Record a short note after your next call—memories only
                  appear here after you approve them.
                </p>
              ) : (
                <ul className="space-y-2">
                  {prep.approved_memories.map((mem) => {
                    const isEditingMem = editingMemoryId === mem.id;
                    return (
                      <li
                        key={mem.id}
                        className="rounded-xl border border-tulsi/15 bg-tulsi-soft/40 px-4 py-2.5"
                      >
                        {isEditingMem ? (
                          <div className="space-y-2">
                            <Textarea
                              rows={2}
                              aria-label="Edit approved memory"
                              value={editingMemoryText}
                              onChange={(e) => setEditingMemoryText(e.target.value)}
                              className="bg-surface"
                            />
                            <div className="flex gap-2">
                              <Button
                                size="sm"
                                disabled={!editingMemoryText.trim() || updateMemoryMut.isPending}
                                onClick={() =>
                                  updateMemoryMut.mutate({
                                    memoryId: mem.id,
                                    content: editingMemoryText.trim(),
                                  })
                                }
                              >
                                Save
                              </Button>
                              <Button size="sm" variant="ghost" onClick={() => setEditingMemoryId(null)}>
                                Cancel
                              </Button>
                            </div>
                          </div>
                        ) : (
                          <div className="flex flex-wrap items-start justify-between gap-2">
                            <span className="min-w-0 flex-1 text-sm text-ink">{mem.content}</span>
                            <div className="flex items-center gap-1.5">
                              <Badge tone="tulsi">{cleanCategory(mem.category)}</Badge>
                              <button
                                type="button"
                                aria-label={`Edit memory: ${mem.content}`}
                                onClick={() => {
                                  setEditingMemoryId(mem.id);
                                  setEditingMemoryText(mem.content);
                                }}
                                className="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded-md text-ink-muted hover:bg-surface hover:text-ink"
                              >
                                <Edit3 className="h-3.5 w-3.5" />
                              </button>
                              <button
                                type="button"
                                aria-label={`Delete memory: ${mem.content}`}
                                onClick={() => deleteMemoryMut.mutate(mem.id)}
                                className="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded-md text-ink-muted hover:bg-surface hover:text-clay-red"
                              >
                                <Trash2 className="h-3.5 w-3.5" />
                              </button>
                            </div>
                          </div>
                        )}
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>

            {/* Suggested Conversation Starters */}
            <div className="rounded-xl border border-line bg-ivory/80 p-4">
              <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
                <h3 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-terracotta">
                  <Sparkles className="h-3.5 w-3.5" />
                  Conversation Starters
                </h3>
                <Badge tone={prep.starters_ai_generated ? 'terracotta' : 'neutral'}>
                  {prep.starters_ai_generated
                    ? `AI Suggestion · ${prep.starters_provider}`
                    : 'Built from saved facts'}
                </Badge>
              </div>
              <ul className="space-y-2">
                {prep.conversation_starters.map((s, idx) => {
                  const waStarter = relative.phone ? whatsappRelativeUrl(relative.phone, s.text) : null;
                  return (
                    <li key={idx} className="flex flex-wrap items-start justify-between gap-2 text-sm text-ink">
                      <div className="min-w-0 flex-1">
                        <span className="font-medium">&ldquo;{s.text}&rdquo;</span>
                        <span className="ml-2 text-xs text-ink-muted">— {s.basis}</span>
                      </div>
                      {waStarter && (
                        <a
                          href={waStarter}
                          target="_blank"
                          rel="noreferrer"
                          aria-label={`Send starter on WhatsApp: ${s.text}`}
                          className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-tulsi/25 bg-surface px-2 py-1 text-[11px] font-medium text-tulsi hover:bg-tulsi-soft/60"
                        >
                          <MessageCircle className="h-3 w-3" />
                          Send
                        </a>
                      )}
                    </li>
                  );
                })}
              </ul>
              {prep.ai_notice && (
                <p className="mt-2.5 text-[11px] text-ink-muted">{prep.ai_notice}</p>
              )}
            </div>
          </Card>

          {/* Pending Memory Proposals */}
          {prep.pending_proposals.length > 0 && (
            <Card className="p-6">
              <h2 className="font-display mb-1 text-2xl font-semibold text-ink">
                Review Proposed Memories ({prep.pending_proposals.length})
              </h2>
              <p className="mb-4 text-xs text-ink-muted">
                Edit, approve, or reject each proposal. Unapproved items never enter the profile.
              </p>
              <MemoryProposalList
                proposals={prep.pending_proposals}
                busyId={updateMemoryMut.isPending ? updateMemoryMut.variables?.memoryId : null}
                onApprove={async (memoryId, content) => {
                  await updateMemoryMut.mutateAsync({ memoryId, status: 'approved', content });
                }}
                onReject={async (memoryId) => {
                  await updateMemoryMut.mutateAsync({ memoryId, status: 'rejected' });
                }}
              />
            </Card>
          )}

          {/* Post-call Note Composer */}
          {!relative.is_self && (
            <Card className="p-6">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <MessageCircle className="h-4 w-4 text-tulsi" />
                  <h2 className="font-display text-2xl font-semibold text-ink">
                    After your call
                  </h2>
                </div>
                <Button size="sm" variant="outline" onClick={() => setWaImportOpen(true)}>
                  <Upload className="h-3.5 w-3.5" />
                  Import WhatsApp chat (.txt)
                </Button>
              </div>
              <p className="mb-4 text-xs text-ink-muted">
                Jot down a quick typed or voice note (≤30s). Aangan will propose useful memories for
                you to review before saving.
              </p>

              <div className="mb-3">
                <VoiceRecorder
                  languageCode={relative.preferred_language}
                  consentGiven={consentGiven}
                  onConsentChange={setConsentGiven}
                  onTranscribed={(res) => {
                    setNoteContent(res.transcript);
                    setOriginalTranscript(res.originalTranscript);
                    setVoiceDuration(res.durationSeconds);
                    setTranscriptionProvider(res.provider);
                    setNoteSource('voice');
                  }}
                />
              </div>

              <form onSubmit={handleNoteSubmit} className="space-y-3">
                <Label htmlFor="post-call-note" className="sr-only">
                  Conversation note
                </Label>
                <Textarea
                  id="post-call-note"
                  rows={3}
                  value={noteContent}
                  onChange={(e) => setNoteContent(e.target.value)}
                  placeholder="Example: Recovering well from knee surgery and enjoys tending marigold pots every morning."
                />

                {noteSource === 'voice' && (
                  <p className="text-xs text-tulsi">
                    Voice transcript attached ({voiceDuration?.toFixed(1)}s). Feel free to edit the
                    text above before saving.
                  </p>
                )}

                {noteNotice && (
                  <div role="status" className="rounded-xl bg-tulsi-soft/70 px-3.5 py-2 text-xs text-tulsi">
                    {noteNotice}
                  </div>
                )}
                {noteError && (
                  <div role="alert" className="rounded-xl bg-clay-red-soft px-3.5 py-2 text-xs text-clay-red">
                    {noteError}
                  </div>
                )}

                <div className="flex justify-end">
                  <Button type="submit" disabled={saveNoteMut.isPending || !noteContent.trim()}>
                    {saveNoteMut.isPending ? 'Saving & proposing...' : 'Save note & propose memories'}
                  </Button>
                </div>
              </form>
            </Card>
          )}

          {/* Chronological Timeline */}
          <Card className="p-6">
            <div className="mb-4 flex items-center gap-2">
              <History className="h-4 w-4 text-tulsi" />
              <h2 className="font-display text-2xl font-semibold text-ink">Timeline</h2>
            </div>

            {timeline.length === 0 ? (
              <p className="text-sm text-ink-muted">Your history together will appear here.</p>
            ) : (
              <ol className="relative space-y-4 border-l border-line pl-5">
                {timeline.map((item) => {
                  const hasSource = Boolean(item.source_note_content);
                  const isOpen = expandedSourceId === item.id;
                  return (
                    <li key={item.id} className="relative">
                      <span className="absolute -left-[25px] top-1.5 h-2.5 w-2.5 rounded-full border-2 border-surface bg-tulsi" />
                      <div className="rounded-xl border border-line bg-ivory/50 p-3.5">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="text-xs font-semibold text-ink">{item.title}</span>
                            {item.badge && (
                              <Badge tone={item.item_type === 'approved_memory' ? 'tulsi' : item.item_type === 'elder_replied' ? 'terracotta' : 'neutral'}>
                                {item.badge}
                              </Badge>
                            )}
                          </div>
                          <span className="text-[11px] text-ink-muted">
                            {formatDateTime(item.timestamp)}
                          </span>
                        </div>
                        <p className="mt-1.5 text-sm text-ink">{item.content}</p>
                        {hasSource && (
                          <div className="mt-2">
                            <button
                              type="button"
                              aria-expanded={isOpen}
                              onClick={() => setExpandedSourceId(isOpen ? null : item.id)}
                              className="cursor-pointer text-xs font-medium text-tulsi hover:underline"
                            >
                              {isOpen ? 'Hide source note' : 'Inspect source note'}
                            </button>
                            {isOpen && (
                              <p className="mt-1.5 rounded-lg bg-courtyard px-3 py-2 text-xs text-ink-muted">
                                Source: &ldquo;{item.source_note_content}&rdquo;
                              </p>
                            )}
                          </div>
                        )}
                      </div>
                    </li>
                  );
                })}
              </ol>
            )}
            {timeline.length < totalTimeline && (
              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-line pt-3 text-xs text-ink-muted">
                <span>
                  Showing {timeline.length} of {totalTimeline} events
                </span>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={timelineFetching}
                  onClick={() => setTimelineLimit((n) => n + 50)}
                >
                  {timelineFetching ? 'Loading...' : 'Load more activity'}
                </Button>
              </div>
            )}
          </Card>
        </div>

        {/* Right Sidebar: Reminders, Important Dates, Elder Links */}
        <div className="min-w-0 space-y-6">
          {/* Active Reminders */}
          {!relative.is_self && (
            <Card className="p-5">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="flex items-center gap-2 font-display text-xl font-semibold text-ink">
                  <Bell className="h-4 w-4 text-tulsi" />
                  Reminders
                </h3>
                <Button size="sm" variant="ghost" onClick={() => setRemOpen(true)}>
                  + Add
                </Button>
              </div>
              {prep.active_reminders.length === 0 ? (
                <p className="text-xs text-ink-muted">No active reminders for {relative.full_name}.</p>
              ) : (
                <ul className="space-y-2">
                  {prep.active_reminders.map((r) => (
                    <li key={r.id} className="rounded-xl bg-courtyard/60 p-3 text-xs">
                      <p className="font-semibold text-ink">{r.title}</p>
                      <p className="mt-0.5 text-ink-muted">
                        {r.cadence} · {formatDueDate(r.next_due_at)}
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          )}

          {/* Important Dates */}
          <Card className="p-5">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="flex items-center gap-2 font-display text-xl font-semibold text-ink">
                <CalendarHeart className="h-4 w-4 text-terracotta" />
                Important Dates
              </h3>
              <Button size="sm" variant="ghost" onClick={() => setDateOpen(true)}>
                + Add
              </Button>
            </div>
            {prep.important_dates.length === 0 ? (
              <p className="text-xs text-ink-muted">Add birthdays, anniversaries, or festivals.</p>
            ) : (
              <ul className="space-y-2">
                {prep.important_dates.map((d) => (
                  <li
                    key={d.id}
                    className="flex items-center justify-between rounded-xl bg-courtyard/60 px-3 py-2 text-xs"
                  >
                    <div>
                      <p className="font-medium text-ink">{d.title}</p>
                      <span className="text-ink-muted">{formatShortDate(d.date_value)}</span>
                    </div>
                    <div className="flex items-center gap-1">
                      {d.days_until !== null && <Badge tone="neutral">{d.days_until}d</Badge>}
                      <a
                        href={googleCalendarEventUrl({
                          title: `${d.title} — ${relative.full_name}`,
                          start: d.date_value,
                          allDay: true,
                          recurrenceRule: d.is_recurring_yearly ? 'FREQ=YEARLY' : null,
                          details: `Prepare in Aangan: ${window.location.origin}/relatives/${relative.id}`,
                        })}
                        target="_blank"
                        rel="noreferrer"
                        aria-label={`Add ${d.title} to Google Calendar`}
                        title="Add to Google Calendar"
                        className="inline-flex h-7 w-7 items-center justify-center rounded-md text-ink-muted hover:bg-surface hover:text-tulsi"
                      >
                        <CalendarPlus className="h-3.5 w-3.5" />
                      </a>
                      <button
                        type="button"
                        aria-label={`Download .ics for ${d.title}`}
                        title="Download .ics for Apple Calendar or Outlook"
                        onClick={() =>
                          downloadSingleIcs({
                            uid: `aangan-date-${d.id}@aangan.app`,
                            title: `${d.title} — ${relative.full_name}`,
                            start: d.date_value,
                            allDay: true,
                            recurrenceRule: d.is_recurring_yearly ? 'FREQ=YEARLY' : null,
                            details: `Prepare in Aangan: ${window.location.origin}/relatives/${relative.id}`,
                          })
                        }
                        className="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded-md text-ink-muted hover:bg-surface hover:text-tulsi"
                      >
                        <Download className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        aria-label={`Delete date ${d.title}`}
                        onClick={() => deleteDateMut.mutate(d.id)}
                        className="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded-md text-ink-muted hover:bg-surface hover:text-clay-red"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </Card>

          {/* Elder Links */}
          {!relative.is_self && (
            <Card className="p-5">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="flex items-center gap-2 font-display text-xl font-semibold text-ink">
                  <Link2 className="h-4 w-4 text-tulsi" />
                  Elder Links
                </h3>
                <Button size="sm" variant="ghost" onClick={() => { setFreshShare(null); setElderOpen(true); }}>
                  + Share
                </Button>
              </div>
              <p className="mb-3 text-xs text-ink-muted">
                Send a large-text greeting link that never exposes your private notes.
              </p>
              {elderLinks.length === 0 ? (
                <p className="text-xs text-ink-muted">No links created yet.</p>
              ) : (
                <ul className="space-y-2.5">
                  {elderLinks.map((lnk) => (
                    <li key={lnk.id} className="rounded-xl border border-line bg-ivory/60 p-3 text-xs">
                      <div className="mb-1 flex items-center justify-between gap-2">
                        <Badge tone={lnk.is_active ? 'tulsi' : 'neutral'}>
                          {lnk.is_active ? 'Active' : lnk.revoked_at ? 'Revoked' : 'Expired'}
                        </Badge>
                        {lnk.is_active && (
                          <button
                            type="button"
                            onClick={() => revokeElderMut.mutate(lnk.id)}
                            className="inline-flex cursor-pointer items-center gap-1 font-medium text-clay-red hover:underline"
                          >
                            <Link2Off className="h-3 w-3" />
                            Revoke
                          </button>
                        )}
                      </div>
                      <p className="line-clamp-2 text-ink">{lnk.display_message}</p>
                      {lnk.responses.length > 0 && (
                        <div className="mt-2 rounded-lg bg-tulsi-soft/50 px-2.5 py-1.5 text-tulsi">
                          Latest reply: &ldquo;{lnk.responses[0].message ?? lnk.responses[0].response_type}&rdquo;
                        </div>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          )}

          {/* Private notes */}
          {relative.notes && (
            <Card className="p-5">
              <h3 className="font-display mb-2 text-xl font-semibold text-ink">Private Notes</h3>
              <p className="whitespace-pre-wrap text-xs leading-relaxed text-ink-muted">
                {relative.notes}
              </p>
            </Card>
          )}
        </div>
      </div>

      {/* Edit Relative Dialog */}
      <RelativeFormDialog
        open={editOpen}
        onOpenChange={setEditOpen}
        initial={relative}
        onSubmit={async (payload) => {
          await editRelativeMut.mutateAsync(payload);
        }}
      />

      {/* Delete Confirmation Dialog */}
      <Dialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        title={`Remove ${relative.full_name}?`}
        description="This permanently deletes their profile along with all dependent relationships, conversation notes, memories, reminders, dates, timeline events, and elder links."
      >
        <MutationError error={deleteRelativeMut.error} />
        <div className="flex justify-end gap-2 pt-2">
          <Button variant="ghost" onClick={() => setDeleteOpen(false)}>
            Cancel
          </Button>
          <Button
            variant="danger"
            disabled={deleteRelativeMut.isPending}
            onClick={() => deleteRelativeMut.mutate()}
          >
            {deleteRelativeMut.isPending ? 'Deleting...' : 'Delete permanently'}
          </Button>
        </div>
      </Dialog>

      {/* Add Important Date Dialog */}
      <Dialog open={keepsakeOpen} onOpenChange={setKeepsakeOpen} title="Family Keepsake Booklet" description="A calm printable summary of approved memories and important dates. Generated 100% in your browser.">
        <div id="keepsake-print-area" className="space-y-4 rounded-2xl border border-line-strong bg-ivory p-6">
          <div className="border-b border-line pb-4 text-center">
            <img src="/favicon.svg" alt="Aangan" className="mx-auto mb-2 h-10 w-10 rounded-xl" />
            <h3 className="font-display text-3xl font-semibold text-ink">{relative.full_name}</h3>
            <p className="mt-0.5 text-sm font-medium text-tulsi">{relationshipDisplay(relative)}</p>
            {relative.city && <p className="mt-0.5 text-xs text-ink-muted">{relative.city}</p>}
            {kinship?.explanation && !relative.is_self && (
              <p className="mt-2 text-xs text-ink-muted">{kinship.explanation}</p>
            )}
          </div>

          {prep.approved_memories.length > 0 && (
            <div>
              <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-tulsi">
                Cherished Approved Memories
              </h4>
              <ul className="space-y-2 text-sm text-ink">
                {prep.approved_memories.map((m) => (
                  <li key={m.id} className="rounded-lg border border-line bg-surface px-3 py-2">
                    <span>{m.content}</span>
                    <span className="ml-2 text-[11px] text-ink-muted">({cleanCategory(m.category)})</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {prep.important_dates.length > 0 && (
            <div>
              <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-terracotta">
                Important Dates
              </h4>
              <ul className="grid gap-1.5 text-xs text-ink sm:grid-cols-2">
                {prep.important_dates.map((d) => (
                  <li key={d.id} className="rounded-lg bg-surface px-3 py-1.5">
                    <strong>{d.title}</strong> — {formatShortDate(d.date_value)}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <p className="pt-2 text-center text-[11px] text-ink-muted">
            Prepared privately with Aangan · The little things that keep us close.
          </p>
        </div>
        <div className="no-print mt-4 flex justify-end gap-2">
          <Button variant="ghost" onClick={() => setKeepsakeOpen(false)}>Close</Button>
          <Button onClick={() => window.print()}>
            <Printer className="h-4 w-4" />
            Print / Save PDF
          </Button>
        </div>
      </Dialog>

      <Dialog open={dateOpen} onOpenChange={setDateOpen} title="Add important date">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            addDateMut.mutate();
          }}
          className="space-y-4"
        >
          <div>
            <Label htmlFor="dt-title">Title</Label>
            <Input
              id="dt-title"
              required
              value={dateTitle}
              onChange={(e) => setDateTitle(e.target.value)}
              placeholder="e.g. Wedding Anniversary"
            />
          </div>
          <div>
            <Label htmlFor="dt-val">Date</Label>
            <Input
              id="dt-val"
              type="date"
              required
              value={dateValue}
              onChange={(e) => setDateValue(e.target.value)}
            />
          </div>
          <MutationError error={addDateMut.error} />
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setDateOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={addDateMut.isPending}>
              Save date
            </Button>
          </div>
        </form>
      </Dialog>

      {/* Quick Reminder Dialog */}
      <Dialog open={remOpen} onOpenChange={setRemOpen} title={`Reminder for ${relative.full_name}`}>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            addReminderMut.mutate();
          }}
          className="space-y-4"
        >
          <div>
            <Label htmlFor="qrem-title">Title</Label>
            <Input
              id="qrem-title"
              required
              value={remTitle}
              onChange={(e) => setRemTitle(e.target.value)}
              placeholder="e.g. Sunday tea-time call"
            />
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <Label htmlFor="qrem-cad">Cadence</Label>
              <Select
                id="qrem-cad"
                value={remCadence}
                onChange={(e) => setRemCadence(e.target.value as ReminderCadence)}
              >
                <option value="once">One time</option>
                <option value="daily">Daily</option>
                <option value="weekly">Weekly</option>
                <option value="biweekly">Every 2 weeks</option>
                <option value="monthly">Monthly</option>
                <option value="quarterly">Quarterly</option>
                <option value="yearly">Yearly</option>
              </Select>
            </div>
            <div>
              <Label htmlFor="qrem-due">Due</Label>
              <Input
                id="qrem-due"
                type="datetime-local"
                required
                value={remDue}
                onChange={(e) => setRemDue(e.target.value)}
              />
            </div>
          </div>
          <div>
            <Label htmlFor="qrem-ctx">Context note</Label>
            <Input
              id="qrem-ctx"
              value={remCtx}
              onChange={(e) => setRemCtx(e.target.value)}
              placeholder="Optional memory prompt"
            />
          </div>
          <MutationError error={addReminderMut.error} />
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setRemOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={addReminderMut.isPending}>
              Save reminder
            </Button>
          </div>
        </form>
      </Dialog>

      {/* Elder Link Dialog */}
      <Dialog
        open={elderOpen}
        onOpenChange={setElderOpen}
        title="Share an Elder-Friendly Greeting Link"
        description="Creates an expiring, revocable link with large text and voice playback. Private notes and other relatives are NEVER exposed."
      >
        {freshShare ? (
          <div className="space-y-4">
            <div className="rounded-xl bg-tulsi-soft/60 p-4 text-sm text-tulsi">
              Link ready! Share it over WhatsApp or SMS. It expires automatically on{' '}
              {formatDateTime(freshShare.link.expires_at)}.
            </div>
            <div>
              <Label htmlFor="share-url-out">Elder link URL</Label>
              <div className="flex gap-2">
                <Input id="share-url-out" readOnly value={freshShare.share_url} />
                <Button variant="outline" onClick={() => copyShareUrl(freshShare.share_url)}>
                  <Copy className="h-4 w-4" />
                  {copiedUrl ? 'Copied' : 'Copy'}
                </Button>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2 pt-2">
              <a
                href={whatsappShareUrl(freshShare.share_url)}
                target="_blank"
                rel="noreferrer"
                aria-label="Share on WhatsApp"
                className="inline-flex min-h-[42px] items-center gap-2 rounded-xl bg-tulsi px-4 text-sm font-medium text-white hover:opacity-95"
              >
                <MessageCircle className="h-4 w-4" />
                WhatsApp
              </a>
              <Button
                variant="outline"
                onClick={async () => {
                  await nativeShareOrCopy({
                    title: 'A message for you',
                    text: 'A message for you 💚',
                    url: freshShare.share_url,
                  });
                }}
              >
                <Share2 className="h-4 w-4" />
                Share
              </Button>
              <a
                href={telegramShareUrl(freshShare.share_url, 'A message for you 💚')}
                target="_blank"
                rel="noreferrer"
                className="inline-flex min-h-[42px] items-center gap-1.5 rounded-xl border border-line-strong bg-surface px-3 text-xs font-medium text-ink hover:bg-courtyard"
              >
                <Send className="h-3.5 w-3.5" />
                Telegram
              </a>
              {relative.phone && smsUrl(relative.phone, `A message for you: ${freshShare.share_url}`) && (
                <a
                  href={smsUrl(relative.phone, `A message for you: ${freshShare.share_url}`) ?? undefined}
                  className="inline-flex min-h-[42px] items-center gap-1.5 rounded-xl border border-line-strong bg-surface px-3 text-xs font-medium text-ink hover:bg-courtyard"
                >
                  <Smartphone className="h-3.5 w-3.5" />
                  SMS
                </a>
              )}
              <a
                href={freshShare.share_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 text-sm font-medium text-tulsi hover:underline"
              >
                <ExternalLink className="h-4 w-4" />
                Open
              </a>
              <Button variant="ghost" onClick={() => setElderOpen(false)}>Done</Button>
            </div>
          </div>
        ) : (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              createElderMut.mutate();
            }}
            className="space-y-4"
          >
            <div>
              <Label htmlFor="eld-msg">Warm message to display &amp; read aloud</Label>
              <Textarea
                id="eld-msg"
                rows={3}
                required
                value={elderMessage}
                maxLength={800}
                onChange={(e) => setElderMessage(e.target.value)}
              />
              {(untranslated !== null || sourceLanguage(elderMessage, elderLang) !== elderLang) && (
                <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-ink-muted">
                  <Button
                    variant="outline"
                    size="sm"
                    disabled={
                      translateMut.isPending ||
                      !elderMessage.trim() ||
                      sourceLanguage(elderMessage, elderLang) === elderLang
                    }
                    onClick={() => translateMut.mutate()}
                  >
                    {translateMut.isPending ? 'Translating...' : `Translate to ${languageLabel(elderLang)}`}
                  </Button>
                  {untranslated !== null && (
                    <>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => {
                          setElderMessage(untranslated);
                          setUntranslated(null);
                        }}
                      >
                        Undo
                      </Button>
                      <span role="status">Translated by Sarvam. Please read it before sharing.</span>
                    </>
                  )}
                </div>
              )}
              <MutationError error={translateMut.error} />
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <Label htmlFor="eld-lang">Language for voice playback</Label>
                <Select
                  id="eld-lang"
                  value={elderLang}
                  onChange={(e) => setElderLang(e.target.value)}
                >
                  {LANGUAGE_OPTIONS.map((l) => (
                    <option key={l.code} value={l.code}>
                      {l.label}
                    </option>
                  ))}
                </Select>
              </div>
              <div>
                <Label htmlFor="eld-exp">Expires in</Label>
                <Select
                  id="eld-exp"
                  value={String(elderHours)}
                  onChange={(e) => setElderHours(Number(e.target.value))}
                >
                  <option value="24">24 hours</option>
                  <option value="72">3 days</option>
                  <option value="168">7 days</option>
                  <option value="720">30 days</option>
                </Select>
              </div>
            </div>
            <MutationError error={createElderMut.error} />
            <div className="flex justify-end gap-2">
              <Button variant="ghost" onClick={() => setElderOpen(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={createElderMut.isPending}>
                {createElderMut.isPending ? 'Generating...' : 'Generate link'}
              </Button>
            </div>
          </form>
        )}
      </Dialog>

      <WhatsAppComposerDialog
        open={waComposerOpen}
        onOpenChange={setWaComposerOpen}
        relative={relative}
      />
      <WhatsAppImportDialog
        open={waImportOpen}
        onOpenChange={setWaImportOpen}
        relativeName={relative.full_name}
        onImport={(formatted) => {
          setNoteContent((prev) => (prev.trim() ? `${prev.trim()}\n\n${formatted}` : formatted).slice(0, 3900));
          setNoteSource('typed');
          setNoteNotice('WhatsApp snippets loaded into the note box below. Review or trim them, then click Save note & propose memories.');
        }}
      />
    </div>
  );
}
