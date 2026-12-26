import { describe, expect, it } from 'vitest';
import { getUpcomingFestivals } from './festivals';

describe('getUpcomingFestivals', () => {
  it('returns festivals within the requested window sorted ascending', () => {
    const list = getUpcomingFestivals(new Date('2026-12-26T00:00:00Z'), 30, 2);
    expect(list.length).toBe(2);
    expect(list[0].name).toBe('New Year');
    expect(list[0].daysUntil).toBe(6);
    expect(list[1].name).toContain('Makar Sankranti');
    expect(list[1].daysUntil).toBe(19);
  });

  it('respects maxCount and ignores past festivals', () => {
    const list = getUpcomingFestivals(new Date('2027-01-02T00:00:00Z'), 30, 1);
    expect(list.length).toBe(1);
    expect(list[0].id).toBe('sankranti-2027');
  });
});
