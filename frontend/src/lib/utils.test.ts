import { describe, expect, it } from 'vitest';
import { cleanCategory, getInitials, languageLabel, relationshipDisplay } from './utils';

describe('Aangan UI utility helpers', () => {
  it('computes clean initials', () => {
    expect(getInitials('Kamla Sharma')).toBe('KS');
    expect(getInitials('Dadi')).toBe('DA');
  });

  it('prefers override label over derived kinship', () => {
    expect(
      relationshipDisplay({
        relationship_override: 'Badi Dadi',
        relationship_label: 'Grandmother',
        derived_kinship: {
          from_relative_id: 'a',
          to_relative_id: 'b',
          english_label: 'Paternal Grandmother',
          indian_label: 'Dadi ji',
          side: 'paternal',
          confidence: 'exact',
          path_steps: ['U', 'U'],
          path_names: ['A', 'B', 'C'],
          explanation: 'test',
          override_label: 'Badi Dadi',
        },
      })
    ).toBe('Badi Dadi');
  });

  it('formats derived Indian & English kinship clearly', () => {
    expect(
      relationshipDisplay({
        relationship_override: null,
        relationship_label: null,
        derived_kinship: {
          from_relative_id: 'a',
          to_relative_id: 'b',
          english_label: 'Maternal Uncle',
          indian_label: 'Mama ji',
          side: 'maternal',
          confidence: 'exact',
          path_steps: ['U', 'B'],
          path_names: ['A', 'M', 'U'],
          explanation: 'test',
          override_label: null,
        },
      })
    ).toBe('Mama ji · Maternal Uncle');
  });

  it('formats language labels and categories', () => {
    expect(languageLabel('hi-IN')).toContain('Hindi');
    expect(cleanCategory('life_update')).toBe('Life Update');
  });
});
