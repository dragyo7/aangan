import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, Calendar, Copy, Download, Link2, Link2Off, RefreshCw, Sparkles, Trash2 } from 'lucide-react';
import { api } from '../lib/api';
import { useAuth } from '../lib/auth';
import { copyTextSafely } from '../lib/share';
import type { ElderLink, VoiceStatus } from '../types/api';
import { formatDateTime } from '../lib/utils';
import { Badge, Button, Card, Dialog, Input, Label } from '../components/ui';
import { PrivacyCard } from '../components/PrivacyCard';

export function SettingsPage() {
  const { user, config, logout } = useAuth();
  const qc = useQueryClient();
  const navigate = useNavigate();

  const [deleteOpen, setDeleteOpen] = useState(false);
  const [confirmText, setConfirmText] = useState('');
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [revokeError, setRevokeError] = useState<string | null>(null);
  const [exportBusy, setExportBusy] = useState(false);
  const [exportMessage, setExportMessage] = useState<string | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);
  const [freshCalUrl, setFreshCalUrl] = useState<string | null>(null);
  const [calCopied, setCalCopied] = useState(false);

  const { data: calStatus, refetch: refetchCal } = useQuery({
    queryKey: ['calendar-feed'],
    queryFn: () =>
      api.get<{
        enabled: boolean;
        created_at: string | null;
        revoked_at: string | null;
        last_accessed_at: string | null;
      }>('/api/v1/calendar'),
  });

  const rotateCalMut = useMutation({
    mutationFn: () => api.post<{ feed_url: string }>('/api/v1/calendar/rotate'),
    onSuccess: (res) => {
      setFreshCalUrl(res.feed_url);
      setCalCopied(false);
      void refetchCal();
    },
  });

  const revokeCalMut = useMutation({
    mutationFn: () => api.del('/api/v1/calendar'),
    onSuccess: () => {
      setFreshCalUrl(null);
      void refetchCal();
    },
  });

  const handleExport = async () => {
    setExportBusy(true);
    setExportError(null);
    setExportMessage(null);
    try {
      const payload = await api.get<Record<string, unknown>>('/api/v1/auth/export');
      const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `aangan-export-${new Date().toISOString().slice(0, 10)}.json`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      setExportMessage('Your family data export has been downloaded.');
    } catch (err) {
      setExportError(err instanceof Error ? err.message : 'Could not export your data.');
    } finally {
      setExportBusy(false);
    }
  };

  const { data: voiceStatus, isError: voiceError, refetch: refetchVoice } = useQuery({
    queryKey: ['voice-status'],
    queryFn: () => api.get<VoiceStatus>('/api/v1/voice/status'),
  });

  const [linksLimit, setLinksLimit] = useState(50);

  const {
    data: linksPage,
    isLoading: linksLoading,
    isFetching: linksFetching,
    isError: linksError,
    refetch: refetchLinks,
  } = useQuery({
    queryKey: ['elder-links', linksLimit],
    queryFn: () => api.getPage<ElderLink>(`/api/v1/elder-links?limit=${linksLimit}&offset=0`),
  });
  const elderLinks = linksPage?.items ?? [];
  const totalElderLinks = linksPage?.totalCount ?? elderLinks.length;

  const revokeMut = useMutation({
    mutationFn: (id: string) => api.post(`/api/v1/elder-links/${id}/revoke`),
    onSuccess: () => {
      setRevokeError(null);
      void qc.invalidateQueries({ queryKey: ['elder-links'] });
    },
    onError: (err) => setRevokeError(err instanceof Error ? err.message : 'Could not revoke link.'),
  });

  const deleteAllMut = useMutation({
    mutationFn: () => api.del('/api/v1/auth/me'),
    onSuccess: async () => {
      setDeleteOpen(false);
      await logout(true);
      navigate('/auth', { replace: true });
    },
    onError: (err) => setDeleteError(err instanceof Error ? err.message : 'Could not delete your data.'),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl font-semibold text-ink sm:text-4xl">
          Settings &amp; Privacy
        </h1>
        <p className="mt-1 text-sm text-ink-muted">
          Manage your private space, inspect AI provider status, revoke shared elder links, or delete your data anytime.
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card className="p-5 sm:p-6">
          <h2 className="font-display text-2xl font-semibold text-ink">Family Space</h2>
          <dl className="mt-4 space-y-2.5 text-sm">
            <div className="flex justify-between gap-4 border-b border-line pb-2">
              <dt className="text-ink-muted">Space</dt>
              <dd className="font-medium text-ink">{user?.family_space.family_name}</dd>
            </div>
            <div className="flex justify-between gap-4 border-b border-line pb-2">
              <dt className="text-ink-muted">Display name</dt>
              <dd className="font-medium text-ink">{user?.family_space.display_name}</dd>
            </div>
            <div className="flex justify-between gap-4 border-b border-line pb-2">
              <dt className="text-ink-muted">Account</dt>
              <dd className="font-medium text-ink">{user?.email}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-ink-muted">Auth provider</dt>
              <dd>
                <Badge tone="tulsi">{config?.auth_mode === 'supabase' ? 'Supabase Auth' : 'Local Dev Auth'}</Badge>
              </dd>
            </div>
          </dl>
        </Card>

        <Card className="p-5 sm:p-6">
          <h2 className="flex items-center gap-2 font-display text-2xl font-semibold text-ink">
            <Sparkles className="h-5 w-5 text-terracotta" />
            Sarvam AI Status
          </h2>
          {voiceError ? (
            <div role="alert" className="mt-3 flex items-center justify-between gap-2 rounded-xl bg-clay-red-soft px-3.5 py-2.5 text-xs text-clay-red">
              <span>Could not reach AI status endpoint.</span>
              <Button size="sm" variant="outline" onClick={() => void refetchVoice()}>
                <RefreshCw className="h-3.5 w-3.5" />
                Retry
              </Button>
            </div>
          ) : (
            <>
              <p className="mt-2 text-xs text-ink-muted">
                {voiceStatus?.message ?? 'Checking backend provider configuration...'}
              </p>
              {voiceStatus && (
                <dl className="mt-4 space-y-2 text-xs">
                  <div className="flex justify-between border-b border-line pb-1.5">
                    <dt className="text-ink-muted">Speech-to-Text</dt>
                    <dd className="font-mono text-ink">{voiceStatus.stt_model}</dd>
                  </div>
                  <div className="flex justify-between border-b border-line pb-1.5">
                    <dt className="text-ink-muted">Memory &amp; Starters LLM</dt>
                    <dd className="font-mono text-ink">{voiceStatus.llm_model}</dd>
                  </div>
                  <div className="flex justify-between border-b border-line pb-1.5">
                    <dt className="text-ink-muted">Elder Voice Playback</dt>
                    <dd className="font-mono text-ink">{voiceStatus.tts_model}</dd>
                  </div>
                  <div className="flex justify-between gap-3">
                    <dt className="text-ink-muted">Greeting Translation</dt>
                    <dd className="text-right font-mono text-ink">
                      {voiceStatus.translate_model}
                    </dd>
                  </div>
                </dl>
              )}
            </>
          )}
        </Card>
      </div>

      {/* Shared Elder Links */}
      <Card className="p-5 sm:p-6">
        <div className="mb-3 flex items-center gap-2">
          <Link2 className="h-4 w-4 text-tulsi" />
          <h2 className="font-display text-2xl font-semibold text-ink">Shared Elder Links</h2>
        </div>
        {revokeError && (
          <div role="alert" className="mb-3 rounded-xl bg-clay-red-soft px-3.5 py-2 text-xs text-clay-red">
            {revokeError}
          </div>
        )}
        {linksLoading ? (
          <div className="h-20 animate-pulse rounded-xl bg-courtyard" />
        ) : linksError ? (
          <div role="alert" className="flex items-center justify-between gap-2 rounded-xl bg-clay-red-soft px-4 py-3 text-sm text-clay-red">
            <span>Could not load your shared elder links.</span>
            <Button size="sm" variant="outline" onClick={() => void refetchLinks()}>
              <RefreshCw className="h-3.5 w-3.5" />
              Retry
            </Button>
          </div>
        ) : elderLinks.length === 0 ? (
          <p className="text-sm text-ink-muted">
            No elder links have been generated yet. You can create one from any relative’s profile.
          </p>
        ) : (
          <div className="space-y-2.5">
            {elderLinks.map((lnk) => (
              <div
                key={lnk.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-line bg-ivory/60 px-4 py-3 text-sm"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold text-ink">{lnk.relative_name ?? 'Relative'}</span>
                    <Badge tone={lnk.is_active ? 'tulsi' : 'neutral'}>
                      {lnk.is_active ? 'Active' : lnk.revoked_at ? 'Revoked' : 'Expired'}
                    </Badge>
                  </div>
                  <p className="mt-0.5 truncate text-xs text-ink-muted">{lnk.display_message}</p>
                  <p className="text-[11px] text-ink-muted">
                    Expires: {formatDateTime(lnk.expires_at)} · Replies: {lnk.responses.length}
                    {lnk.last_accessed_at ? ` · Last opened: ${formatDateTime(lnk.last_accessed_at)}` : ''}
                  </p>
                </div>
                {lnk.is_active && (
                  <Button
                    size="sm"
                    variant="outline"
                    aria-label={`Revoke link for ${lnk.relative_name ?? 'relative'}`}
                    onClick={() => revokeMut.mutate(lnk.id)}
                    disabled={revokeMut.isPending}
                  >
                    <Link2Off className="h-3.5 w-3.5 text-clay-red" />
                    Revoke link
                  </Button>
                )}
              </div>
            ))}
            {elderLinks.length < totalElderLinks && (
              <div className="flex flex-wrap items-center justify-between gap-2 pt-2 text-xs text-ink-muted">
                <span>
                  Showing {elderLinks.length} of {totalElderLinks} links
                </span>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={linksFetching}
                  onClick={() => setLinksLimit((n) => n + 50)}
                >
                  {linksFetching ? 'Loading...' : 'Load more links'}
                </Button>
              </div>
            )}
          </div>
        )}
      </Card>

      <PrivacyCard />

      {/* Private Revocable Calendar Subscription (.ics) */}
      <Card className="p-5 sm:p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-xl">
            <h2 className="flex items-center gap-2 font-display text-2xl font-semibold text-ink">
              <Calendar className="h-5 w-5 text-tulsi" />
              Calendar Sync (.ics)
              <Badge tone={calStatus?.enabled ? 'tulsi' : 'neutral'}>
                {calStatus?.enabled ? 'Active' : 'Off'}
              </Badge>
            </h2>
            <p className="mt-1 text-xs leading-relaxed text-ink-muted">
              Subscribe in Google Calendar, Apple Calendar, or Outlook for birthdays, important dates,
              and call cadences. Private notes, medical memories, and phone numbers are never included.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              size="sm"
              variant="outline"
              disabled={rotateCalMut.isPending}
              onClick={() => rotateCalMut.mutate()}
            >
              {calStatus?.enabled ? 'Rotate link' : 'Create feed link'}
            </Button>
            {calStatus?.enabled && (
              <Button
                size="sm"
                variant="ghost"
                disabled={revokeCalMut.isPending}
                onClick={() => revokeCalMut.mutate()}
              >
                <Link2Off className="h-3.5 w-3.5 text-clay-red" />
                Revoke feed
              </Button>
            )}
          </div>
        </div>
        {freshCalUrl && (
          <div className="mt-4 space-y-2 rounded-xl border border-tulsi/25 bg-tulsi-soft/50 p-3.5">
            <Label htmlFor="ics-feed-url">Copy this subscription URL now (shown once)</Label>
            <div className="flex flex-wrap gap-2">
              <Input id="ics-feed-url" readOnly value={freshCalUrl} className="min-w-0 flex-1 bg-surface" />
              <Button
                size="sm"
                variant="outline"
                onClick={async () => {
                  const ok = await copyTextSafely(freshCalUrl);
                  setCalCopied(ok);
                }}
              >
                <Copy className="h-3.5 w-3.5" />
                {calCopied ? 'Copied' : 'Copy'}
              </Button>
            </div>
          </div>
        )}
      </Card>

      {/* Data Export */}
      <Card className="p-5 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="max-w-xl">
            <h2 className="flex items-center gap-2 font-display text-2xl font-semibold text-ink">
              <Download className="h-5 w-5 text-tulsi" />
              Export My Data
            </h2>
            <p className="mt-1 text-xs leading-relaxed text-ink-muted">
              Download a JSON copy of your family profiles, relationships, notes, memories,
              reminders, dates, and elder-link metadata anytime. Token hashes and secrets are never
              included.
            </p>
          </div>
          <Button variant="outline" loading={exportBusy} onClick={() => void handleExport()}>
            <Download className="h-4 w-4" />
            Download JSON
          </Button>
        </div>
        {exportMessage && (
          <p role="status" className="mt-3 rounded-xl bg-tulsi-soft px-3.5 py-2 text-xs text-tulsi">
            {exportMessage}
          </p>
        )}
        {exportError && (
          <p role="alert" className="mt-3 rounded-xl bg-clay-red-soft px-3.5 py-2 text-xs text-clay-red">
            {exportError}
          </p>
        )}
      </Card>

      {/* Danger Zone: Complete Data Deletion */}
      <Card className="border-clay-red/30 p-5 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="max-w-xl">
            <h2 className="flex items-center gap-2 font-display text-2xl font-semibold text-clay-red">
              <AlertTriangle className="h-5 w-5" />
              Delete All Family Data
            </h2>
            <p className="mt-1 text-xs leading-relaxed text-ink-muted">
              Permanently erases every relative, relationship link, reminder, note, memory, timeline
              event, and elder link owned by your account. This cannot be undone.
            </p>
          </div>
          <Button
            variant="danger"
            onClick={() => {
              setConfirmText('');
              setDeleteError(null);
              setDeleteOpen(true);
            }}
          >
            <Trash2 className="h-4 w-4" />
            Delete my data
          </Button>
        </div>
      </Card>

      <Dialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        title="Permanently delete all your Aangan data?"
        description="This immediately removes all relatives, relationships, notes, memories, reminders, important dates, and elder links. There is no undo."
      >
        <div className="space-y-4">
          <div>
            <Label htmlFor="delete-confirm-input">Type DELETE to confirm</Label>
            <Input
              id="delete-confirm-input"
              value={confirmText}
              onChange={(e) => setConfirmText(e.target.value)}
              placeholder="DELETE"
              autoComplete="off"
            />
          </div>
          {deleteError && (
            <p role="alert" className="rounded-xl bg-clay-red-soft px-3.5 py-2 text-xs text-clay-red">
              {deleteError}
            </p>
          )}
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setDeleteOpen(false)} disabled={deleteAllMut.isPending}>
              Cancel
            </Button>
            <Button
              variant="danger"
              disabled={confirmText !== 'DELETE' || deleteAllMut.isPending}
              onClick={() => deleteAllMut.mutate()}
            >
              {deleteAllMut.isPending ? 'Deleting...' : 'Confirm permanent deletion'}
            </Button>
          </div>
        </div>
      </Dialog>
    </div>
  );
}
