import type { Reminder, ReminderCadence } from '../types/api';

export interface CalendarEventSpec {
  uid?: string;
  title: string;
  /** ISO timestamp for timed events, or YYYY-MM-DD for all-day events. */
  start: string;
  durationMinutes?: number;
  allDay?: boolean;
  recurrenceRule?: string | null; // e.g. "FREQ=YEARLY"
  details?: string;
  alarmMinutesBefore?: number;
}

export function whatsappShareUrl(link: string, customIntro?: string): string {
  const intro = customIntro?.trim() || 'A message for you 💚';
  return `https://wa.me/?text=${encodeURIComponent(`${intro}\n${link}`)}`;
}

export function telegramShareUrl(link: string, text?: string): string {
  const params = new URLSearchParams({ url: link });
  if (text?.trim()) params.set('text', text.trim());
  return `https://t.me/share/url?${params}`;
}

/** Normalizes a phone string for tel:/sms:/wa.me links (keeps leading + only in tel:/sms:). */
export function telUrl(phone: string): string | null {
  const cleaned = phone.replace(/[^\d+]/g, '');
  const digits = cleaned.replace(/\D/g, '');
  return digits.length >= 7 ? `tel:${cleaned}` : null;
}

export function smsUrl(phone: string, body?: string): string | null {
  const cleaned = phone.replace(/[^\d+]/g, '');
  const digits = cleaned.replace(/\D/g, '');
  if (digits.length < 7) return null;
  const query = body?.trim() ? `?body=${encodeURIComponent(body.trim())}` : '';
  return `sms:${cleaned}${query}`;
}

export function mailtoUrl(email: string, subject?: string, body?: string): string | null {
  const cleaned = email.trim();
  if (!cleaned || !cleaned.includes('@')) return null;
  const params = new URLSearchParams();
  if (subject?.trim()) params.set('subject', subject.trim());
  if (body?.trim()) params.set('body', body.trim());
  const qs = params.toString();
  return `mailto:${encodeURIComponent(cleaned)}${qs ? `?${qs}` : ''}`;
}

export function mapsUrl(city: string): string | null {
  const q = city.trim();
  return q ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(q)}` : null;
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

/** Opens the native OS share sheet on Android/iOS (WhatsApp, Telegram, Signal, SMS, Mail) or copies. */
export async function nativeShareOrCopy(payload: {
  title?: string;
  text?: string;
  url?: string;
}): Promise<'shared' | 'copied' | 'cancelled' | 'failed'> {
  if (typeof navigator !== 'undefined' && typeof navigator.share === 'function') {
    try {
      await navigator.share(payload);
      return 'shared';
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') return 'cancelled';
      // Fall through to copy fallback
    }
  }
  const combined = [payload.text, payload.url].filter(Boolean).join('\n').trim();
  if (!combined) return 'failed';
  return (await copyTextSafely(combined)) ? 'copied' : 'failed';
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

function nextYmd(ymd: string): string {
  const [y, m, d] = ymd.split('-').map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d + 1));
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${dt.getUTCFullYear()}${pad(dt.getUTCMonth() + 1)}${pad(dt.getUTCDate())}`;
}

function compactYmd(ymd: string): string {
  return ymd.replace(/-/g, '').slice(0, 8);
}

function utcStamp(d: Date): string {
  return d.toISOString().replace(/[-:]|\.\d{3}/g, '');
}

function icsEscape(value: string): string {
  return value
    .replace(/\\/g, '\\\\')
    .replace(/;/g, '\\;')
    .replace(/,/g, '\\,')
    .replace(/\r\n|\n|\r/g, '\\n');
}

/** Convert an HTTPS `.ics` feed URL to `webcal://` for Apple Calendar, iOS, macOS & Thunderbird. */
export function webcalUrl(feedUrl: string): string {
  return feedUrl.replace(/^https?:\/\//i, 'webcal://');
}

export function buildCalendarFeedUrl(
  baseFeedUrl: string,
  options: { festivals?: boolean; alarms?: boolean; download?: boolean } = {}
): string {
  try {
    const url = new URL(baseFeedUrl);
    if (options.festivals) url.searchParams.set('festivals', '1');
    else url.searchParams.delete('festivals');
    if (options.alarms === false) url.searchParams.set('alarms', '0');
    else url.searchParams.delete('alarms');
    if (options.download) url.searchParams.set('download', '1');
    else url.searchParams.delete('download');
    return url.toString();
  } catch {
    return baseFeedUrl;
  }
}

/** One-click Google Calendar feed subscription URL (`cid=webcal://...`). */
export function googleCalendarSubscribeUrl(feedUrl: string): string {
  return `https://calendar.google.com/calendar/render?cid=${encodeURIComponent(webcalUrl(feedUrl))}`;
}

/** One-click Outlook on the Web subscription URL (personal Outlook.com). */
export function outlookCalendarSubscribeUrl(feedUrl: string, calendarName = 'Aangan Family'): string {
  const params = new URLSearchParams({
    url: feedUrl,
    name: calendarName,
  });
  return `https://outlook.live.com/calendar/0/addfromweb?${params}`;
}

/** General Google Calendar single-event deep link (timed or all-day, zero private notes). */
export function googleCalendarEventUrl(event: CalendarEventSpec): string {
  const params = new URLSearchParams({
    action: 'TEMPLATE',
    text: event.title,
  });
  if (event.allDay) {
    params.set('dates', `${compactYmd(event.start)}/${nextYmd(event.start)}`);
  } else {
    const start = new Date(event.start);
    const end = new Date(start.getTime() + (event.durationMinutes ?? 15) * 60_000);
    params.set('dates', `${utcStamp(start)}/${utcStamp(end)}`);
  }
  if (event.details) params.set('details', event.details);
  if (event.recurrenceRule) params.set('recur', `RRULE:${event.recurrenceRule}`);
  return `https://calendar.google.com/calendar/render?${params}`;
}

/** Outlook Web single-event deep link (timed or all-day). */
export function outlookCalendarEventUrl(event: CalendarEventSpec): string {
  const params = new URLSearchParams({
    path: '/calendar/action/compose',
    rru: 'addevent',
    subject: event.title,
  });
  if (event.allDay) {
    params.set('allday', 'true');
    params.set('startdt', event.start.slice(0, 10));
    const endCompact = nextYmd(event.start.slice(0, 10));
    params.set('enddt', `${endCompact.slice(0, 4)}-${endCompact.slice(4, 6)}-${endCompact.slice(6, 8)}`);
  } else {
    const start = new Date(event.start);
    const end = new Date(start.getTime() + (event.durationMinutes ?? 15) * 60_000);
    params.set('startdt', start.toISOString());
    params.set('enddt', end.toISOString());
  }
  if (event.details) params.set('body', event.details);
  return `https://outlook.live.com/calendar/0/deeplink/compose?${params}`;
}

/** Builds a single-event RFC 5545 .ics string for Apple Calendar, iOS, macOS, Outlook Desktop & Android. */
export function buildSingleEventIcs(event: CalendarEventSpec): string {
  const nowStamp = utcStamp(new Date());
  const uid = event.uid ?? `aangan-event-${Math.random().toString(36).slice(2, 10)}@aangan.app`;
  const lines = [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//Aangan//Family Relationship Companion//EN',
    'CALSCALE:GREGORIAN',
    'METHOD:PUBLISH',
    'BEGIN:VEVENT',
    `UID:${uid}`,
    `DTSTAMP:${nowStamp}`,
  ];
  if (event.allDay) {
    lines.push(`DTSTART;VALUE=DATE:${compactYmd(event.start)}`);
    lines.push(`DTEND;VALUE=DATE:${nextYmd(event.start)}`);
  } else {
    const start = new Date(event.start);
    const end = new Date(start.getTime() + (event.durationMinutes ?? 15) * 60_000);
    lines.push(`DTSTART:${utcStamp(start)}`);
    lines.push(`DTEND:${utcStamp(end)}`);
  }
  lines.push(`SUMMARY:${icsEscape(event.title)}`);
  if (event.details) lines.push(`DESCRIPTION:${icsEscape(event.details)}`);
  if (event.recurrenceRule) lines.push(`RRULE:${event.recurrenceRule}`);
  if (event.alarmMinutesBefore !== 0) {
    const trigger = event.allDay ? '-PT15H' : `-PT${event.alarmMinutesBefore ?? 30}M`;
    lines.push(
      'BEGIN:VALARM',
      'ACTION:DISPLAY',
      `TRIGGER:${trigger}`,
      `DESCRIPTION:${icsEscape(event.title)}`,
      'END:VALARM'
    );
  }
  lines.push('END:VEVENT', 'END:VCALENDAR');
  return `${lines.join('\r\n')}\r\n`;
}

export function downloadSingleIcs(event: CalendarEventSpec): void {
  const ics = buildSingleEventIcs(event);
  const blob = new Blob([ics], { type: 'text/calendar;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const slug = event.title.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40) || 'aangan-event';
  const a = document.createElement('a');
  a.href = url;
  a.download = `${slug}.ics`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export function reminderToCalendarEvent(
  rem: Pick<Reminder, 'id' | 'title' | 'cadence' | 'next_due_at' | 'relative_id'> | Pick<Reminder, 'title' | 'cadence' | 'next_due_at' | 'relative_id'>
): CalendarEventSpec {
  const origin = typeof window !== 'undefined' ? window.location.origin : 'https://dragyo7-aangan.vercel.app';
  return {
    uid: 'id' in rem && rem.id ? `aangan-rem-${rem.id}@aangan.app` : undefined,
    title: rem.title,
    start: rem.next_due_at,
    durationMinutes: 15,
    recurrenceRule: RECURRENCE[rem.cadence],
    details: `Prepare in Aangan: ${origin}/relatives/${rem.relative_id}`,
    alarmMinutesBefore: 30,
  };
}

/** Opens a prefilled Google Calendar event, so the reminder arrives while Aangan is closed.
 *  The private context note is deliberately left out. */
export function googleCalendarUrl(rem: Pick<Reminder, 'title' | 'cadence' | 'next_due_at' | 'relative_id'>): string {
  return googleCalendarEventUrl(reminderToCalendarEvent(rem));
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
