import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link2, Link2Off, Sparkles } from 'lucide-react';
import { api } from '../lib/api';
import { useAuth } from '../lib/auth';
import type { ElderLink, VoiceStatus } from '../types/api';
import { formatDateTime } from '../lib/utils';
import { Badge, Button, Card } from '../components/ui';
import { PrivacyCard } from '../components/PrivacyCard';

export function SettingsPage() {
  const { user, config } = useAuth();
  const qc = useQueryClient();

  const { data: voiceStatus } = useQuery({
    queryKey: ['voice-status'],
    queryFn: () => api.get<VoiceStatus>('/api/v1/voice/status'),
  });

  const { data: elderLinks = [] } = useQuery({
    queryKey: ['elder-links'],
    queryFn: () => api.get<ElderLink[]>('/api/v1/elder-links'),
  });

  const revokeMut = useMutation({
    mutationFn: (id: string) => api.post(`/api/v1/elder-links/${id}/revoke`),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ['elder-links'] }),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl font-semibold text-ink sm:text-4xl">
          Settings &amp; Privacy
        </h1>
        <p className="mt-1 text-sm text-ink-muted">
          Manage your private space, inspect AI provider status, and revoke shared elder links anytime.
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
              <div className="flex justify-between">
                <dt className="text-ink-muted">Translation</dt>
                <dd className="font-mono text-ink">{voiceStatus.translate_model}</dd>
              </div>
            </dl>
          )}
        </Card>
      </div>

      {/* Shared Elder Links */}
      <Card className="p-5 sm:p-6">
        <div className="mb-3 flex items-center gap-2">
          <Link2 className="h-4 w-4 text-tulsi" />
          <h2 className="font-display text-2xl font-semibold text-ink">Shared Elder Links</h2>
        </div>
        {elderLinks.length === 0 ? (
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
                  </p>
                </div>
                {lnk.is_active && (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => revokeMut.mutate(lnk.id)}
                    disabled={revokeMut.isPending}
                  >
                    <Link2Off className="h-3.5 w-3.5 text-clay-red" />
                    Revoke link
                  </Button>
                )}
              </div>
            ))}
          </div>
        )}
      </Card>

      <PrivacyCard />
    </div>
  );
}
