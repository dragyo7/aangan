import { describe, expect, it } from 'vitest';
import { exportVcfContacts, parseVcfContacts } from './vcard';

describe('parseVcfContacts', () => {
  it('parses vCard 3.0/4.0 contacts with folded lines, phone, email, birthday, and city', () => {
    const sample = [
      'BEGIN:VCARD',
      'VERSION:3.0',
      'FN:Kamla',
      ' Sharma',
      'TEL;TYPE=CELL:+91 98000 00004',
      'EMAIL;TYPE=HOME:kamla@example.com',
      'BDAY:1950-05-12',
      'ADR;TYPE=HOME:;;12 MG Road;Udaipur;RJ;313001;India',
      'END:VCARD',
      'BEGIN:VCARD',
      'VERSION:4.0',
      'FN:Mama ji',
      'TEL:+91-98000-00009',
      'BDAY:19680720',
      'END:VCARD',
      'BEGIN:VCARD',
      'VERSION:3.0',
      'TEL:+91-99999-99999',
      'END:VCARD',
    ].join('\r\n');

    const contacts = parseVcfContacts(sample);
    expect(contacts).toHaveLength(2);
    expect(contacts[0]).toEqual({
      full_name: 'KamlaSharma',
      phone: '+91 98000 00004',
      email: 'kamla@example.com',
      birth_date: '1950-05-12',
      city: 'Udaipur',
    });
    expect(contacts[1]).toEqual({
      full_name: 'Mama ji',
      phone: '+91-98000-00009',
      email: null,
      birth_date: '1968-07-20',
      city: null,
    });
  });

  it('ignores malformed birthdays cleanly and falls back to N when FN is omitted', () => {
    const contacts = parseVcfContacts(
      'BEGIN:VCARD\nFN:Test\nBDAY:--0512\nEND:VCARD\nBEGIN:VCARD\nN:Sharma;Rajesh;;;\nTEL:+919800000001\nEND:VCARD'
    );
    expect(contacts).toHaveLength(2);
    expect(contacts[0].birth_date).toBeNull();
    expect(contacts[1].full_name).toBe('Rajesh Sharma');
  });

  it('round-trips exported contacts and omits self profile', () => {
    const vcf = exportVcfContacts([
      { full_name: 'Aarav', nickname: null, phone: null, email: null, birth_date: null, city: null, is_self: true },
      {
        full_name: 'Kamla Sharma',
        nickname: 'Dadi',
        phone: '+91 98000 00004',
        email: 'kamla@example.com',
        birth_date: '1950-05-12',
        city: 'Udaipur',
        is_self: false,
      },
    ]);
    expect(vcf).not.toContain('Aarav');
    const parsed = parseVcfContacts(vcf);
    expect(parsed).toHaveLength(1);
    expect(parsed[0]).toEqual({
      full_name: 'Kamla Sharma',
      phone: '+91 98000 00004',
      email: 'kamla@example.com',
      birth_date: '1950-05-12',
      city: 'Udaipur',
    });
  });
});
