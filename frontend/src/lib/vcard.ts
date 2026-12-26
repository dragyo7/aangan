/** Zero-dependency client-side vCard (.vcf) parser/exporter & Android Contact Picker API helper.
 * Runs 100% locally in the browser — nothing is uploaded until the user checks & confirms entries.
 */
import type { Relative } from '../types/api';

export interface ParsedContact {
  full_name: string;
  phone: string | null;
  email: string | null;
  birth_date: string | null; // YYYY-MM-DD
  city: string | null;
}

function unfoldLines(raw: string): string[] {
  const normalized = raw.replace(/\r\n/g, '\n').replace(/\r/g, '\n');
  const out: string[] = [];
  for (const line of normalized.split('\n')) {
    if ((line.startsWith(' ') || line.startsWith('\t')) && out.length > 0) {
      out[out.length - 1] += line.slice(1);
    } else {
      out.push(line);
    }
  }
  return out;
}

function parseVcardDate(value: string): string | null {
  const cleaned = value.trim().replace(/^--/, '');
  const isoMatch = cleaned.match(/^(\d{4})-?(\d{2})-?(\d{2})$/);
  if (!isoMatch) return null;
  const [, y, m, d] = isoMatch;
  const mi = Number(m);
  const di = Number(d);
  if (mi < 1 || mi > 12 || di < 1 || di > 31) return null;
  return `${y}-${m}-${d}`;
}

export function parseVcfContacts(raw: string): ParsedContact[] {
  const lines = unfoldLines(raw);
  const contacts: ParsedContact[] = [];
  let current: (ParsedContact & { nFallback?: string }) | null = null;

  for (const line of lines) {
    const upper = line.toUpperCase();
    if (upper === 'BEGIN:VCARD') {
      current = { full_name: '', phone: null, email: null, birth_date: null, city: null };
      continue;
    }
    if (upper === 'END:VCARD') {
      if (current) {
        const finalName = (current.full_name.trim() || current.nFallback?.trim() || '').slice(0, 120);
        if (finalName) {
          contacts.push({
            full_name: finalName,
            phone: current.phone?.slice(0, 40) ?? null,
            email: current.email?.slice(0, 160) ?? null,
            birth_date: current.birth_date,
            city: current.city?.slice(0, 100) ?? null,
          });
        }
      }
      current = null;
      continue;
    }
    if (!current) continue;

    const colonIdx = line.indexOf(':');
    if (colonIdx === -1) continue;
    const keyPart = line.slice(0, colonIdx).toUpperCase();
    const fieldName = keyPart.split(';', 1)[0].replace(/^ITEM\d+\./, '');
    const value = line.slice(colonIdx + 1).trim();
    if (!value) continue;

    if (fieldName === 'FN' && !current.full_name) {
      current.full_name = value.replace(/\\,/g, ',').replace(/\\;/g, ';');
    } else if (fieldName === 'N' && !current.nFallback) {
      // RFC 6350 N:Family;Given;Additional;Prefix;Suffix
      const parts = value.split(';').map((s) => s.trim());
      const combined = [parts[1], parts[0]].filter(Boolean).join(' ').trim();
      if (combined) current.nFallback = combined;
    } else if (fieldName === 'TEL' && !current.phone) {
      current.phone = value;
    } else if (fieldName === 'EMAIL' && !current.email) {
      current.email = value;
    } else if (fieldName === 'BDAY' && !current.birth_date) {
      current.birth_date = parseVcardDate(value);
    } else if (fieldName === 'ADR' && !current.city) {
      const parts = value.split(';');
      // RFC 6350: PO;Ext;Street;Locality(City);Region;Postal;Country
      const city = (parts[3] ?? '').trim();
      if (city) current.city = city.replace(/\\,/g, ',');
    }
  }

  return contacts;
}

function vcfEscape(value: string): string {
  return value.replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,').replace(/\r\n|\n|\r/g, ' ');
}

/** Exports family contact fields only (never private notes or memories) as RFC 3.0 vCard (.vcf). */
export function exportVcfContacts(
  relatives: Pick<Relative, 'full_name' | 'nickname' | 'phone' | 'email' | 'birth_date' | 'city' | 'is_self'>[]
): string {
  const cards: string[] = [];
  for (const r of relatives) {
    if (r.is_self) continue;
    const parts = r.full_name.trim().split(/\s+/);
    const given = parts[0] ?? '';
    const family = parts.slice(1).join(' ');
    const lines = [
      'BEGIN:VCARD',
      'VERSION:3.0',
      `FN:${vcfEscape(r.full_name.trim())}`,
      `N:${vcfEscape(family)};${vcfEscape(given)};;;`,
    ];
    if (r.nickname?.trim()) lines.push(`NICKNAME:${vcfEscape(r.nickname.trim())}`);
    if (r.phone?.trim()) lines.push(`TEL;TYPE=CELL:${r.phone.trim()}`);
    if (r.email?.trim()) lines.push(`EMAIL:${r.email.trim()}`);
    if (r.birth_date) lines.push(`BDAY:${r.birth_date.slice(0, 10)}`);
    if (r.city?.trim()) lines.push(`ADR;TYPE=HOME:;;;${vcfEscape(r.city.trim())};;;`);
    lines.push('NOTE:Exported from Aangan', 'END:VCARD');
    cards.push(lines.join('\r\n'));
  }
  return cards.length ? `${cards.join('\r\n')}\r\n` : '';
}

export function downloadVcfContacts(
  relatives: Pick<Relative, 'full_name' | 'nickname' | 'phone' | 'email' | 'birth_date' | 'city' | 'is_self'>[]
): number {
  const count = relatives.filter((r) => !r.is_self).length;
  const content = exportVcfContacts(relatives);
  if (!content) return 0;
  const blob = new Blob([content], { type: 'text/vcard;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `aangan-family-${new Date().toISOString().slice(0, 10)}.vcf`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
  return count;
}

interface NativeContactResult {
  name?: string[];
  tel?: string[];
  email?: string[];
  address?: Array<{ city?: string }>;
}

interface NavigatorWithContacts extends Navigator {
  contacts?: {
    getProperties?: () => Promise<string[]>;
    select?: (props: string[], options?: { multiple?: boolean }) => Promise<NativeContactResult[]>;
  };
}

export function isContactPickerSupported(): boolean {
  if (typeof navigator === 'undefined' || typeof window === 'undefined') return false;
  const nav = navigator as NavigatorWithContacts;
  return Boolean(nav.contacts && typeof nav.contacts.select === 'function' && 'ContactsManager' in window);
}

/** One-tap opt-in Android Chrome Contact Picker API (zero persistent READ_CONTACTS permission). */
export async function pickPhoneContacts(): Promise<ParsedContact[]> {
  const nav = navigator as NavigatorWithContacts;
  if (!nav.contacts?.select) return [];
  const desired = ['name', 'tel', 'email', 'address'];
  let props = ['name', 'tel'];
  if (typeof nav.contacts.getProperties === 'function') {
    const supported = await nav.contacts.getProperties();
    const matched = desired.filter((p) => supported.includes(p));
    if (matched.length > 0) props = matched;
  }
  const picked = await nav.contacts.select(props, { multiple: true });
  return picked
    .map((entry) => {
      const full_name = (entry.name?.[0] ?? '').trim().slice(0, 120);
      if (!full_name) return null;
      const item: ParsedContact = {
        full_name,
        phone: (entry.tel?.[0] ?? '').trim().slice(0, 40) || null,
        email: (entry.email?.[0] ?? '').trim().slice(0, 160) || null,
        birth_date: null,
        city: (entry.address?.[0]?.city ?? '').trim().slice(0, 100) || null,
      };
      return item;
    })
    .filter((c): c is ParsedContact => c !== null);
}
