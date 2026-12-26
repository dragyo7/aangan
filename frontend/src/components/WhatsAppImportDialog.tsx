import { useMemo, useState } from 'react';
import { AlertTriangle, FileText } from 'lucide-react';
import {
  formatSelectedWhatsAppNote,
  parseWhatsAppExport,
  type WhatsAppMessage,
} from '../lib/whatsapp';
import { Badge, Button, Dialog, Label, Select } from './ui';

interface WhatsAppImportDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  relativeName: string;
  onImport: (formattedNote: string) => void;
}

const MAX_EXPORT_BYTES = 2 * 1024 * 1024; // 2 MB cap keeps browser parsing snappy

export function WhatsAppImportDialog({
  open,
  onOpenChange,
  relativeName,
  onImport,
}: WhatsAppImportDialogProps) {
  const [messages, setMessages] = useState<WhatsAppMessage[]>([]);
  const [senders, setSenders] = useState<string[]>([]);
  const [senderFilter, setSenderFilter] = useState('__all__');
  const [selectedIds, setSelectedIds] = useState<Set<number>>(new Set());
  const [skippedNoise, setSkippedNoise] = useState(0);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const visibleMessages = useMemo(() => {
    if (senderFilter === '__all__') return messages;
    return messages.filter((m) => m.sender === senderFilter);
  }, [messages, senderFilter]);

  const selectedCount = useMemo(
    () => visibleMessages.filter((m) => selectedIds.has(m.id)).length,
    [visibleMessages, selectedIds]
  );

  const reset = () => {
    setMessages([]);
    setSenders([]);
    setSenderFilter('__all__');
    setSelectedIds(new Set());
    setSkippedNoise(0);
    setStatusMsg(null);
  };

  const handleFile = async (file: File | undefined) => {
    if (!file) return;
    if (file.size > MAX_EXPORT_BYTES) {
      setStatusMsg('That file is over 2 MB. Export a chat without media to keep it compact.');
      return;
    }
    const text = await file.text();
    const parsed = parseWhatsAppExport(text, 200);
    setMessages(parsed.messages);
    setSenders(parsed.senders);
    setSenderFilter('__all__');
    setSkippedNoise(parsed.skippedNoise);
    // Pre-select nothing sensitive; let users pick up to the most recent 6 clean messages automatically.
    const initialIds = parsed.messages
      .filter((m) => !m.sensitiveWarning)
      .slice(-6)
      .map((m) => m.id);
    setSelectedIds(new Set(initialIds));
    setStatusMsg(
      parsed.messages.length === 0
        ? 'No readable messages found. Export a WhatsApp chat as .txt ("Without media").'
        : null
    );
  };

  const handleConfirm = () => {
    const chosen = visibleMessages.filter((m) => selectedIds.has(m.id));
    const formatted = formatSelectedWhatsAppNote(chosen);
    if (!formatted) return;
    onImport(formatted);
    reset();
    onOpenChange(false);
  };

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        if (!next) reset();
        onOpenChange(next);
      }}
      title={`Import WhatsApp chat for ${relativeName}`}
      description="Parsed 100% locally in your browser—full chat logs never leave your device. Pick only the snippets you want to turn into a note."
    >
      <div className="space-y-4">
        <div className="rounded-xl border border-line bg-courtyard/45 px-3.5 py-2.5 text-xs text-ink-muted">
          <p className="font-medium text-ink">How to export from WhatsApp (zero API needed):</p>
          <p className="mt-0.5">
            Open the chat → Menu (<strong>⋮</strong> or contact name) → <strong>More</strong> →{' '}
            <strong>Export chat</strong> → <strong>Without media</strong> → choose the saved{' '}
            <code>.txt</code> file below.
          </p>
        </div>

        <input
          type="file"
          accept=".txt,text/plain"
          aria-label="Choose WhatsApp chat export .txt file"
          onChange={(e) => void handleFile(e.target.files?.[0])}
          className="block w-full text-sm text-ink-muted file:mr-3 file:cursor-pointer file:rounded-lg file:border file:border-line file:bg-courtyard file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-ink"
        />

        {messages.length > 0 && (
          <>
            <div className="flex flex-wrap items-end justify-between gap-3">
              <div className="min-w-[180px] flex-1">
                <Label htmlFor="wa-sender-filter">Filter by sender</Label>
                <Select
                  id="wa-sender-filter"
                  value={senderFilter}
                  onChange={(e) => setSenderFilter(e.target.value)}
                >
                  <option value="__all__">All senders ({messages.length})</option>
                  {senders.map((s) => (
                    <option key={s} value={s}>
                      {s} ({messages.filter((m) => m.sender === s).length})
                    </option>
                  ))}
                </Select>
              </div>
              <div className="flex gap-2">
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() =>
                    setSelectedIds(
                      new Set(visibleMessages.filter((m) => !m.sensitiveWarning).map((m) => m.id))
                    )
                  }
                >
                  Select safe
                </Button>
                <Button size="sm" variant="ghost" onClick={() => setSelectedIds(new Set())}>
                  Clear
                </Button>
              </div>
            </div>

            {skippedNoise > 0 && (
              <p className="text-[11px] text-ink-muted">
                Automatically skipped {skippedNoise} media placeholder, deleted, or system line(s).
              </p>
            )}

            <ul className="max-h-60 space-y-2 overflow-y-auto pr-1 text-xs">
              {visibleMessages.map((msg) => (
                <li
                  key={msg.id}
                  className={`flex items-start gap-2.5 rounded-lg border p-2.5 ${
                    msg.sensitiveWarning
                      ? 'border-ochre/40 bg-ochre/10'
                      : 'border-line bg-ivory/60'
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={selectedIds.has(msg.id)}
                    onChange={() => {
                      setSelectedIds((prev) => {
                        const next = new Set(prev);
                        if (next.has(msg.id)) next.delete(msg.id);
                        else next.add(msg.id);
                        return next;
                      });
                    }}
                    aria-label={`Select message from ${msg.sender} on ${msg.date}`}
                    className="mt-0.5 h-4 w-4 accent-tulsi"
                  />
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="font-semibold text-ink">{msg.sender}</span>
                      <span className="text-[11px] text-ink-muted">
                        {msg.date} · {msg.time}
                      </span>
                      {msg.sensitiveWarning && (
                        <Badge tone="ochre">
                          <AlertTriangle className="h-3 w-3" />
                          Looks sensitive — unchecked
                        </Badge>
                      )}
                    </div>
                    <p className="mt-0.5 whitespace-pre-wrap break-words text-ink">{msg.text}</p>
                  </div>
                </li>
              ))}
            </ul>
          </>
        )}

        {statusMsg && (
          <p className="flex items-center gap-1.5 text-xs text-ink-muted">
            <FileText className="h-3.5 w-3.5" />
            {statusMsg}
          </p>
        )}

        <div className="flex justify-end gap-2 border-t border-line pt-3">
          <Button variant="ghost" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          {messages.length > 0 && (
            <Button disabled={selectedCount === 0} onClick={handleConfirm}>
              Use {selectedCount} message{selectedCount === 1 ? '' : 's'} as note
            </Button>
          )}
        </div>
      </div>
    </Dialog>
  );
}
