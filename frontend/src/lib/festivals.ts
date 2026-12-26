/** Calm, India-aware seasonal & festival prompts (zero guilt, zero spam).
 * Note: Lunar festival dates vary by region/calendar; dates below cover 2026–2028.
 */
export interface FestivalPrompt {
  id: string;
  name: string;
  date: string; // YYYY-MM-DD
  greetingHint: string;
  approximate?: boolean;
}

const FESTIVALS: FestivalPrompt[] = [
  // Late 2026 / 2027
  { id: 'new-year-2027', name: 'New Year', date: '2027-01-01', greetingHint: 'Wishing you a calm, healthy, and joyful new year!' },
  { id: 'sankranti-2027', name: 'Makar Sankranti / Pongal', date: '2027-01-14', greetingHint: 'Warm wishes for Makar Sankranti and Pongal!' },
  { id: 'holi-2027', name: 'Holi', date: '2027-03-22', greetingHint: 'Sending warm colours and love for Holi!', approximate: true },
  { id: 'eid-fitr-2027', name: 'Eid al-Fitr', date: '2027-03-10', greetingHint: 'Eid Mubarak! Thinking of you and sending warm wishes.', approximate: true },
  { id: 'gudi-padwa-2027', name: 'Gudi Padwa / Ugadi', date: '2027-04-07', greetingHint: 'Warm wishes for a bright and peaceful new year!', approximate: true },
  { id: 'baisakhi-2027', name: 'Baisakhi / Vishu', date: '2027-04-14', greetingHint: 'Warm wishes for Baisakhi and Vishu!' },
  { id: 'rakhi-2027', name: 'Raksha Bandhan', date: '2027-08-17', greetingHint: 'Thinking of you warmly on Raksha Bandhan!', approximate: true },
  { id: 'onam-2027', name: 'Onam', date: '2027-09-12', greetingHint: 'Happy Onam! Hope your home is full of warmth and good food.', approximate: true },
  { id: 'dussehra-2027', name: 'Dussehra / Vijayadashami', date: '2027-10-09', greetingHint: 'Warm Dussehra wishes to you and everyone at home!', approximate: true },
  { id: 'diwali-2027', name: 'Diwali', date: '2027-10-29', greetingHint: 'Happy Diwali! Wishing you light, peace, and good health.', approximate: true },
  { id: 'christmas-2027', name: 'Christmas', date: '2027-12-25', greetingHint: 'Merry Christmas! Sending warm wishes from afar.' },
  // 2028
  { id: 'new-year-2028', name: 'New Year', date: '2028-01-01', greetingHint: 'Wishing you a calm, healthy, and joyful new year!' },
  { id: 'sankranti-2028', name: 'Makar Sankranti / Pongal', date: '2028-01-14', greetingHint: 'Warm wishes for Makar Sankranti and Pongal!' },
  { id: 'holi-2028', name: 'Holi', date: '2028-03-11', greetingHint: 'Sending warm colours and love for Holi!', approximate: true },
  { id: 'diwali-2028', name: 'Diwali', date: '2028-10-17', greetingHint: 'Happy Diwali! Wishing you light, peace, and good health.', approximate: true },
  { id: 'christmas-2028', name: 'Christmas', date: '2028-12-25', greetingHint: 'Merry Christmas! Sending warm wishes from afar.' },
];

export interface UpcomingFestival extends FestivalPrompt {
  daysUntil: number;
}

export function getUpcomingFestivals(now: Date = new Date(), windowDays = 45, maxCount = 2): UpcomingFestival[] {
  const startOfToday = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate());
  return FESTIVALS.map((f) => {
    const [y, m, d] = f.date.split('-').map(Number);
    const target = Date.UTC(y, m - 1, d);
    const daysUntil = Math.round((target - startOfToday) / 86_400_000);
    return { ...f, daysUntil };
  })
    .filter((f) => f.daysUntil >= 0 && f.daysUntil <= windowDays)
    .sort((a, b) => a.daysUntil - b.daysUntil)
    .slice(0, maxCount);
}
