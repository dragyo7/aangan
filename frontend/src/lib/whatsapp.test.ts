import { describe, expect, it } from 'vitest';
import { formatSelectedWhatsAppNote, looksSensitive, parseWhatsAppExport } from './whatsapp';

describe('WhatsApp export parser', () => {
  it('parses Android 12h/24h exports with narrow no-break spaces, multiline text, and skips noise', () => {
    const sample = [
      '24/12/2026, 8:15\u202fpm - Messages and calls are end-to-end encrypted.',
      '24/12/2026, 8:16\u202fpm - Dadi ji: Subah walking ke baad',
      'marigold ke paudhon ko paani diya.',
      '24/12/2026, 8:17\u202fpm - Dadi ji: <Media omitted>',
      '24/12/2026, 20:18 - Aarav: Bahut badhiya Dadi! <This message was edited>',
      '24/12/2026, 20:19 - Dadi ji: This message was deleted',
      '24/12/2026, 20:20 - Dadi ji: https://example.com/only-a-link',
      '24/12/2026, 20:21 - Dadi ji: Mera OTP 482913 hai bank ke liye',
      '24/12/2026, 20:22 - Dadi ji: Udaipur pin code 313001 par bhej dena',
    ].join('\n');

    const res = parseWhatsAppExport(sample);
    expect(res.senders).toEqual(['Aarav', 'Dadi ji']);
    expect(res.messages).toHaveLength(4);
    expect(res.skippedNoise).toBe(4);
    expect(res.messages[0].text).toContain('marigold ke paudhon ko paani diya.');
    expect(res.messages[1].text).toBe('Bahut badhiya Dadi!');
    expect(res.messages[2].sensitiveWarning).toBe(true);
    // Indian postal PIN code MUST NOT trigger false positive sensitive warning
    expect(res.messages[3].sensitiveWarning).toBe(false);
  });

  it('parses iOS exports with LRM markers and detects Aadhaar/PAN/UPI patterns', () => {
    const ios = [
      '\u200e[25/12/26, 9:30:12 AM] Nani ji: \u200eKal bhajan program hai',
      '\u200e[25/12/26, 9:31:00 AM] Nani ji: Pay via testuser@okaxis',
      '\u200e[25/12/26, 9:32:00 AM] Nani ji: image omitted',
    ].join('\r\n');

    const res = parseWhatsAppExport(ios);
    expect(res.messages).toHaveLength(2);
    expect(res.messages[0].text).toBe('Kal bhajan program hai');
    expect(res.messages[0].sensitiveWarning).toBe(false);
    expect(res.messages[1].sensitiveWarning).toBe(true);
    expect(looksSensitive('ABCDE1234F')).toBe(true);
    expect(looksSensitive('1234 5678 9012')).toBe(true);
    expect(looksSensitive('मेरा ओटीपी 991122 है')).toBe(true);
  });

  it('formats selected snippets within max character budget', () => {
    const res = parseWhatsAppExport(
      '24/12/2026, 8:16 pm - Dadi ji: Knee physiotherapy going well.\n24/12/2026, 8:17 pm - Aarav: Glad to hear!'
    );
    const note = formatSelectedWhatsAppNote(res.messages);
    expect(note).toContain('From WhatsApp chat:');
    expect(note).toContain('[24/12/2026] Dadi ji: Knee physiotherapy going well.');
    expect(formatSelectedWhatsAppNote(res.messages, 40)).toBe('');
  });
});
