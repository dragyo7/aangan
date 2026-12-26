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
            Pilot Draft · Pending legal counsel review before public GA
          </div>
          <h1 className="font-display text-4xl font-semibold text-ink">Privacy Policy</h1>
          <p className="mt-2 text-sm text-ink-muted">
            Last updated: December 26, 2026 · Plain-language summary matching Aangan’s actual implementation.
          </p>
        </header>

        <Card className="space-y-6 p-6 text-sm leading-relaxed text-ink sm:p-8">
          <section>
            <h2 className="font-display text-2xl font-semibold">1. What data Aangan handles</h2>
            <ul className="mt-2 list-disc space-y-1.5 pl-5 text-ink-muted">
              <li><strong>Account &amp; authentication:</strong> Email and auth metadata via Supabase Auth (production) or local SQLite auth (offline dev).</li>
              <li><strong>Family courtyard data:</strong> Display name, family name, preferred language, relatives, relationship edges, important dates, and call reminders.</li>
              <li><strong>Notes, memories &amp; timeline:</strong> Post-call reflections, source-linked memory proposals (pending until you approve), and activity history. Deleting a memory or note removes its content from <code>timeline_events</code>.</li>
              <li><strong>Elder links &amp; replies:</strong> Greeting message, language code, expiry, revocation timestamp, reply messages (capped at 25 per link), and a <code>SHA-256</code> hash of the share token.</li>
              <li><strong>Session &amp; draft storage (browser):</strong> Access/refresh tokens are stored in <code>localStorage</code> with single-flight renewal (<code>navigator.locks</code> when supported). Unsaved note drafts are held briefly in <code>sessionStorage</code> so expired sessions never wipe what you typed.</li>
            </ul>
          </section>

          <section>
            <h2 className="font-display text-2xl font-semibold">2. Tenant isolation &amp; database security</h2>
            <p className="mt-1.5 text-ink-muted">
              Every query derives <code>owner_id</code> from server-verified tokens — never from client payloads.
              In hosted Supabase PostgreSQL, Row Level Security (RLS) is enabled across all <strong>10/10</strong>{' '}
              <code>public.*</code> tables with zero <code>anon</code> table access, backed by <strong>11</strong>{' '}
              composite same-owner foreign keys preventing cross-family references even in SQL. Aangan is not a
              social network, shows no ads, and does not sell or train on family data.
            </p>
          </section>

          <section>
            <h2 className="font-display text-2xl font-semibold">3. Consent-first voice notes (never persisted)</h2>
            <p className="mt-1.5 text-ink-muted">
              Voice capture requires explicit opt-in (<code>consent_given=true</code>) and stops at 30 seconds.
              Uploads are inspected for container signature and duration (unverified-duration streams are capped
              at 1 MB), forwarded in memory to Sarvam AI (<code>saaras:v4</code> when configured), and discarded
              immediately after returning your transcript. Zero audio files are stored in database tables or
              object storage buckets.
            </p>
          </section>

          <section>
            <h2 className="font-display text-2xl font-semibold">4. Pre-send &amp; post-LLM safety for AI processing</h2>
            <p className="mt-1.5 text-ink-muted">
              All Sarvam AI requests (<code>saaras:v4</code>, <code>sarvam-105b</code>, <code>bulbul:v4-flash</code>,{' '}
              <code>sarvam-translate:v1</code>) execute strictly on the backend — never from the browser.
              Before text reaches the model, deterministic filters (<code>redact_sensitive_sentences()</code>)
              drop sentences containing detected OTPs, PINs (preserving 6-digit Indian postal PIN codes),
              Aadhaar/PAN/IFSC patterns, UPI VPAs, payment cards, passwords, Devanagari digits, Hindi/Marathi
              credential keywords, or base64/hex encoded tokens. Model outputs are re-screened before entering
              your approval queue. Every AI memory proposal starts as <code>pending</code> and requires explicit approval.
            </p>
            <p className="mt-2 text-xs text-ink-muted">
              Regex-based redaction lowers accidental exposure risk, but cannot catch every novel secret format.
              Please never enter passwords, OTPs, bank details, or government ID numbers into notes.
            </p>
          </section>

          <section>
            <h2 className="font-display text-2xl font-semibold">5. Scoped, expiring &amp; revocable elder links</h2>
            <p className="mt-1.5 text-ink-muted">
              Elder links use 256-bit random tokens stored only as <code>SHA-256</code> hashes. Public pages
              expose only the greeting message you wrote, the relative’s first name, your display name, and
              language/expiry status — never private notes, memories, phone numbers, or other relatives.
              Links expire automatically, can be revoked instantly (returning <code>HTTP 410 Gone</code>),
              cap replies at 25, send <code>no-store, private</code> and <code>no-referrer</code> headers,
              and redact tokens from backend logs. Synthesized TTS audio is cached briefly in memory only,
              strictly scoped to the link/owner, and evicted immediately on revocation or deletion.
            </p>
          </section>

          <section>
            <h2 className="font-display text-2xl font-semibold">6. Deterministic kinship &amp; no voice cloning</h2>
            <p className="mt-1.5 text-ink-muted">
              Relationship labels (Dadi, Dada, Nana, Nani, Chacha, Mama, etc.) are calculated deterministically
              from your authored tree edges — never guessed by an AI model. Aangan never clones family voices
              or pretends to be a human relative.
            </p>
          </section>

          <section>
            <h2 className="font-display text-2xl font-semibold">7. Data export, permanent deletion &amp; cookies</h2>
            <p className="mt-1.5 text-ink-muted">
              Inside <strong>Settings → Privacy</strong>, you can download a JSON copy of all your family data
              (<code>GET /api/v1/auth/export</code>, excluding token hashes and auth secrets; rate-limited 5/min)
              or permanently erase your account (<code>DELETE /api/v1/auth/me</code>). Deletion evicts scoped
              TTS cache entries, deletes all app rows child-to-parent, and in PostgreSQL attempts to delete
              your login identity in <code>auth.users</code> (if the database role cannot remove it directly,
              the API tells you explicitly so support can complete removal).
            </p>
          </section>

          <section>
            <h2 className="font-display text-2xl font-semibold">8. Security headers, third-party processors &amp; contact</h2>
            <p className="mt-1.5 text-ink-muted">
              Production enforces strict <code>Content-Security-Policy</code>, <code>HSTS</code>,{' '}
              <code>X-Frame-Options: DENY</code>, <code>X-Content-Type-Options: nosniff</code>, and{' '}
              <code>Referrer-Policy: no-referrer</code>. Sub-processors used in hosted mode: Vercel (hosting),
              Supabase (auth &amp; PostgreSQL), and Sarvam AI (optional backend-only speech, LLM, TTS, and
              translation). To report a security issue, see <code>SECURITY.md</code> in the repository.
            </p>
          </section>

          <section className="rounded-xl bg-courtyard/60 p-4 text-xs text-ink-muted">
            Note: This pilot policy accurately documents Aangan’s current technical behaviour and is not a
            formal legal certification (e.g., DPDP Act 2023 / GDPR audit). Formal legal review is required
            before broad public launch.
          </section>
        </Card>
      </div>
    </main>
  );
}
