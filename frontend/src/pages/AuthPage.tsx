import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { HeartHandshake, ShieldCheck, Sparkles, TreePine } from 'lucide-react';
import { useAuth } from '../lib/auth';
import { LANGUAGE_OPTIONS } from '../lib/utils';
import { Button, Card, Input, Label, Select } from '../components/ui';

export function AuthPage() {
  const { login, register } = useAuth();
  const navigate = useNavigate();

  const [mode, setMode] = useState<'login' | 'register'>('register');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [familyName, setFamilyName] = useState('Our Aangan');
  const [language, setLanguage] = useState('en-IN');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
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
    <div className="aangan-surface flex min-h-screen flex-col items-center justify-center px-4 py-10">
      <div className="grid w-full max-w-5xl items-center gap-10 lg:grid-cols-2 lg:gap-14">
        {/* Story Column */}
        <div className="space-y-6">
          <div className="flex items-center gap-3">
            <img src="/favicon.svg" alt="Aangan" className="h-11 w-11 rounded-xl shadow-sm" />
            <span className="font-display text-3xl font-semibold text-tulsi">Aangan</span>
          </div>
          <h1 className="font-display text-4xl font-semibold leading-tight text-ink sm:text-5xl">
            The little things that keep us close.
          </h1>
          <p className="max-w-lg text-base leading-relaxed text-ink-muted">
            A private family relationship companion that helps you remember what matters, prepare
            for warm phone calls, jot down short post-call notes, and preserve memories you
            explicitly approve.
          </p>

          <div className="space-y-3 pt-2">
            {[
              {
                icon: TreePine,
                text: 'Deterministic family tree & Indian Rishta labels—never guessed by AI.',
              },
              {
                icon: Sparkles,
                text: 'Post-call notes propose memories you edit and approve before saving.',
              },
              {
                icon: HeartHandshake,
                text: 'Warm, expiring, revocable links designed specifically for elders.',
              },
              {
                icon: ShieldCheck,
                text: 'Private by default. Zero social feeds, streaks, or guilt metrics.',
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
        <Card className="p-6 sm:p-8">
          <div className="mb-6 flex rounded-xl bg-courtyard p-1">
            <button
              type="button"
              onClick={() => {
                setMode('register');
                setError(null);
              }}
              className={`flex-1 cursor-pointer rounded-lg py-2 text-sm font-medium transition-colors ${
                mode === 'register' ? 'bg-surface text-ink shadow-sm' : 'text-ink-muted hover:text-ink'
              }`}
            >
              Create account
            </button>
            <button
              type="button"
              onClick={() => {
                setMode('login');
                setError(null);
              }}
              className={`flex-1 cursor-pointer rounded-lg py-2 text-sm font-medium transition-colors ${
                mode === 'login' ? 'bg-surface text-ink shadow-sm' : 'text-ink-muted hover:text-ink'
              }`}
            >
              Sign in
            </button>
          </div>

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

            <div>
              <Label htmlFor="auth-password">Password</Label>
              <Input
                id="auth-password"
                type="password"
                autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                required
                minLength={mode === 'register' ? 8 : 1}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={mode === 'register' ? 'At least 8 characters' : 'Your password'}
              />
            </div>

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
                : 'Sign in'}
            </Button>
          </form>
        </Card>
      </div>
    </div>
  );
}
