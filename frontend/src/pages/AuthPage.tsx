import { useEffect, useState, type FormEvent } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, HeartHandshake, ShieldCheck, Sparkles, TreePine } from 'lucide-react';
import { useAuth } from '../lib/auth';
import { LANGUAGE_OPTIONS } from '../lib/utils';
import { Button, Card, Input, Label, Select } from '../components/ui';

type AuthMode = 'register' | 'login' | 'forgot' | 'reset';

const AUTH_ERROR_MESSAGES: Record<string, string> = {
  otp_expired: 'This link has expired. Please request a fresh password reset email below.',
  access_denied: 'This link could not be verified. Please request a new password reset email below.',
};

function parseHashParams(): URLSearchParams {
  const raw = window.location.hash.startsWith('#')
    ? window.location.hash.slice(1)
    : window.location.hash;
  return new URLSearchParams(raw);
}

export function AuthPage() {
  const { login, register, requestPasswordReset, completePasswordReset, sessionExpired, demoAvailable, startDemo } =
    useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [mode, setMode] = useState<AuthMode>(sessionExpired ? 'login' : 'register');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [displayName, setDisplayName] = useState('');
  const [familyName, setFamilyName] = useState('');
  const [language, setLanguage] = useState('en-IN');
  const [recoveryToken, setRecoveryToken] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(
    sessionExpired ? 'Your session ended. Sign in again; any unsaved note is still here in this tab.' : null
  );
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    const hash = parseHashParams();
    const errCode = hash.get('error_code');
    const errDesc = hash.get('error_description');
    const type = hash.get('type');
    const accessToken = hash.get('access_token');

    if (errCode || errDesc) {
      setMode('forgot');
      // Never reflect arbitrary URL-supplied error_description text (prevents phishing/text spoofing).
      setError(
        (errCode && AUTH_ERROR_MESSAGES[errCode]) ??
          'This link is invalid or expired. Please request a new password reset email below.'
      );
      window.history.replaceState(null, '', window.location.pathname);
      return;
    }

    if (type === 'recovery' && accessToken) {
      setRecoveryToken(accessToken);
      setMode('reset');
      setNotice('Reset link verified. Choose a new password (at least 8 characters).');
      // Remove token from address bar immediately so it never leaks in referrers or screenshots.
      window.history.replaceState(null, '', window.location.pathname);
    } else if (type === 'signup' && accessToken) {
      setMode('login');
      setNotice('Your email is confirmed! Please sign in to open your Aangan.');
      window.history.replaceState(null, '', window.location.pathname);
    }
  }, [location.hash]);

  const switchMode = (next: AuthMode) => {
    setMode(next);
    setError(null);
    setNotice(null);
    // Clear sensitive recovery/password state whenever switching authentication modes.
    setRecoveryToken(null);
    setPassword('');
    setConfirmPassword('');
  };

  const handleDemo = async () => {
    setError(null);
    setNotice(null);
    setSubmitting(true);
    try {
      await startDemo();
      navigate('/');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not open the demo.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);

    if (mode === 'reset') {
      if (!recoveryToken) {
        setError('Your reset session is missing or expired. Please request a new reset link.');
        setMode('forgot');
        return;
      }
      if (password.length < 8) {
        setError('Please choose a password with at least 8 characters.');
        return;
      }
      if (password !== confirmPassword) {
        setError('Passwords do not match. Please re-enter them.');
        return;
      }
      setSubmitting(true);
      try {
        await completePasswordReset(recoveryToken, password);
        setRecoveryToken(null);
        setPassword('');
        setConfirmPassword('');
        setMode('login');
        setNotice('Password updated! You can now sign in with your new password.');
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Could not update password.');
      } finally {
        setSubmitting(false);
      }
      return;
    }

    if (mode === 'forgot') {
      if (!email.trim()) {
        setError('Please enter your account email address.');
        return;
      }
      setSubmitting(true);
      try {
        const msg = await requestPasswordReset(email);
        setNotice(msg);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Could not send reset email.');
      } finally {
        setSubmitting(false);
      }
      return;
    }

    setSubmitting(true);
    try {
      if (mode === 'login') {
        await login(email.trim(), password);
        navigate('/');
      } else {
        await register({
          email: email.trim(),
          password,
          display_name: displayName.trim(),
          family_name: familyName.trim() || 'Our Aangan',
          preferred_language: language,
        });
        navigate('/onboarding');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="aangan-surface flex min-h-screen flex-col">
      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col items-center justify-center px-4 py-8 sm:py-10">
        <div className="grid w-full items-center gap-8 lg:grid-cols-2 lg:gap-14">
          {/* Story Column */}
          <div className="space-y-5">
            <div className="flex items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <img src="/favicon.svg" alt="Aangan" className="h-10 w-10 rounded-xl shadow-sm sm:h-11 sm:w-11" />
                <div>
                  <span className="font-display block text-3xl font-semibold leading-none text-tulsi">
                    Aangan
                  </span>
                  <span className="text-[11px] text-ink-muted">Your private family courtyard</span>
                </div>
              </div>
              {/* Quick jump for returning mobile users so Sign in is effortless above the fold */}
              <button
                type="button"
                onClick={() => {
                  switchMode('login');
                  document.getElementById('auth-card')?.scrollIntoView({ behavior: 'smooth' });
                }}
                className="cursor-pointer rounded-lg border border-line-strong bg-surface px-3 py-2 text-xs font-medium text-tulsi lg:hidden"
              >
                Sign in
              </button>
            </div>

            <h1 className="font-display text-4xl font-semibold leading-tight text-ink sm:text-5xl">
              The little things that keep us close.
            </h1>
            <p className="max-w-lg text-base leading-relaxed text-ink-muted">
              A quiet, private space to jot a 30-second note after calling home, remember what
              matters before your next call, and send one-tap voice greetings parents and
              grandparents can open right from WhatsApp.
            </p>

            <div className="hidden space-y-3 pt-1 sm:block">
              {[
                {
                  icon: TreePine,
                  text: 'Accurate family tree & relationship labels (Dadi, Nana, Chacha, Maasi) set by you—never guessed by AI.',
                },
                {
                  icon: Sparkles,
                  text: 'Turn quick post-call notes into memory cards—nothing saves until you edit and approve it.',
                },
                {
                  icon: HeartHandshake,
                  text: 'Simple one-tap links for parents & grandparents—no app download or password needed.',
                },
                {
                  icon: ShieldCheck,
                  text: 'Private by default. Zero ads, social feeds, or guilt streaks.',
                },
              ].map(({ icon: Icon, text }) => (
                <div key={text} className="flex items-start gap-3">
                  <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-tulsi-soft text-tulsi">
                    <Icon className="h-4 w-4" />
                  </div>
                  <p className="text-sm text-ink-muted">{text}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Auth Card */}
          <Card id="auth-card" className="p-6 sm:p-8">
            {(mode === 'register' || mode === 'login') && (
              <div role="tablist" aria-label="Authentication mode" className="mb-6 flex rounded-xl bg-courtyard p-1">
                <button
                  type="button"
                  role="tab"
                  aria-selected={mode === 'register'}
                  onClick={() => switchMode('register')}
                  className={`min-h-[44px] flex-1 cursor-pointer rounded-lg py-2 text-sm font-medium transition-colors ${
                    mode === 'register' ? 'bg-surface text-ink shadow-sm' : 'text-ink-muted hover:text-ink'
                  }`}
                >
                  Create account
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={mode === 'login'}
                  onClick={() => switchMode('login')}
                  className={`min-h-[44px] flex-1 cursor-pointer rounded-lg py-2 text-sm font-medium transition-colors ${
                    mode === 'login' ? 'bg-surface text-ink shadow-sm' : 'text-ink-muted hover:text-ink'
                  }`}
                >
                  Sign in
                </button>
              </div>
            )}

            {mode === 'forgot' && (
              <div className="mb-5">
                <h2 className="font-display text-2xl font-semibold text-ink">Reset your password</h2>
                <p className="mt-1 text-sm text-ink-muted">
                  Enter the email address for your Aangan account and we’ll send a reset link.
                </p>
              </div>
            )}

            {mode === 'reset' && (
              <div className="mb-5">
                <h2 className="font-display text-2xl font-semibold text-ink">Choose a new password</h2>
                <p className="mt-1 text-sm text-ink-muted">
                  Pick a strong password with at least 8 characters.
                </p>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              {mode === 'register' && (
                <>
                  <div>
                    <Label htmlFor="auth-name">Your name</Label>
                    <Input
                      id="auth-name"
                      required
                      value={displayName}
                      onChange={(e) => setDisplayName(e.target.value)}
                      placeholder="e.g. Aarav Sharma"
                    />
                  </div>
                  <div className="grid gap-4 sm:grid-cols-2">
                    <div>
                      <Label htmlFor="auth-family">Family space name</Label>
                      <Input
                        id="auth-family"
                        value={familyName}
                        onChange={(e) => setFamilyName(e.target.value)}
                        placeholder="e.g. Sharma Aangan"
                      />
                    </div>
                    <div>
                      <Label htmlFor="auth-lang">Preferred language</Label>
                      <Select
                        id="auth-lang"
                        value={language}
                        onChange={(e) => setLanguage(e.target.value)}
                      >
                        {LANGUAGE_OPTIONS.map((l) => (
                          <option key={l.code} value={l.code}>
                            {l.label}
                          </option>
                        ))}
                      </Select>
                    </div>
                  </div>
                </>
              )}

              {mode !== 'reset' && (
                <div>
                  <Label htmlFor="auth-email">Email</Label>
                  <Input
                    id="auth-email"
                    type="email"
                    autoComplete="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@example.com"
                  />
                </div>
              )}

              {(mode === 'login' || mode === 'register' || mode === 'reset') && (
                <div>
                  <div className="mb-1.5 flex items-center justify-between gap-2">
                    <Label htmlFor="auth-password" className="mb-0">
                      {mode === 'reset' ? 'New password' : 'Password'}
                    </Label>
                    {mode === 'login' && (
                      <button
                        type="button"
                        onClick={() => switchMode('forgot')}
                        className="inline-flex min-h-[44px] cursor-pointer items-center px-1 text-xs font-medium text-tulsi hover:underline"
                      >
                        Forgot password?
                      </button>
                    )}
                  </div>
                  <div className="relative">
                    <Input
                      id="auth-password"
                      type={showPassword ? 'text' : 'password'}
                      autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                      required
                      minLength={mode === 'login' ? 1 : 8}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder={mode === 'login' ? 'Your password' : 'At least 8 characters'}
                      className="pr-12"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((v) => !v)}
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                      className="absolute right-0.5 top-1/2 inline-flex h-11 w-11 -translate-y-1/2 cursor-pointer items-center justify-center rounded-md text-ink-muted hover:bg-courtyard hover:text-ink"
                    >
                      {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  </div>
                </div>
              )}

              {mode === 'reset' && (
                <div>
                  <Label htmlFor="auth-confirm-password">Confirm new password</Label>
                  <Input
                    id="auth-confirm-password"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="new-password"
                    required
                    minLength={8}
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="Re-enter your new password"
                  />
                </div>
              )}

              {notice && (
                <div role="status" className="rounded-xl bg-tulsi-soft px-3.5 py-2.5 text-sm text-tulsi">
                  {notice}
                </div>
              )}

              {error && (
                <div role="alert" className="rounded-xl bg-clay-red-soft px-3.5 py-2.5 text-sm text-clay-red">
                  {error}
                </div>
              )}

              <Button type="submit" size="lg" className="w-full" disabled={submitting}>
                {submitting
                  ? 'Please wait...'
                  : mode === 'register'
                  ? 'Open your private Aangan'
                  : mode === 'login'
                  ? 'Sign in to Aangan'
                  : mode === 'forgot'
                  ? 'Send reset link'
                  : 'Save new password'}
              </Button>

              {demoAvailable && (mode === 'register' || mode === 'login') && (
                <Button
                  type="button"
                  variant="outline"
                  size="lg"
                  className="w-full"
                  disabled={submitting}
                  onClick={() => void handleDemo()}
                >
                  Try a sample family, no signup
                </Button>
              )}

              {(mode === 'forgot' || mode === 'reset') && (
                <button
                  type="button"
                  onClick={() => switchMode('login')}
                  className="block w-full cursor-pointer pt-1 text-center text-xs font-medium text-ink-muted hover:text-ink hover:underline"
                >
                  Back to sign in
                </button>
              )}
            </form>
          </Card>
        </div>
      </main>

      <footer className="border-t border-line/70 px-4 py-4 text-center text-xs text-ink-muted">
        Private by default · You approve every memory ·{' '}
        <a href="/privacy" className="underline hover:text-ink">Privacy Policy</a> ·{' '}
        <a href="/terms" className="underline hover:text-ink">Terms</a>
      </footer>
    </div>
  );
}
