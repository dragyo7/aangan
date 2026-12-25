import { Link } from 'react-router-dom';
import { ArrowLeft, ShieldCheck } from 'lucide-react';
import { Card } from '../components/ui';

export function PrivacyPage() {
  return (
    <main className="aangan-surface min-h-screen px-4 py-10 text-ink">
      <div className="mx-auto max-w-3xl space-y-6">
        <Link
          to="/auth"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-tulsi hover:underline"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Aangan
        </Link>

        <header>
          <div className="mb-3 inline-flex items-center gap-2 rounded-full bg-tulsi-soft px-3 py-1 text-xs font-medium text-tulsi">
            <ShieldCheck className="h-3.5 w-3.5" />
            Pilot Draft · Review by counsel before public GA
          </div>
          <h1 className="font-display text-4xl font-semibold text-ink">Privacy Policy</h1>
          <p className="mt-2 text-sm text-ink-muted">
            Last updated: December 25, 2026 · Plain-language summary of how Aangan actually handles your family data today.
          </p>
        </header>

        <Card className="space-y-5 p-6 text-sm leading-relaxed text-ink sm:p-8">
          <section>
            <h2 className="font-display text-2xl font-semibold">1. What you save stays private to your account</h2>
            <p className="mt-1.5 text-ink-muted">
              Your relatives, relationship edges, reminders, notes, approved memories, and timeline
              events are isolated per account via server-side authentication and PostgreSQL Row
              Level Security (in hosted Supabase deployments). Aangan is not a social network and does
              not sell or advertise against family information.
            </p>
          </section>

          <section>
            <h2 className="font-display text-2xl font-semibold">2. Voice notes are consent-first and not stored</h2>
            <p className="mt-1.5 text-ink-muted">
              Voice capture requires explicit opt-in and stops at 30 seconds. Audio bytes are read
              into memory strictly to forward to the backend speech-to-text service (Sarvam AI{' '}
              <code>saaras:v4</code> when configured) and are discarded immediately after returning
              your transcript. Raw audio files are never saved to disk, the database, or object storage.
            </p>
          </section>

          <section>
            <h2 className="font-display text-2xl font-semibold">3. AI proposals require your explicit approval</h2>
            <p className="mt-1.5 text-ink-muted">
              When Sarvam AI is enabled on the backend, post-call notes are processed server-side to
              suggest draft memories. Every proposal links to its source note and remains{' '}
              <strong>pending</strong> until you approve, edit, or reject it. Deterministic safety
              filters strip detected credentials (such as OTPs, Aadhaar, PAN, UPI VPAs, payment
              cards, passwords, and encoded tokens) before proposals enter the approval queue.
            </p>
          </section>

          <section>
            <h2 className="font-display text-2xl font-semibold">4. Elder links are scoped, expiring, and revocable</h2>
            <p className="mt-1.5 text-ink-muted">
              Shared elder links store only a SHA-256 hash of the share token, expire automatically,
              and can be revoked instantly from Settings. Opening an elder link shows only the
              greeting message you wrote, the relative’s first name, and your display name — never
              private notes, memories, or other relatives.
            </p>
          </section>

          <section>
            <h2 className="font-display text-2xl font-semibold">5. No voice cloning or deceptive AI</h2>
            <p className="mt-1.5 text-ink-muted">
              Aangan never clones family voices or pretends to be a human relative. Family
              relationship labels are calculated deterministically from your tree edges — never
              guessed by a language model.
            </p>
          </section>

          <section>
            <h2 className="font-display text-2xl font-semibold">6. Export &amp; permanent deletion</h2>
            <p className="mt-1.5 text-ink-muted">
              Inside <strong>Settings → Privacy</strong>, you can download a JSON copy of your
              family data anytime or permanently delete all your Aangan family records (which also
              evicts scoped cached TTS audio). In Supabase Auth deployments, removing your underlying
              login identity can be requested through pilot support.
            </p>
          </section>

          <section className="rounded-xl bg-courtyard/60 p-4 text-xs text-ink-muted">
            Note: This document accurately describes Aangan’s pilot implementation and does not
            constitute a formal legal compliance certification (e.g., GDPR/DPDP audit). Formal
            legal review is required before broad public launch.
          </section>
        </Card>
      </div>
    </main>
  );
}
