import { describe, expect, it } from 'vitest';
import { elderText, SUPPORTED_ELDER_UI_LOCALES } from './elderText';

const STRING_KEYS = [
  'loading',
  'listen',
  'stop',
  'playing',
  'deviceVoice',
  'noVoice',
  'replyTitle',
  'doingWell',
  'callMe',
  'thinking',
  'speak',
  'speakStop',
  'speakWorking',
  'speakFallback',
  'speakConsent',
  'writeLabel',
  'writeHint',
  'send',
  'sent',
  'failed',
] as const;

describe('elderText localization', () => {
  it('supports all 10 regional Indian UI locales with complete non-empty strings', () => {
    expect(SUPPORTED_ELDER_UI_LOCALES).toEqual(
      expect.arrayContaining(['en', 'hi', 'mr', 'gu', 'bn', 'ta', 'te', 'kn', 'ml', 'pa'])
    );
    for (const prefix of SUPPORTED_ELDER_UI_LOCALES) {
      const t = elderText(`${prefix}-IN`);
      for (const key of STRING_KEYS) {
        expect(t[key].trim().length, `${prefix}.${key}`).toBeGreaterThan(0);
      }
      expect(t.from('Aarav')).toContain('Aarav');
      expect(t.greeting('Dadi ji')).toContain('Dadi ji');
      expect(t.footer('Aarav')).toContain('Aarav');
    }
  });

  it('falls back cleanly to English for unknown or empty language codes', () => {
    expect(elderText(undefined).listen).toBe('Listen to this message');
    expect(elderText('xx-ZZ').doingWell).toBe('I am doing well');
    expect(elderText('od-IN').send).toBe('Send my note');
  });

  it('handles case-insensitive BCP-47 tags', () => {
    expect(elderText('HI-in').listen).toBe('संदेश सुनें');
    expect(elderText('gu-IN').callMe).toBe('મને ફોન કરો');
    expect(elderText('ta-IN').greeting('Paati')).toContain('Paati');
  });
});
