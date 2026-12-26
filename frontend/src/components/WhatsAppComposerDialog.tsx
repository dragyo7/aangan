import { useEffect, useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import {
  Copy,
  Languages,
  Mail,
  MessageCircle,
  Send,
  Share2,
  Smartphone,
  Undo2,
} from 'lucide-react';
import { api } from '../lib/api';
import { getUpcomingFestivals } from '../lib/festivals';
import {
  copyTextSafely,
  mailtoUrl,
  nativeShareOrCopy,
  smsUrl,
  sourceLanguage,
  telegramShareUrl,
  whatsappRelativeUrl,
} from '../lib/share';
import { languageLabel } from '../lib/utils';
import type { Relative, TranslateResponse } from '../types/api';
import { Button, Dialog, Label, Textarea } from './ui';

interface WhatsAppComposerDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  relative: Pick<Relative, 'id' | 'full_name' | 'nickname' | 'phone' | 'email' | 'preferred_language'>;
  initialTemplate?: string;
  title?: string;
}

export function WhatsAppComposerDialog({
  open,
  onOpenChange,
  relative,
  initialTemplate,
  title,
}: WhatsAppComposerDialogProps) {
  const firstName = (relative.nickname || relative.full_name.split(' ')[0] || 'family').trim();
  const nextFestival = getUpcomingFestivals(new Date(), 45, 1)[0];

  const templates = [
    {
      key: 'checkin',
      label: 'Check-in',
      text: `Namaste ${firstName}! Thinking of you today—hope you are keeping well. Let me know when you're free for a quick call.`,
    },
    {
      key: 'birthday',
      label: 'Birthday',
      text: `Happy Birthday ${firstName}! Wishing you good health, peace, and a wonderful year ahead. Would love to call and wish you today!`,
    },
    {
      key: 'anniversary',
      label: 'Anniversary',
      text: `Warm Anniversary wishes, ${firstName}! Hope you have a joyful day surrounded by love.`,
    },
    ...(nextFestival
      ? [
          {
            key: 'festival',
            label: nextFestival.name.split(' / ')[0],
            text: `Namaste ${firstName}! ${nextFestival.greetingHint}`,
          },
        ]
      : []),
    {
      key: 'thinking',
      label: 'Thinking of you',
      text: `Just wanted to say hello and send warm wishes, ${firstName}. No need to reply right away—hope you have a calm day!`,
    },
  ];

  const [message, setMessage] = useState(initialTemplate ?? templates[0].text);
  const [untranslated, setUntranslated] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  useEffect(() => {
    if (open) {
      setMessage(initialTemplate ?? templates[0].text);
      setUntranslated(null);
      setFeedback(null);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, relative.id, initialTemplate]);

  const translateMut = useMutation({
    mutationFn: async () => {
      const text = message.trim();
      const res = await api.post<TranslateResponse>('/api/v1/voice/translate', {
        text,
        source_language_code: sourceLanguage(text, relative.preferred_language),
        target_language_code: relative.preferred_language,
      });
      if (!res.available || !res.translated_text) {
        throw new Error(res.notice ?? 'Translation is unavailable right now. You can edit the message yourself.');
      }
      return res.translated_text;
    },
    onSuccess: (translated) => {
      setUntranslated(message);
      setMessage(translated.slice(0, 800));
      setFeedback('Translated via Sarvam AI. Please read it before sending.');
    },
    onError: (err) => setFeedback(err instanceof Error ? err.message : 'Translation failed.'),
  });

  const canTranslate =
    Boolean(message.trim()) &&
    sourceLanguage(message, relative.preferred_language) !== relative.preferred_language;

  const waHref = relative.phone
    ? whatsappRelativeUrl(relative.phone, message)
    : `https://wa.me/?text=${encodeURIComponent(message.trim())}`;
  const smsHref = relative.phone ? smsUrl(relative.phone, message) : null;
  const emailHref = relative.email
    ? mailtoUrl(relative.email, `Warm wishes from your family`, message)
    : null;
  const tgHref = telegramShareUrl(
    typeof window !== 'undefined' ? window.location.origin : 'https://dragyo7-aangan.vercel.app',
    message
  );

  return (
    <Dialog
      open={open}
      onOpenChange={onOpenChange}
      title={title ?? `Send a message to ${firstName}`}
      description="Pick a warm template, optionally translate via Sarvam AI, and open directly in WhatsApp, SMS, Telegram, or Email."
    >
      <div className="space-y-4">
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Message templates">
          {templates.map((tpl) => (
            <button
              key={tpl.key}
              type="button"
              onClick={() => {
                setMessage(tpl.text);
                setUntranslated(null);
                setFeedback(null);
              }}
              className="cursor-pointer rounded-full border border-line bg-ivory px-3 py-1.5 text-xs font-medium text-ink transition-colors hover:border-tulsi/40 hover:bg-tulsi-soft/50"
            >
              {tpl.label}
            </button>
          ))}
        </div>

        <div>
          <Label htmlFor="wa-composer-text">Message</Label>
          <Textarea
            id="wa-composer-text"
            rows={4}
            maxLength={800}
            value={message}
            onChange={(e) => setMessage(e.target.value)}
          />
          <div className="mt-2 flex flex-wrap items-center gap-2">
            {(canTranslate || untranslated !== null) && (
              <Button
                size="sm"
                variant="outline"
                disabled={translateMut.isPending || !canTranslate}
                onClick={() => translateMut.mutate()}
              >
                <Languages className="h-3.5 w-3.5" />
                {translateMut.isPending
                  ? 'Translating...'
                  : `Translate to ${languageLabel(relative.preferred_language).split(' ')[0]}`}
              </Button>
            )}
            {untranslated !== null && (
              <Button
                size="sm"
                variant="ghost"
                onClick={() => {
                  setMessage(untranslated);
                  setUntranslated(null);
                  setFeedback(null);
                }}
              >
                <Undo2 className="h-3.5 w-3.5" />
                Undo
              </Button>
            )}
          </div>
          {feedback && (
            <p
              role={translateMut.isError ? 'alert' : 'status'}
              className={`mt-2 rounded-lg px-3 py-1.5 text-xs ${
                translateMut.isError ? 'bg-clay-red-soft text-clay-red' : 'bg-tulsi-soft/60 text-tulsi'
              }`}
            >
              {feedback}
            </p>
          )}
        </div>

        <div className="flex flex-wrap gap-2 border-t border-line pt-4">
          <a
            href={waHref ?? undefined}
            target="_blank"
            rel="noreferrer"
            className="inline-flex min-h-[42px] items-center gap-2 rounded-xl bg-tulsi px-4 text-sm font-medium text-white hover:opacity-95"
          >
            <MessageCircle className="h-4 w-4" />
            Open WhatsApp
          </a>
          <Button
            variant="outline"
            onClick={async () => {
              const res = await nativeShareOrCopy({ title: `Message for ${firstName}`, text: message });
              if (res === 'copied') setFeedback('Copied to clipboard—paste into any app.');
              else if (res === 'failed') setFeedback('Could not copy. Please select the text above.');
            }}
          >
            <Share2 className="h-4 w-4" />
            Share
          </Button>
          {smsHref && (
            <a
              href={smsHref}
              className="inline-flex min-h-[42px] items-center gap-1.5 rounded-xl border border-line-strong bg-surface px-3 text-xs font-medium text-ink hover:bg-courtyard"
            >
              <Smartphone className="h-3.5 w-3.5" />
              SMS
            </a>
          )}
          <a
            href={tgHref}
            target="_blank"
            rel="noreferrer"
            className="inline-flex min-h-[42px] items-center gap-1.5 rounded-xl border border-line-strong bg-surface px-3 text-xs font-medium text-ink hover:bg-courtyard"
          >
            <Send className="h-3.5 w-3.5" />
            Telegram
          </a>
          {emailHref && (
            <a
              href={emailHref}
              className="inline-flex min-h-[42px] items-center gap-1.5 rounded-xl border border-line-strong bg-surface px-3 text-xs font-medium text-ink hover:bg-courtyard"
            >
              <Mail className="h-3.5 w-3.5" />
              Email
            </a>
          )}
          <Button
            variant="ghost"
            onClick={async () => {
              const ok = await copyTextSafely(message);
              setFeedback(ok ? 'Message copied.' : 'Could not copy automatically.');
            }}
          >
            <Copy className="h-4 w-4" />
            Copy
          </Button>
        </div>
        {!relative.phone && (
          <p className="text-[11px] text-ink-muted">
            No phone number saved for {firstName}, so WhatsApp opens your contact picker with this message prefilled.
          </p>
        )}
      </div>
    </Dialog>
  );
}
