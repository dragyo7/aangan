import { useEffect, useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Bell,
  CalendarHeart,
  CalendarPlus,
  CheckCircle2,
  Clock,
  Download,
  MessageCircle,
  MessageSquarePlus,
  Search,
  Sparkles,
  UserPlus,
  X,
} from 'lucide-react';
import { api } from '../lib/api';
import { useAuth } from '../lib/auth';
import { getUpcomingFestivals } from '../lib/festivals';
import { downloadSingleIcs, googleCalendarEventUrl } from '../lib/share';
import type { DashboardData } from '../types/api';
import {
  formatDueDate,
  formatRelativeDate,
  formatShortDate,
  relationshipDisplay,
} from '../lib/utils';
import { Avatar, Badge, Button, Card, EmptyState, Input } from '../components/ui';

interface SearchResult {
  id: string;
  kind: 'approved_memory' | 'note';
  relative_id: string;
  relative_name: string;
  content: string;
  category: string | null;
  source_note_preview: string | null;
  timestamp: string;
}

export function DashboardPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [actionError, setActionError] = useState<string | null>(null);
  const [actionNotice, setActionNotice] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const trimmedSearch = debouncedSearch.trim();
  const upcomingFestivals = getUpcomingFestivals(new Date(), 45, 2);

  useEffect(() => {
    const timer = window.setTimeout(() => setDebouncedSearch(searchQuery), 280);
    return () => window.clearTimeout(timer);
  }, [searchQuery]);

  const { data: searchResults = [], isFetching: searchLoading, isError: searchError } = useQuery({
    queryKey: ['search', trimmedSearch],
    queryFn: () => api.get<SearchResult[]>(`/api/v1/search?q=${encodeURIComponent(trimmedSearch)}`),
    enabled: trimmedSearch.length >= 2,
  });

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['dashboard'],
    queryFn: () => api.get<DashboardData>('/api/v1/dashboard'),
  });

  const completeReminder = useMutation({
    mutationFn: (id: string) => api.post(`/api/v1/reminders/${id}/complete`),
    onSuccess: () => {
      setActionError(null);
      setActionNotice('Marked as contacted. Reminder moved to next due date.');
      void qc.invalidateQueries({ queryKey: ['dashboard'] });
      void qc.invalidateQueries({ queryKey: ['reminders'] });
    },
    onError: (err) => {
      setActionNotice(null);
      setActionError(
        err instanceof Error ? err.message : 'Could not update reminder. Please try again.'
      );
    },
  });

  if (isLoading) {
    return (
      <div className="space-y-4">
        <div className="h-10 w-64 animate-pulse rounded-xl bg-courtyard" />
        <div className="grid gap-4 md:grid-cols-2">
          <div className="h-52 animate-pulse rounded-2xl bg-courtyard" />
          <div className="h-52 animate-pulse rounded-2xl bg-courtyard" />
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <Card role="alert" className="p-8 text-center">
        <p className="text-sm text-clay-red">
          Could not load your dashboard. Please check your connection and try again.
        </p>
        <Button className="mt-4" variant="outline" onClick={() => void refetch()}>
          Retry
        </Button>
      </Card>
    );
  }

  const greetingHour = new Date().getHours();
  const greeting =
    greetingHour < 12 ? 'Good morning' : greetingHour < 17 ? 'Good afternoon' : 'Good evening';

  return (
    <div className="space-y-7">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-tulsi">
            {data.family_name}
          </p>
          <h1 className="font-display mt-1 text-3xl font-semibold text-ink sm:text-4xl">
            {greeting}, {user?.family_space.display_name}
          </h1>
          <p className="mt-1 text-sm text-ink-muted">
            A calm place to notice who might love hearing from you today.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Link to="/relatives">
            <Button variant="outline">
              <UserPlus className="h-4 w-4" />
              Add relative
            </Button>
          </Link>
          <Link to="/reminders">
            <Button>
              <Bell className="h-4 w-4" />
              New reminder
            </Button>
          </Link>
        </div>
      </div>

      {/* Source-Cited Multilingual Memory Search */}
      <Card className="p-4 sm:p-5">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-muted" />
          <Input
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search approved memories & notes (English, Hindi, Marathi, Hinglish)..."
            aria-label="Search approved memories and notes"
            className="pl-10 pr-10"
          />
          {searchQuery && (
            <button
              type="button"
              aria-label="Clear search"
              onClick={() => setSearchQuery('')}
              className="absolute right-2 top-1/2 inline-flex h-8 w-8 -translate-y-1/2 cursor-pointer items-center justify-center rounded-md text-ink-muted hover:bg-courtyard hover:text-ink"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>
        {trimmedSearch.length >= 2 && (
          <div className="mt-3 space-y-2">
            {searchLoading ? (
              <p className="text-xs text-ink-muted">Searching your private Aangan...</p>
            ) : searchError ? (
              <p role="alert" className="text-xs text-clay-red">
                Search is temporarily unavailable. Please try again in a moment.
              </p>
            ) : searchResults.length === 0 ? (
              <p className="text-xs text-ink-muted">
                No approved memories or notes match &ldquo;{trimmedSearch}&rdquo;.
              </p>
            ) : (
              <ul className="space-y-2">
                {searchResults.slice(0, 8).map((hit) => (
                  <li key={`${hit.kind}-${hit.id}`}>
                    <Link
                      to={`/relatives/${hit.relative_id}`}
                      className="block rounded-xl border border-line bg-ivory/60 px-3.5 py-2.5 text-xs transition-colors hover:border-tulsi/40"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-semibold text-ink">{hit.relative_name}</span>
                        <Badge tone={hit.kind === 'approved_memory' ? 'tulsi' : 'neutral'}>
                          {hit.kind === 'approved_memory' ? hit.category ?? 'Memory' : 'Note'}
                        </Badge>
                      </div>
                      <p className="mt-1 text-sm text-ink">{hit.content}</p>
                      {hit.source_note_preview && (
                        <p className="mt-1 text-[11px] text-ink-muted">
                          Source: &ldquo;{hit.source_note_preview}&rdquo;
                        </p>
                      )}
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </Card>

      {/* Upcoming Indian Festivals (calm seasonal prompt, zero spam) */}
      {upcomingFestivals.length > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-line bg-surface px-5 py-3.5">
          <div className="flex items-start gap-2.5 text-sm">
            <CalendarHeart className="mt-0.5 h-4 w-4 shrink-0 text-terracotta" />
            <div>
              <p className="font-medium text-ink">
                {upcomingFestivals[0].name}{' '}
                <span className="text-xs font-normal text-ink-muted">
                  in {upcomingFestivals[0].daysUntil} {upcomingFestivals[0].daysUntil === 1 ? 'day' : 'days'}
                  {upcomingFestivals[0].approximate ? ' (approx.)' : ''}
                </span>
              </p>
              <p className="text-xs text-ink-muted">{upcomingFestivals[0].greetingHint}</p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <a
              href={`https://wa.me/?text=${encodeURIComponent(upcomingFestivals[0].greetingHint)}`}
              target="_blank"
              rel="noreferrer"
              className="inline-flex min-h-[34px] items-center gap-1.5 rounded-lg bg-tulsi px-3 text-xs font-medium text-white hover:opacity-95"
            >
              <MessageCircle className="h-3.5 w-3.5" />
              Wish on WhatsApp
            </a>
            <a
              href={googleCalendarEventUrl({
                title: upcomingFestivals[0].name,
                start: upcomingFestivals[0].date,
                allDay: true,
                details: upcomingFestivals[0].greetingHint,
              })}
              target="_blank"
              rel="noreferrer"
              className="inline-flex min-h-[34px] items-center gap-1.5 rounded-lg border border-line-strong bg-surface px-2.5 text-xs font-medium text-ink hover:bg-courtyard"
            >
              <CalendarPlus className="h-3.5 w-3.5" />
              Google Cal
            </a>
            <Button
              size="sm"
              variant="outline"
              onClick={() =>
                downloadSingleIcs({
                  uid: `aangan-fest-${upcomingFestivals[0].id}@aangan.app`,
                  title: upcomingFestivals[0].name,
                  start: upcomingFestivals[0].date,
                  allDay: true,
                  details: upcomingFestivals[0].greetingHint,
                })
              }
            >
              <Download className="h-3.5 w-3.5" />
              .ics
            </Button>
          </div>
        </div>
      )}

      {/* Pending memories banner (gentle, non-guilt) */}
      {actionError && (
        <div role="alert" className="rounded-xl bg-clay-red-soft px-4 py-2.5 text-sm text-clay-red">
          {actionError}
        </div>
      )}
      {actionNotice && (
        <div role="status" aria-live="polite" className="rounded-xl bg-tulsi-soft/80 px-4 py-2.5 text-sm text-tulsi">
          {actionNotice}
        </div>
      )}
      {data.pending_memory_count > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-terracotta/25 bg-terracotta-soft/55 px-5 py-3.5">
          <div className="flex items-center gap-2.5 text-sm text-ink">
            <Sparkles className="h-4 w-4 text-terracotta" />
            <span>
              You have <strong>{data.pending_memory_count}</strong> proposed{' '}
              {data.pending_memory_count === 1 ? 'memory' : 'memories'} waiting for your review.
            </span>
          </div>
          <Link to="/relatives">
            <Button size="sm" variant="accent">
              Review in profiles
            </Button>
          </Link>
        </div>
      )}

      {data.total_relatives === 0 ? (
        <EmptyState
          icon={<UserPlus className="h-6 w-6" />}
          title="Your Aangan is quiet right now"
          description="Add a few close relatives—parents, grandparents, siblings, or cousins—to start building your family tree and gentle reminders."
          action={
            <div className="flex flex-wrap justify-center gap-3">
              <Link to="/relatives">
                <Button>Add your first relative</Button>
              </Link>
              <Link to="/onboarding">
                <Button variant="outline">Load [DEMO] sample family</Button>
              </Link>
            </div>
          }
        />
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          {/* Left 2 Columns */}
          <div className="min-w-0 space-y-6 lg:col-span-2">
            {/* Due & Upcoming Reminders */}
            <Card className="p-5 sm:p-6">
              <div className="mb-4 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Bell className="h-4 w-4 text-tulsi" />
                  <h2 className="font-display text-2xl font-semibold text-ink">
                    Gentle Reminders
                  </h2>
                </div>
                <Link
                  to="/reminders"
                  className="inline-flex items-center gap-1 text-xs font-medium text-tulsi hover:underline"
                >
                  View all <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>

              {data.due_reminders.length === 0 && data.upcoming_reminders.length === 0 ? (
                <p className="rounded-xl bg-courtyard/60 px-4 py-5 text-sm text-ink-muted">
                  No active reminders yet. Set a gentle recurring nudge on any relative’s profile.
                </p>
              ) : (
                <div className="space-y-2.5">
                  {[...data.due_reminders, ...data.upcoming_reminders.slice(0, 3)].map((rem) => (
                    <div
                      key={rem.id}
                      className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-line bg-ivory/60 px-4 py-3"
                    >
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <Link
                            to={`/relatives/${rem.relative_id}`}
                            className="text-sm font-semibold text-ink hover:text-tulsi hover:underline"
                          >
                            {rem.relative_name}
                          </Link>
                          <Badge tone={rem.is_overdue ? 'terracotta' : rem.is_due ? 'tulsi' : 'neutral'}>
                            {rem.is_overdue ? 'Ready when you are' : formatDueDate(rem.next_due_at)}
                          </Badge>
                        </div>
                        <p className="mt-0.5 text-sm text-ink">{rem.title}</p>
                        {rem.context_note && (
                          <p className="mt-0.5 text-xs text-ink-muted">{rem.context_note}</p>
                        )}
                      </div>

                      <div className="flex items-center gap-2">
                        <Link to={`/relatives/${rem.relative_id}`}>
                          <Button size="sm" variant="outline">
                            Prepare
                          </Button>
                        </Link>
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => completeReminder.mutate(rem.id)}
                          disabled={completeReminder.isPending}
                          aria-label={`Mark reminder for ${rem.relative_name ?? 'relative'} contacted`}
                          title="Mark contacted"
                        >
                          <CheckCircle2 className="h-4 w-4 text-tulsi" />
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>

            {/* Reconnect Suggestions */}
            <Card className="p-5 sm:p-6">
              <div className="mb-4 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Clock className="h-4 w-4 text-terracotta" />
                  <h2 className="font-display text-2xl font-semibold text-ink">
                    Haven’t caught up lately
                  </h2>
                </div>
                <Link
                  to="/relatives"
                  className="inline-flex items-center gap-1 text-xs font-medium text-tulsi hover:underline"
                >
                  All relatives <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
              {data.reconnect_suggestions.length === 0 ? (
                <p className="rounded-xl bg-courtyard/60 px-4 py-5 text-sm text-ink-muted">
                  You’ve checked in with everyone recently. Warm moments, at your own pace.
                </p>
              ) : (
                <div className="grid gap-3 sm:grid-cols-2">
                  {data.reconnect_suggestions.map((rel) => (
                    <Link
                      key={rel.id}
                      to={`/relatives/${rel.id}`}
                      className="group flex items-center gap-3 rounded-xl border border-line bg-surface p-3.5 transition-colors hover:border-tulsi/40 hover:bg-tulsi-soft/30"
                    >
                      <Avatar name={rel.full_name} size="md" />
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-semibold text-ink group-hover:text-tulsi">
                          {rel.full_name}
                        </p>
                        <p className="truncate text-xs text-ink-muted">
                          {relationshipDisplay(rel)}
                        </p>
                        <p className="mt-0.5 text-[11px] text-ink-muted">
                          Last note: {formatRelativeDate(rel.last_contacted_at)}
                        </p>
                      </div>
                    </Link>
                  ))}
                </div>
              )}
            </Card>
          </div>

          {/* Right Column */}
          <div className="min-w-0 space-y-6">
            {/* Important Dates */}
            <Card className="p-5">
              <div className="mb-3 flex items-center gap-2">
                <CalendarHeart className="h-4 w-4 text-terracotta" />
                <h2 className="font-display text-xl font-semibold text-ink">Important Dates</h2>
              </div>
              {data.important_dates.length === 0 ? (
                <p className="text-xs text-ink-muted">
                  Add birthdays or anniversaries on a relative’s profile to keep them close.
                </p>
              ) : (
                <ul className="space-y-2.5">
                  {data.important_dates.map((d) => (
                    <li
                      key={d.id}
                      className="flex items-center justify-between gap-2 rounded-xl bg-courtyard/55 px-3 py-2.5"
                    >
                      <div className="min-w-0">
                        <Link
                          to={`/relatives/${d.relative_id}`}
                          className="block truncate text-sm font-medium text-ink hover:text-tulsi hover:underline"
                        >
                          {d.title}
                        </Link>
                        <span className="text-xs text-ink-muted">
                          {formatShortDate(d.date_value)}
                        </span>
                      </div>
                      <Badge tone={d.days_until !== null && d.days_until <= 7 ? 'terracotta' : 'neutral'}>
                        {d.days_until === 0 ? 'Today' : `${d.days_until}d`}
                      </Badge>
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            {/* Recent Interactions */}
            <Card className="p-5">
              <div className="mb-3 flex items-center gap-2">
                <MessageSquarePlus className="h-4 w-4 text-tulsi" />
                <h2 className="font-display text-xl font-semibold text-ink">Recent Notes</h2>
              </div>
              {data.recent_notes.length === 0 ? (
                <p className="text-xs text-ink-muted">
                  After a call, open a relative’s profile to jot down a short typed or voice note.
                </p>
              ) : (
                <ul className="space-y-3">
                  {data.recent_notes.map((n) => (
                    <li key={n.id} className="border-b border-line pb-2.5 last:border-0 last:pb-0">
                      <div className="flex items-center justify-between gap-2">
                        <Link
                          to={`/relatives/${n.relative_id}`}
                          className="text-xs font-semibold text-tulsi hover:underline"
                        >
                          {n.relative_name}
                        </Link>
                        <span className="text-[11px] text-ink-muted">
                          {formatRelativeDate(n.created_at)}
                        </span>
                      </div>
                      <p className="mt-1 line-clamp-2 text-xs text-ink-muted">{n.content}</p>
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            {/* Subtle Sarvam status indicator */}
            <div className="rounded-2xl border border-line bg-courtyard/50 px-4 py-3 text-xs text-ink-muted">
              {data.sarvam_configured ? (
                <span>
                  <strong className="text-tulsi">Sarvam AI connected:</strong> Saaras v4 voice
                  notes, Sarvam 105B memory proposals, and Bulbul v4 Flash playback are active.
                </span>
              ) : (
                <span>
                  <strong>Offline fallback mode:</strong> Typing, grounded draft memories, and
                  device voice playback work cleanly. Add <code>SARVAM_API_KEY</code> on the server
                  to enable live Sarvam AI models.
                </span>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
