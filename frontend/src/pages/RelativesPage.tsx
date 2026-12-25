import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { MapPin, Network, Plus, Search, Sparkles, Users } from 'lucide-react';
import { api } from '../lib/api';
import type { Gender, Relative } from '../types/api';
import { formatRelativeDate, languageLabel, relationshipDisplay } from '../lib/utils';
import { Avatar, Badge, Button, Card, EmptyState, Input } from '../components/ui';
import { RelativeFormDialog } from '../components/RelativeFormDialog';

export function RelativesPage() {
  const qc = useQueryClient();
  const [search, setSearch] = useState('');
  const [dialogOpen, setDialogOpen] = useState(false);

  const { data: relatives = [], isLoading, error, refetch } = useQuery({
    queryKey: ['relatives'],
    queryFn: () => api.get<Relative[]>('/api/v1/relatives'),
  });

  const createMutation = useMutation({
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
    }) => api.post<Relative>('/api/v1/relatives', payload),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['relatives'] });
      void qc.invalidateQueries({ queryKey: ['tree'] });
      void qc.invalidateQueries({ queryKey: ['dashboard'] });
    },
  });

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return relatives;
    return relatives.filter((r) =>
      [r.full_name, r.nickname, r.city, relationshipDisplay(r)]
        .filter(Boolean)
        .some((v) => String(v).toLowerCase().includes(q))
    );
  }, [relatives, search]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-semibold text-ink sm:text-4xl">Family</h1>
          <p className="mt-1 text-sm text-ink-muted">
            Everyone in your private Aangan, with deterministic relationship labels.
          </p>
        </div>
        <div className="flex gap-2">
          <Link to="/tree">
            <Button variant="outline">
              <Network className="h-4 w-4" />
              Family tree
            </Button>
          </Link>
          <Button onClick={() => setDialogOpen(true)}>
            <Plus className="h-4 w-4" />
            Add relative
          </Button>
        </div>
      </div>

      <div className="relative max-w-md">
        <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-muted" />
        <Input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search by name, Rishta, or city..."
          className="pl-10"
          aria-label="Search relatives"
        />
      </div>

      {isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-40 animate-pulse rounded-2xl bg-courtyard" />
          ))}
        </div>
      ) : error ? (
        <Card role="alert" className="p-8 text-center">
          <p className="text-sm text-clay-red">Could not load your family list. Please try again.</p>
          <Button className="mt-4" variant="outline" onClick={() => void refetch()}>
            Retry
          </Button>
        </Card>
      ) : filtered.length === 0 ? (
        <EmptyState
          icon={<Users className="h-6 w-6" />}
          title={search ? 'No matching relatives' : 'Add your first relative'}
          description={
            search
              ? 'Try clearing your search filter.'
              : 'Start by adding parents, grandparents, siblings, or anyone you want to stay close to.'
          }
          action={!search ? <Button onClick={() => setDialogOpen(true)}>Add relative</Button> : undefined}
        />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {filtered.map((rel) => (
            <Link key={rel.id} to={`/relatives/${rel.id}`}>
              <Card className="flex h-full flex-col justify-between p-5 transition-all hover:border-tulsi/45 hover:shadow-[var(--shadow-lift)]">
                <div>
                  <div className="flex items-start gap-3">
                    <Avatar name={rel.full_name} highlight={rel.is_self} />
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <h2 className="truncate font-display text-xl font-semibold text-ink">
                          {rel.full_name}
                        </h2>
                        {rel.is_self && <Badge tone="tulsi">You</Badge>}
                      </div>
                      <p className="text-sm font-medium text-tulsi">
                        {relationshipDisplay(rel)}
                      </p>
                      {rel.derived_kinship?.confidence === 'ambiguous' && (
                        <span className="text-[11px] text-ochre">
                          Connect more details for an exact label
                        </span>
                      )}
                    </div>
                  </div>

                  <div className="mt-4 flex flex-wrap gap-2 text-xs text-ink-muted">
                    {rel.city && (
                      <span className="inline-flex items-center gap-1">
                        <MapPin className="h-3.5 w-3.5" />
                        {rel.city}
                      </span>
                    )}
                    <Badge tone="neutral">{languageLabel(rel.preferred_language).split(' ')[0]}</Badge>
                    {rel.pending_memory_count > 0 && (
                      <Badge tone="terracotta">
                        <Sparkles className="h-3 w-3" />
                        {rel.pending_memory_count} to review
                      </Badge>
                    )}
                  </div>
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-line pt-3 text-xs text-ink-muted">
                  <span>{rel.approved_memory_count} approved memories</span>
                  <span>{formatRelativeDate(rel.last_contacted_at)}</span>
                </div>
              </Card>
            </Link>
          ))}
        </div>
      )}

      <RelativeFormDialog
        open={dialogOpen}
        onOpenChange={setDialogOpen}
        onSubmit={async (payload) => {
          await createMutation.mutateAsync(payload);
        }}
      />
    </div>
  );
}
