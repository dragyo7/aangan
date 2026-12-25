import { describe, expect, it } from 'vitest';
import { elderText } from './elderText';
import { googleCalendarUrl, sourceLanguage, whatsappShareUrl } from './share';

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
    expect(elderText('ta-IN').listen).toBe('Listen to this message');
  });
});
