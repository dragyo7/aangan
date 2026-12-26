import type { Reminder, ReminderCadence } from '../types/api';

export function whatsappShareUrl(link: string): string {
  return `https://wa.me/?text=${encodeURIComponent(`A message for you 💚\n${link}`)}`;
}

/** Normalizes a phone string for tel:/wa.me links (keeps leading + only in tel:). */
export function telUrl(phone: string): string | null {
  const cleaned = phone.replace(/[^\d+]/g, '');
  const digits = cleaned.replace(/\D/g, '');
  return digits.length >= 7 ? `tel:${cleaned}` : null;
}

export function whatsappRelativeUrl(phone: string, text?: string): string | null {
  const digits = phone.replace(/\D/g, '');
  if (digits.length < 7) return null;
  const query = text?.trim() ? `?text=${encodeURIComponent(text.trim())}` : '';
  return `https://wa.me/${digits}${query}`;
}

/** Pick an accurate audio filename extension from MediaRecorder mimeType (fixes iOS Safari mp4/ogg). */
export function audioFilenameForMime(base: string, mimeType: string | undefined): string {
  const m = (mimeType ?? '').toLowerCase();
  if (m.includes('mp4') || m.includes('m4a') || m.includes('aac')) return `${base}.m4a`;
  if (m.includes('ogg') || m.includes('opus')) return `${base}.ogg`;
  if (m.includes('wav')) return `${base}.wav`;
  if (m.includes('mpeg') || m.includes('mp3')) return `${base}.mp3`;
  if (m.includes('flac')) return `${base}.flac`;
  return `${base}.webm`;
}

/** Copy text with safe fallback so non-HTTPS LAN devices never falsely report "Copied". */
export async function copyTextSafely(text: string): Promise<boolean> {
  if (navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      // Fall through to execCommand fallback
    }
  }
  try {
    const el = document.createElement('textarea');
    el.value = text;
    el.setAttribute('readonly', '');
    el.style.position = 'fixed';
    el.style.opacity = '0';
    document.body.appendChild(el);
    el.select();
    const ok = document.execCommand('copy');
    document.body.removeChild(el);
    return ok;
  } catch {
    return false;
  }
}

const RECURRENCE: Record<ReminderCadence, string | null> = {
  once: null,
  daily: 'FREQ=DAILY',
  weekly: 'FREQ=WEEKLY',
  biweekly: 'FREQ=WEEKLY;INTERVAL=2',
  monthly: 'FREQ=MONTHLY',
  quarterly: 'FREQ=MONTHLY;INTERVAL=3',
  yearly: 'FREQ=YEARLY',
};

/** Opens a prefilled Google Calendar event, so the reminder arrives while Aangan is closed.
 *  The private context note is deliberately left out. */
export function googleCalendarUrl(rem: Pick<Reminder, 'title' | 'cadence' | 'next_due_at' | 'relative_id'>): string {
  const stamp = (d: Date) => d.toISOString().replace(/[-:]|\.\d{3}/g, '');
  const start = new Date(rem.next_due_at);
  const params = new URLSearchParams({
    action: 'TEMPLATE',
    text: rem.title,
    dates: `${stamp(start)}/${stamp(new Date(start.getTime() + 15 * 60_000))}`,
    details: `Prepare in Aangan: ${window.location.origin}/relatives/${rem.relative_id}`,
  });
  const rule = RECURRENCE[rem.cadence];
  if (rule) params.set('recur', `RRULE:${rule}`);
  return `https://calendar.google.com/calendar/render?${params}`;
}

const SCRIPT_LANGUAGE: [RegExp, string][] = [
  [/[\u0980-\u09FF]/, 'bn-IN'],
  [/[\u0A00-\u0A7F]/, 'pa-IN'],
  [/[\u0A80-\u0AFF]/, 'gu-IN'],
  [/[\u0B00-\u0B7F]/, 'od-IN'],
  [/[\u0B80-\u0BFF]/, 'ta-IN'],
  [/[\u0C00-\u0C7F]/, 'te-IN'],
  [/[\u0C80-\u0CFF]/, 'kn-IN'],
  [/[\u0D00-\u0D7F]/, 'ml-IN'],
];

/** Source language by script: sarvam-translate:v1 does not detect it. Hindi and Marathi share a
 *  script, so Devanagari text counts as already written when the target is either of them. */
export function sourceLanguage(text: string, target: string): string {
  if (/[\u0900-\u097F]/.test(text)) return target === 'mr-IN' ? 'mr-IN' : 'hi-IN';
  return SCRIPT_LANGUAGE.find(([script]) => script.test(text))?.[1] ?? 'en-IN';
}
