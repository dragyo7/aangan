import { Link } from 'react-router-dom';
import { ArrowLeft, FileText } from 'lucide-react';
import { Card } from '../components/ui';

export function TermsPage() {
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
          <div className="mb-3 inline-flex items-center gap-2 rounded-full bg-courtyard px-3 py-1 text-xs font-medium text-ink-muted">
            <FileText className="h-3.5 w-3.5" />
            Pilot Draft · Review by counsel before public GA
          </div>
          <h1 className="font-display text-4xl font-semibold text-ink">Terms of Service</h1>
          <p className="mt-2 text-sm text-ink-muted">
            Last updated: December 25, 2026 · Straightforward terms for the controlled Aangan family pilot.
          </p>
        </header>

        <Card className="space-y-5 p-6 text-sm leading-relaxed text-ink sm:p-8">
          <section>
            <h2 className="font-display text-2xl font-semibold">1. Controlled pilot scope</h2>
            <p className="mt-1.5 text-ink-muted">
              Aangan is offered as a private family-relationship companion pilot. Please use only
              information you are comfortable saving and have consent to record (for voice clips).
            </p>
          </section>

          <section>
            <h2 className="font-display text-2xl font-semibold">2. Not medical, legal, or emergency advice</h2>
            <p className="mt-1.5 text-ink-muted">
              Aangan helps you remember everyday family details and plan warm check-ins. It is not a
              healthcare record system, emergency alert service, or substitute for professional
              medical or legal advice.
            </p>
          </section>

          <section>
            <h2 className="font-display text-2xl font-semibold">3. AI-assisted drafts</h2>
            <p className="mt-1.5 text-ink-muted">
              AI-generated transcripts, memory proposals, and conversation starters may occasionally
              be incomplete or inaccurate. Please review and edit them before saving or acting on
              them. Never enter passwords, OTPs, bank details, or government ID numbers into notes.
            </p>
          </section>

          <section>
            <h2 className="font-display text-2xl font-semibold">4. Respectful use</h2>
            <p className="mt-1.5 text-ink-muted">
              You agree not to abuse elder links, attempt unauthorized access to other families’
              data, or use Aangan for automated harassment, impersonation, or illegal purposes.
            </p>
          </section>

          <section>
            <h2 className="font-display text-2xl font-semibold">5. Leaving anytime</h2>
            <p className="mt-1.5 text-ink-muted">
              You may export your family data as JSON and permanently delete your Aangan records
              from Settings at any time.
            </p>
          </section>
        </Card>
      </div>
    </main>
  );
}
