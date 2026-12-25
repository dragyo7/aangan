import { Link } from 'react-router-dom';
import { EyeOff, HeartHandshake, Link2Off, Lock, Mic, Trash2 } from 'lucide-react';
import { Card } from './ui';

export function PrivacyCard() {
  const items = [
    {
      icon: Lock,
      title: 'Private by default',
      desc: 'Your family profiles, notes, and reminders are scoped exclusively to your account with database-level Row Level Security in Supabase.',
    },
    {
      icon: HeartHandshake,
      title: 'You approve every memory',
      desc: 'AI only proposes drafts from your notes. Nothing enters a relative’s profile or preparation card until you explicitly approve it.',
    },
    {
      icon: Mic,
      title: 'Consent-first voice notes',
      desc: 'Voice recordings require explicit opt-in, stop automatically at 30 seconds, and can always be edited or replaced with typed notes.',
    },
    {
      icon: Link2Off,
      title: 'Scoped, revocable elder links',
      desc: 'Shared elder greetings expire automatically, can be revoked anytime, and never expose private notes or the rest of your family tree.',
    },
    {
      icon: EyeOff,
      title: 'No manipulation or fabrication',
      desc: 'No guilt streaks, no AI pretending to be family, no voice cloning, and kinship labels are derived strictly from structured graph edges.',
    },
    {
      icon: Trash2,
      title: 'Complete data deletion',
      desc: 'Deleting a relative permanently removes their relationships, notes, memories, reminders, timeline events, and shared elder links.',
    },
  ];

  return (
    <Card className="p-5 md:p-6">
      <div className="mb-4">
        <h2 className="font-display text-2xl font-semibold text-ink">Privacy &amp; Safety Promise</h2>
        <p className="mt-1 text-sm text-ink-muted">
          Aangan is designed like a private family home—calm, honest, and always under your control.
        </p>
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        {items.map(({ icon: Icon, title, desc }) => (
          <div key={title} className="flex items-start gap-3 rounded-xl bg-courtyard/60 p-3.5">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-tulsi-soft text-tulsi">
              <Icon className="h-4 w-4" />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-ink">{title}</h3>
              <p className="mt-0.5 text-xs leading-relaxed text-ink-muted">{desc}</p>
            </div>
          </div>
        ))}
      </div>
      <p className="mt-4 text-xs text-ink-muted">
        Read our plain-language{' '}
        <Link to="/privacy" className="font-medium text-tulsi hover:underline">
          Privacy Policy
        </Link>{' '}
        and{' '}
        <Link to="/terms" className="font-medium text-tulsi hover:underline">
          Terms of Service
        </Link>{' '}
        (pilot drafts).
      </p>
    </Card>
  );
}
