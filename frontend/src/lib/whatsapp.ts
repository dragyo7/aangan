/** Zero-dependency client-side WhatsApp chat export (.txt) parser.
 * Supports both Android and iOS export formats and runs 100% locally in the browser:
 * full chat logs are NEVER uploaded to Aangan servers.
 */

export interface WhatsAppMessage {
  id: number;
  date: string;
  time: string;
  sender: string;
  text: string;
  sensitiveWarning: boolean;
}

export interface WhatsAppParseResult {
  messages: WhatsAppMessage[];
  senders: string[];
  skippedNoise: number;
}

// Android: "24/12/2026, 8:15 pm - Name: message" (narrow no-break space \u202f often precedes am/pm)
const ANDROID_LINE = /^(\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}),?\s+(\d{1,2}:\d{2}(?::\d{2})?(?:[\s\u202f]*[apAP][mM])?)\s*[-–]\s*([^:]{1,80}):\s?(.*)$/;
// iOS: "[24/12/26, 8:15:30 PM] Name: message" (may start with LRM \u200e)
const IOS_LINE = /^\[(\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}),?\s+(\d{1,2}:\d{2}(?::\d{2})?(?:[\s\u202f]*[apAP][mM])?)\]\s*([^:]{1,80}):\s?(.*)$/;
// System line (no colon sender) — used to stop appending multiline text to the previous message.
const SYSTEM_LINE = /^(?:\[\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4},?\s+[^\]]+\]|\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4},?\s+\d{1,2}:\d{2}(?::\d{2})?(?:[\s\u202f]*[apAP][mM])?\s*[-–])\s+/;

const NOISE_PATTERNS = [
  /^<media omitted>$/i,
  /^(?:image|video|audio|sticker|gif|document|contact card)\s+omitted$/i,
  /^you deleted this message$/i,
  /^this message was deleted$/i,
  /^missed (?:voice|video|group) call$/i,
  /^null$/i,
  /^messages and calls are end-to-end encrypted/i,
  /^waiting for this message/i,
];

const EDITED_TAG = /\s*<This message was edited>\s*$/i;

// Client-side pre-filter to auto-uncheck likely credentials/IDs before they reach the note box.
// Backend `filter_memory_proposals` still runs as defense-in-depth on every proposal.
const SENSITIVE_PATTERNS = [
  /\b(?:otp|one[\s-]?time[\s-]?password|cvv|mpin|passcode|password|(?:atm|upi|debit|card|bank)\s*pin)\b/i,
  /(?:ओटीपी|पासवर्ड|आधार|पैन\s*कार्ड|यूपीआई)/,
  /\b\d{4}\s?\d{4}\s?\d{4}\b/, // Aadhaar-like 12-digit block
  /\b[A-Z]{5}\d{4}[A-Z]\b/, // PAN format
  /\b[a-z0-9._-]{2,}@(?:ybl|ibl|axl|okaxis|okhdfcbank|okicici|oksbi|paytm|upi)\b/i,
];

function stripBidi(s: string): string {
  return s.replace(/[\u200e\u200f\u202a-\u202e\ufeff]/g, '');
}

function isNoise(text: string): boolean {
  const t = text.trim();
  if (!t) return true;
  if (/^https?:\/\/\S+$/i.test(t)) return true; // bare URL with zero context
  return NOISE_PATTERNS.some((re) => re.test(t));
}

export function looksSensitive(text: string): boolean {
  return SENSITIVE_PATTERNS.some((re) => re.test(text));
}

export function parseWhatsAppExport(raw: string, maxMessages = 200): WhatsAppParseResult {
  const normalized = stripBidi(raw).replace(/\r\n/g, '\n').replace(/\r/g, '\n');
  const lines = normalized.split('\n');

  const collected: Array<{ date: string; time: string; sender: string; text: string }> = [];
  let current: { date: string; time: string; sender: string; text: string } | null = null;
  let skippedNoise = 0;

  const flush = () => {
    if (!current) return;
    const cleanedText = current.text.replace(EDITED_TAG, '').trim();
    if (isNoise(cleanedText)) {
      skippedNoise += 1;
    } else {
      collected.push({ ...current, text: cleanedText });
    }
    current = null;
  };

  for (const rawLine of lines) {
    const line = stripBidi(rawLine);
    const match = line.match(ANDROID_LINE) ?? line.match(IOS_LINE);
    if (match) {
      flush();
      const [, date, time, sender, text] = match;
      const cleanSender = sender.trim();
      if (/messages and calls are end-to-end encrypted/i.test(text)) {
        skippedNoise += 1;
        continue;
      }
      current = { date: date.trim(), time: time.replace(/\u202f/g, ' ').trim(), sender: cleanSender, text };
      continue;
    }
    if (SYSTEM_LINE.test(line)) {
      flush();
      skippedNoise += 1;
      continue;
    }
    if (current && line.trim()) {
      current.text += `\n${line}`;
    }
  }
  flush();

  const recent = collected.slice(-maxMessages);
  const senderSet = new Set<string>();
  const messages: WhatsAppMessage[] = recent.map((m, idx) => {
    senderSet.add(m.sender);
    return {
      id: idx,
      date: m.date,
      time: m.time,
      sender: m.sender,
      text: m.text,
      sensitiveWarning: looksSensitive(m.text),
    };
  });

  return {
    messages,
    senders: Array.from(senderSet).sort(),
    skippedNoise,
  };
}

/** Formats selected WhatsApp snippets into a compact note ready for Aangan's proposal engine. */
export function formatSelectedWhatsAppNote(messages: WhatsAppMessage[], maxChars = 3600): string {
  const header = 'From WhatsApp chat:';
  const lines: string[] = [];
  let len = header.length;
  for (const msg of messages) {
    const entry = `[${msg.date}] ${msg.sender}: ${msg.text.replace(/\s+/g, ' ').trim()}`;
    if (len + entry.length + 1 > maxChars) break;
    lines.push(entry);
    len += entry.length + 1;
  }
  return lines.length > 0 ? `${header}\n${lines.join('\n')}` : '';
}
