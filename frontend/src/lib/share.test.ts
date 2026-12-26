import { describe, expect, it } from 'vitest';
import { elderText } from './elderText';
import {
  audioFilenameForMime,
  buildCalendarFeedUrl,
  buildSingleEventIcs,
  googleCalendarEventUrl,
  googleCalendarSubscribeUrl,
  googleCalendarUrl,
  mailtoUrl,
  mapsUrl,
  outlookCalendarEventUrl,
  outlookCalendarSubscribeUrl,
  smsUrl,
  sourceLanguage,
  telegramShareUrl,
  telUrl,
  webcalUrl,
  whatsappRelativeUrl,
  whatsappShareUrl,
} from './share';

describe('sharing helpers', () => {
  it('builds a repeating calendar event', () => {
    const url = new URL(
      googleCalendarUrl({ title: 'Call Dadi', cadence: 'biweekly', next_due_at: '2027-01-03T12:30:00Z', relative_id: 'r1' })
    );
    expect(url.searchParams.get('dates')).toBe('20270103T123000Z/20270103T124500Z');
    expect(url.searchParams.get('recur')).toBe('RRULE:FREQ=WEEKLY;INTERVAL=2');
  });

  it('puts the elder link in the WhatsApp message', () => {
    expect(new URL(whatsappShareUrl('https://x.app/elder/abc')).searchParams.get('text')).toContain('https://x.app/elder/abc');
  });

  it('reads the source language from the script', () => {
    expect(sourceLanguage('Namaste Dadi', 'mr-IN')).toBe('en-IN');
    expect(sourceLanguage('नमस्कार', 'mr-IN')).toBe('mr-IN');
    expect(sourceLanguage('नमस्ते', 'ta-IN')).toBe('hi-IN');
  });

  it('shows elders their own language, English otherwise', () => {
    expect(elderText('mr-IN').listen).toBe('संदेश ऐका');
    expect(elderText('ta-IN').listen).toBe('செய்தியைக் கேளுங்கள்');
    expect(elderText('od-IN').listen).toBe('Listen to this message');
  });

  it('picks accurate audio extensions and normalizes call/WhatsApp links', () => {
    expect(audioFilenameForMime('elder-reply', 'audio/mp4;codecs=mp4a.40.2')).toBe('elder-reply.m4a');
    expect(audioFilenameForMime('voice-note', 'audio/ogg;codecs=opus')).toBe('voice-note.ogg');
    expect(audioFilenameForMime('voice-note', 'audio/webm')).toBe('voice-note.webm');
    expect(telUrl('+91 98000-00004')).toBe('tel:+919800000004');
    expect(telUrl('123')).toBeNull();
    expect(whatsappRelativeUrl('+91 98000 00004', 'Namaste Dadi')).toBe(
      'https://wa.me/919800000004?text=Namaste%20Dadi'
    );
  });

  it('builds webcal, Google, Outlook, and single-event .ics URLs and files', () => {
    const base = 'https://dragyo7-aangan.vercel.app/api/v1/calendar/feed/abcdef123456.ics';
    const withOpts = buildCalendarFeedUrl(base, { festivals: true, alarms: false });
    expect(withOpts).toContain('festivals=1');
    expect(withOpts).toContain('alarms=0');
    expect(webcalUrl(base)).toBe('webcal://dragyo7-aangan.vercel.app/api/v1/calendar/feed/abcdef123456.ics');
    expect(googleCalendarSubscribeUrl(withOpts)).toContain('cid=webcal%3A%2F%2F');
    expect(outlookCalendarSubscribeUrl(withOpts, 'Sharma Family')).toContain('addfromweb');

    const allDayGoogle = new URL(
      googleCalendarEventUrl({ title: 'Diwali', start: '2027-10-29', allDay: true, recurrenceRule: 'FREQ=YEARLY' })
    );
    expect(allDayGoogle.searchParams.get('dates')).toBe('20271029/20271030');

    const outlook = new URL(
      outlookCalendarEventUrl({ title: 'Diwali', start: '2027-10-29', allDay: true })
    );
    expect(outlook.searchParams.get('allday')).toBe('true');
    expect(outlook.searchParams.get('startdt')).toBe('2027-10-29');

    const ics = buildSingleEventIcs({
      uid: 'u1@aangan.app',
      title: 'Dadi Birthday',
      start: '1950-05-12',
      allDay: true,
      recurrenceRule: 'FREQ=YEARLY',
    });
    expect(ics).toContain('DTSTART;VALUE=DATE:19500512');
    expect(ics).toContain('DTEND;VALUE=DATE:19500513');
    expect(ics).toContain('BEGIN:VALARM');
    expect(ics).toContain('TRIGGER:-PT15H');
  });

  it('builds Telegram, SMS, mailto, and Google Maps deep links', () => {
    expect(telegramShareUrl('https://x.app/elder/1', 'Namaste')).toContain('t.me/share/url');
    expect(smsUrl('+91 98000-00004', 'Hi')).toBe('sms:+919800000004?body=Hi');
    expect(mailtoUrl('dadi@example.com', 'Hello', 'Warm wishes')).toContain('mailto:dadi%40example.com');
    expect(mapsUrl('Udaipur')).toContain('query=Udaipur');
  });
});
