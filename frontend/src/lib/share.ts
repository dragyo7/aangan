import type { Reminder, ReminderCadence } from '../types/api';

export function whatsappShareUrl(link: string): string {
  return `https://wa.me/?text=${encodeURIComponent(`A message for you 💚\n${link}`)}`;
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
