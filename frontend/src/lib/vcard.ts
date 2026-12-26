/** Zero-dependency client-side vCard (.vcf) parser for opt-in family contact import.
 * Runs 100% locally in the browser — nothing is uploaded until the user checks & confirms entries.
 */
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
