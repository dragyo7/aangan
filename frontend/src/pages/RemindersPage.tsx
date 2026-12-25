import { useState, type FormEvent } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { CalendarPlus, Bell, CheckCircle2, Pause, Play, Plus, Trash2 } from 'lucide-react';
import { googleCalendarUrl } from '../lib/share';
import { api } from '../lib/api';
import type { Relative, Reminder, ReminderCadence } from '../types/api';
import { formatDueDate } from '../lib/utils';
import { Badge, Button, Card, Dialog, EmptyState, Input, Label, Select, Textarea } from '../components/ui';

function localDateTimeInputValue(): string {
  const d = new Date();
  d.setMinutes(0, 0, 0);
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export function RemindersPage() {
  const qc = useQueryClient();
  const [filter, setFilter] = useState<'all' | 'due' | 'paused'>('all');
  const [open, setOpen] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const [relativeId, setRelativeId] = useState('');
  const [title, setTitle] = useState('');
  const [contextNote, setContextNote] = useState('');
  const [cadence, setCadence] = useState<ReminderCadence>('weekly');
  const [nextDue, setNextDue] = useState(localDateTimeInputValue);

  const { data: reminders = [], isLoading, error, refetch } = useQuery({
    queryKey: ['reminders'],
    queryFn: () => api.get<Reminder[]>('/api/v1/reminders'),
  });

  const { data: relatives = [] } = useQuery({
    queryKey: ['relatives'],
    queryFn: () => api.get<Relative[]>('/api/v1/relatives'),
  });

  const nonSelf = relatives.filter((r) => !r.is_self);

  const refresh = () => {
    void qc.invalidateQueries({ queryKey: ['reminders'] });
    void qc.invalidateQueries({ queryKey: ['dashboard'] });
  };

  const createMut = useMutation({
    mutationFn: () =>
      api.post('/api/v1/reminders', {
        relative_id: relativeId || nonSelf[0]?.id,
        title: title.trim(),
        context_note: contextNote.trim() || undefined,
        cadence,
        next_due_at: new Date(nextDue).toISOString(),
      }),
    onSuccess: () => {
      setActionError(null);
      refresh();
      setOpen(false);
      setTitle('');
      setContextNote('');
    },
    onError: (err) => setActionError(err instanceof Error ? err.message : 'Could not create reminder.'),
  });

  const togglePause = useMutation({
    mutationFn: (r: Reminder) => api.patch(`/api/v1/reminders/${r.id}`, { is_paused: !r.is_paused }),
    onSuccess: () => { setActionError(null); refresh(); },
    onError: (err) => setActionError(err instanceof Error ? err.message : 'Could not update reminder.'),
  });

  const completeMut = useMutation({
    mutationFn: (id: string) => api.post(`/api/v1/reminders/${id}/complete`),
    onSuccess: () => { setActionError(null); refresh(); },
    onError: (err) => setActionError(err instanceof Error ? err.message : 'Could not complete reminder.'),
  });

  const deleteMut = useMutation({
    mutationFn: (id: string) => api.del(`/api/v1/reminders/${id}`),
    onSuccess: () => { setActionError(null); refresh(); },
    onError: (err) => setActionError(err instanceof Error ? err.message : 'Could not delete reminder.'),
  });

  const visible = reminders.filter((r) => {
    if (filter === 'due') return r.is_due && !r.is_paused;
    if (filter === 'paused') return r.is_paused;
    return true;
  });

  const handleCreate = (e: FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !(relativeId || nonSelf[0]?.id)) return;
    createMut.mutate();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-semibold text-ink sm:text-4xl">Reminders</h1>
          <p className="mt-1 text-sm text-ink-muted">
            Deterministic, contextual nudges—pause anytime with zero guilt.
          </p>
        </div>
        <Button onClick={() => setOpen(true)} disabled={nonSelf.length === 0}>
          <Plus className="h-4 w-4" />
          New reminder
        </Button>
      </div>

      <div className="flex flex-wrap gap-2" role="group" aria-label="Filter reminders">
        {(['all', 'due', 'paused'] as const).map((tab) => (
          <button
            key={tab}
            type="button"
            aria-pressed={filter === tab}
            onClick={() => setFilter(tab)}
            className={`cursor-pointer rounded-full px-4 py-1.5 text-sm font-medium capitalize transition-colors ${
              filter === tab
                ? 'bg-tulsi text-white'
                : 'border border-line bg-surface text-ink-muted hover:text-ink'
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      {actionError && (
        <div role="alert" className="rounded-xl bg-clay-red-soft px-4 py-2.5 text-sm text-clay-red">
          {actionError}
        </div>
      )}

      {isLoading ? (
        <div className="h-48 animate-pulse rounded-2xl bg-courtyard" />
      ) : error ? (
        <Card role="alert" className="p-8 text-center">
          <p className="text-sm text-clay-red">Could not load your reminders. Please try again.</p>
          <Button className="mt-4" variant="outline" onClick={() => void refetch()}>
            Retry
          </Button>
        </Card>
      ) : visible.length === 0 ? (
        <EmptyState
          icon={<Bell className="h-6 w-6" />}
          title="No reminders here"
          description="Set a recurring weekly or monthly check-in with someone you care about."
          action={
            nonSelf.length > 0 ? (
              <Button onClick={() => setOpen(true)}>Create reminder</Button>
            ) : (
              <Link to="/relatives">
                <Button>Add a relative first</Button>
              </Link>
            )
          }
        />
      ) : (
        <div className="space-y-3">
          {visible.map((rem) => (
            <Card key={rem.id} className="flex flex-wrap items-center justify-between gap-4 p-5">
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <Link
                    to={`/relatives/${rem.relative_id}`}
                    className="font-display text-xl font-semibold text-ink hover:text-tulsi hover:underline"
                  >
                    {rem.relative_name}
                  </Link>
                  <Badge tone={rem.is_paused ? 'neutral' : rem.is_overdue ? 'terracotta' : rem.is_due ? 'tulsi' : 'neutral'}>
                    {rem.is_paused ? 'Paused' : formatDueDate(rem.next_due_at)}
                  </Badge>
                  <Badge tone="neutral">{rem.cadence}</Badge>
                </div>
                <p className="mt-1 text-sm font-medium text-ink">{rem.title}</p>
                {rem.context_note && (
                  <p className="mt-0.5 text-xs text-ink-muted">{rem.context_note}</p>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-2">
                {!rem.is_paused && (
                  <Button size="sm" onClick={() => completeMut.mutate(rem.id)}>
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    Mark contacted
                  </Button>
                )}
                {!rem.is_paused && (
                  <a
                    href={googleCalendarUrl(rem)}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-line-strong bg-surface px-3 text-xs font-medium text-ink hover:bg-courtyard"
                  >
                    <CalendarPlus className="h-3.5 w-3.5" />
                    Add to Google Calendar
                  </a>
                )}
                <Button size="sm" variant="outline" onClick={() => togglePause.mutate(rem)}>
                  {rem.is_paused ? <Play className="h-3.5 w-3.5" /> : <Pause className="h-3.5 w-3.5" />}
                  {rem.is_paused ? 'Resume' : 'Pause'}
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  aria-label="Delete reminder"
                  onClick={() => deleteMut.mutate(rem.id)}
                >
                  <Trash2 className="h-4 w-4 text-ink-muted hover:text-clay-red" />
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Dialog
        open={open}
        onOpenChange={setOpen}
        title="Create a gentle reminder"
        description="Add a bit of context so the reminder feels meaningful when it arrives."
      >
        <form onSubmit={handleCreate} className="space-y-4">
          <div>
            <Label htmlFor="rem-rel">Relative</Label>
            <Select
              id="rem-rel"
              value={relativeId || nonSelf[0]?.id || ''}
              onChange={(e) => setRelativeId(e.target.value)}
            >
              {nonSelf.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.full_name}
                </option>
              ))}
            </Select>
          </div>
          <div>
            <Label htmlFor="rem-title">Reminder title</Label>
            <Input
              id="rem-title"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Sunday evening call with Dadi ji"
            />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <Label htmlFor="rem-cadence">Cadence</Label>
              <Select
                id="rem-cadence"
                value={cadence}
                onChange={(e) => setCadence(e.target.value as ReminderCadence)}
              >
                <option value="once">One time</option>
                <option value="daily">Daily</option>
                <option value="weekly">Weekly</option>
                <option value="biweekly">Every 2 weeks</option>
                <option value="monthly">Monthly</option>
                <option value="quarterly">Every 3 months</option>
                <option value="yearly">Yearly</option>
              </Select>
            </div>
            <div>
              <Label htmlFor="rem-due">Next due</Label>
              <Input
                id="rem-due"
                type="datetime-local"
                required
                value={nextDue}
                onChange={(e) => setNextDue(e.target.value)}
              />
            </div>
          </div>
          <div>
            <Label htmlFor="rem-ctx">Helpful context (optional)</Label>
            <Textarea
              id="rem-ctx"
              rows={2}
              value={contextNote}
              onChange={(e) => setContextNote(e.target.value)}
              placeholder="Ask about physiotherapy, festival plans, or that new book..."
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="ghost" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={createMut.isPending}>
              {createMut.isPending ? 'Saving...' : 'Save reminder'}
            </Button>
          </div>
        </form>
      </Dialog>
    </div>
  );
}
