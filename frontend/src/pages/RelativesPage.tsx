import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link, useSearchParams } from 'react-router-dom';
import { Download, MapPin, Network, Plus, Search, Smartphone, Sparkles, Upload, Users, X } from 'lucide-react';
import { api } from '../lib/api';
import {
  downloadVcfContacts,
  isContactPickerSupported,
  parseVcfContacts,
  pickPhoneContacts,
  type ParsedContact,
} from '../lib/vcard';
import type { Gender, Relative } from '../types/api';
import { formatRelativeDate, languageLabel, relationshipDisplay } from '../lib/utils';
import { Avatar, Badge, Button, Card, Dialog, EmptyState, Input } from '../components/ui';
import { RelativeFormDialog } from '../components/RelativeFormDialog';

export function RelativesPage() {
  const qc = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();
  const [search, setSearch] = useState('');
  const [dialogOpen, setDialogOpen] = useState(false);
  const [vcfOpen, setVcfOpen] = useState(false);
  const [vcfContacts, setVcfContacts] = useState<ParsedContact[]>([]);
  const [vcfSelected, setVcfSelected] = useState<Set<number>>(new Set());
  const [vcfBusy, setVcfBusy] = useState(false);
  const [vcfStatus, setVcfStatus] = useState<string | null>(null);
  const [pickerNotice, setPickerNotice] = useState<string | null>(null);
  const canPickContacts = isContactPickerSupported();

  const sharedSnippet = [
    searchParams.get('shared_title'),
    searchParams.get('shared_text'),
    searchParams.get('shared_url'),
  ]
    .filter((v): v is string => Boolean(v && v.trim()))
    .join(' — ')
    .trim();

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
        <div className="flex flex-wrap gap-2">
          {canPickContacts && (
            <Button
              variant="outline"
              onClick={async () => {
                setPickerNotice(null);
                try {
                  const picked = await pickPhoneContacts();
                  if (picked.length === 0) return;
                  const existingNames = new Set(relatives.map((r) => r.full_name.trim().toLowerCase()));
                  setVcfContacts(picked);
                  setVcfSelected(
                    new Set(
                      picked
                        .map((c, i) => (existingNames.has(c.full_name.trim().toLowerCase()) ? -1 : i))
                        .filter((i) => i >= 0)
                    )
                  );
                  setVcfStatus(null);
                  setVcfOpen(true);
                } catch {
                  setPickerNotice('Contact picker was cancelled or unavailable. You can import a .vcf file instead.');
                }
              }}
            >
              <Smartphone className="h-4 w-4" />
              Pick from phone
            </Button>
          )}
          <Button
            variant="outline"
            onClick={() => {
              setVcfContacts([]);
              setVcfSelected(new Set());
              setVcfStatus(null);
              setVcfOpen(true);
            }}
          >
            <Upload className="h-4 w-4" />
            Import .vcf
          </Button>
          {relatives.some((r) => !r.is_self) && (
            <Button
              variant="outline"
              onClick={() => {
                const n = downloadVcfContacts(relatives);
                setPickerNotice(n > 0 ? `Exported ${n} family contact(s) as .vcf.` : null);
              }}
            >
              <Download className="h-4 w-4" />
              Export .vcf
            </Button>
          )}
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

      {pickerNotice && (
        <p role="status" className="rounded-xl bg-tulsi-soft/60 px-4 py-2 text-xs text-tulsi">
          {pickerNotice}
        </p>
      )}

      {sharedSnippet && (
        <div className="flex flex-wrap items-start justify-between gap-3 rounded-2xl border border-tulsi/30 bg-tulsi-soft/55 px-4 py-3 text-sm">
          <div className="min-w-0 flex-1">
            <p className="font-semibold text-tulsi">Shared snippet ready to save as a note</p>
            <p className="mt-0.5 truncate text-xs text-ink-muted">&ldquo;{sharedSnippet}&rdquo;</p>
            <p className="mt-1 text-xs text-ink-muted">Tap any relative below to pre-fill their post-call note box.</p>
          </div>
          <button
            type="button"
            aria-label="Dismiss shared snippet"
            onClick={() => setSearchParams({}, { replace: true })}
            className="inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-md text-ink-muted hover:bg-surface"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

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
        <div className="aangan-stagger grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {filtered.map((rel) => (
            <Link
              key={rel.id}
              to={
                sharedSnippet
                  ? `/relatives/${rel.id}?prefill=${encodeURIComponent(sharedSnippet)}`
                  : `/relatives/${rel.id}`
              }
            >
              <Card interactive className="flex h-full flex-col justify-between p-5">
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

      {/* Opt-In Local vCard (.vcf) Contact Import Dialog */}
      <Dialog
        open={vcfOpen}
        onOpenChange={setVcfOpen}
        title="Import contacts (.vcf)"
        description="Contacts are read 100% locally in your browser. Only the entries you keep checked will be saved to your Aangan."
      >
        <div className="space-y-4">
          <input
            type="file"
            accept=".vcf,text/vcard"
            aria-label="Choose vCard file"
            onChange={async (e) => {
              const file = e.target.files?.[0];
              if (!file) return;
              const text = await file.text();
              const parsed = parseVcfContacts(text);
              const existingNames = new Set(relatives.map((r) => r.full_name.trim().toLowerCase()));
              setVcfContacts(parsed);
              // Auto-uncheck contacts that already exist in Aangan to avoid accidental duplicates.
              setVcfSelected(
                new Set(
                  parsed
                    .map((c, i) => (existingNames.has(c.full_name.trim().toLowerCase()) ? -1 : i))
                    .filter((i) => i >= 0)
                )
              );
              setVcfStatus(parsed.length === 0 ? 'No valid contacts found in that file.' : null);
            }}
            className="block w-full text-sm text-ink-muted file:mr-3 file:cursor-pointer file:rounded-lg file:border file:border-line file:bg-courtyard file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-ink"
          />

          {vcfContacts.length > 0 && (
            <ul className="max-h-56 space-y-2 overflow-y-auto pr-1 text-xs">
              {vcfContacts.map((c, idx) => (
                <li key={`${c.full_name}-${idx}`} className="flex items-start gap-2.5 rounded-lg border border-line bg-ivory/60 p-2.5">
                  <input
                    type="checkbox"
                    checked={vcfSelected.has(idx)}
                    onChange={() => {
                      setVcfSelected((prev) => {
                        const next = new Set(prev);
                        if (next.has(idx)) next.delete(idx);
                        else next.add(idx);
                        return next;
                      });
                    }}
                    className="mt-0.5 h-4 w-4 accent-tulsi"
                  />
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <p className="font-semibold text-ink">{c.full_name}</p>
                      {relatives.some((r) => r.full_name.trim().toLowerCase() === c.full_name.trim().toLowerCase()) && (
                        <Badge tone="neutral">Already in Aangan</Badge>
                      )}
                    </div>
                    <p className="text-ink-muted">
                      {[c.phone, c.city, c.birth_date].filter(Boolean).join(' · ') || 'Name only'}
                    </p>
                  </div>
                </li>
              ))}
            </ul>
          )}

          {vcfStatus && <p className="text-xs text-ink-muted">{vcfStatus}</p>}

          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setVcfOpen(false)} disabled={vcfBusy}>
              Close
            </Button>
            {vcfContacts.length > 0 && (
              <Button
                disabled={vcfBusy || vcfSelected.size === 0}
                onClick={async () => {
                  setVcfBusy(true);
                  let added = 0;
                  try {
                    for (const idx of Array.from(vcfSelected)) {
                      const c = vcfContacts[idx];
                      await createMutation.mutateAsync({
                        full_name: c.full_name,
                        gender: 'unspecified',
                        preferred_language: 'en-IN',
                        phone: c.phone ?? undefined,
                        email: c.email ?? undefined,
                        birth_date: c.birth_date,
                        city: c.city ?? undefined,
                      });
                      added += 1;
                    }
                    setVcfOpen(false);
                  } catch {
                    setVcfStatus(`Imported ${added} contact(s) before encountering an error.`);
                  } finally {
                    setVcfBusy(false);
                  }
                }}
              >
                {vcfBusy ? 'Importing...' : `Import ${vcfSelected.size} selected`}
              </Button>
            )}
          </div>
        </div>
      </Dialog>
    </div>
  );
}
