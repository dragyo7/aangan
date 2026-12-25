import { useState } from 'react';
import { Check, Pencil, Sparkles, X } from 'lucide-react';
import type { MemoryItem } from '../types/api';
import { cleanCategory } from '../lib/utils';
import { Badge, Button, Textarea } from './ui';

interface MemoryProposalListProps {
  proposals: MemoryItem[];
  onApprove: (id: string, content: string) => Promise<void>;
  onReject: (id: string) => Promise<void>;
  busyId?: string | null;
}

export function MemoryProposalList({ proposals, onApprove, onReject, busyId }: MemoryProposalListProps) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draftText, setDraftText] = useState('');

  if (proposals.length === 0) return null;

  const beginEdit = (item: MemoryItem) => {
    setEditingId(item.id);
    setDraftText(item.content);
  };

  const submitApprove = async (item: MemoryItem) => {
    const finalContent = editingId === item.id ? draftText.trim() : item.content;
    if (!finalContent) return;
    await onApprove(item.id, finalContent);
    if (editingId === item.id) setEditingId(null);
  };

  return (
    <div className="space-y-3">
      {proposals.map((item) => {
        const isEditing = editingId === item.id;
        const isBusy = busyId === item.id;
        return (
          <div
            key={item.id}
            aria-busy={isBusy || undefined}
            className="rounded-xl border border-terracotta/25 bg-terracotta-soft/45 p-4 transition-all duration-200"
          >
            <div className="mb-2 flex flex-wrap items-center gap-2">
              <Badge tone="terracotta">
                <Sparkles className="h-3 w-3" />
                {item.is_ai_generated ? `AI Proposal · ${item.provider}` : 'Draft from your note'}
              </Badge>
              <Badge tone="neutral">{cleanCategory(item.category)}</Badge>
              <span className="text-xs text-ink-muted">Needs your approval</span>
            </div>

            {isEditing ? (
              <Textarea
                rows={2}
                value={draftText}
                onChange={(e) => setDraftText(e.target.value)}
                aria-label="Edit proposed memory"
                className="mb-2 bg-surface"
              />
            ) : (
              <p className="text-sm font-medium text-ink">{item.content}</p>
            )}

            {item.source_note_preview && (
              <p className="mt-1.5 text-xs text-ink-muted">
                Source note: &ldquo;{item.source_note_preview}&rdquo;
              </p>
            )}

            {item.confidence_note && (
              <p
                className={`mt-1.5 rounded-lg px-2.5 py-1 text-xs ${
                  /negation|uncertain|tentative|verify|confirm/i.test(item.confidence_note)
                    ? 'bg-ochre-soft text-ochre'
                    : 'bg-courtyard/70 text-ink-muted'
                }`}
              >
                {item.confidence_note}
              </p>
            )}

            <div className="mt-3 flex flex-wrap items-center gap-2">
              <Button size="sm" onClick={() => submitApprove(item)} disabled={isBusy}>
                <Check className="h-3.5 w-3.5" />
                {isEditing ? 'Save & Approve' : 'Approve memory'}
              </Button>
              {isEditing ? (
                <Button size="sm" variant="ghost" onClick={() => setEditingId(null)} disabled={isBusy}>
                  Cancel
                </Button>
              ) : (
                <Button size="sm" variant="outline" onClick={() => beginEdit(item)} disabled={isBusy}>
                  <Pencil className="h-3.5 w-3.5" />
                  Edit
                </Button>
              )}
              <Button size="sm" variant="ghost" onClick={() => onReject(item.id)} disabled={isBusy}>
                <X className="h-3.5 w-3.5" />
                Reject
              </Button>
            </div>
          </div>
        );
      })}
    </div>
  );
}
