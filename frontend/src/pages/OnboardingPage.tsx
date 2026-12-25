import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Sprout, Users } from 'lucide-react';
import { api } from '../lib/api';
import { useAuth } from '../lib/auth';
import type { FamilySpace } from '../types/api';
import { LANGUAGE_OPTIONS } from '../lib/utils';
import { Button, Card, Input, Label, Select } from '../components/ui';

export function OnboardingPage() {
  const { user, updateFamilySpace } = useAuth();
  const navigate = useNavigate();

  const [displayName, setDisplayName] = useState(user?.family_space.display_name ?? '');
  const [familyName, setFamilyName] = useState(user?.family_space.family_name ?? 'Our Aangan');
  const [language, setLanguage] = useState(user?.family_space.preferred_language ?? 'en-IN');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const saveAndContinue = async (seedDemo: boolean) => {
    setBusy(true);
    setError(null);
    try {
      const updated = await api.patch<FamilySpace>('/api/v1/auth/onboarding', {
        display_name: displayName.trim() || 'Me',
        family_name: familyName.trim() || 'Our Aangan',
        preferred_language: language,
        onboarding_completed: true,
      });
      updateFamilySpace(updated);
      if (seedDemo) {
        await api.post('/api/v1/demo/seed');
      }
      navigate(seedDemo ? '/' : '/relatives');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not complete onboarding.');
    } finally {
      setBusy(false);
    }
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    void saveAndContinue(false);
  };

  return (
    <div className="aangan-surface flex min-h-screen items-center justify-center px-4 py-12">
      <div className="w-full max-w-xl space-y-6">
        <div className="text-center">
          <img src="/favicon.svg" alt="Aangan" className="mx-auto mb-3 h-12 w-12 rounded-2xl shadow-sm" />
          <h1 className="font-display text-4xl font-semibold text-ink">Welcome to your Aangan</h1>
          <p className="mt-2 text-sm text-ink-muted">
            Personalize your private family courtyard, then start fresh or explore a clearly
            labeled sample family.
          </p>
        </div>

        <Card className="p-6 sm:p-8">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <Label htmlFor="onb-name">How should your family see your name?</Label>
              <Input
                id="onb-name"
                required
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                placeholder="e.g. Aarav"
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <Label htmlFor="onb-family">Family space name</Label>
                <Input
                  id="onb-family"
                  value={familyName}
                  onChange={(e) => setFamilyName(e.target.value)}
                  placeholder="e.g. Sharma Aangan"
                />
              </div>
              <div>
                <Label htmlFor="onb-lang">Primary language</Label>
                <Select
                  id="onb-lang"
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

            {error && <p className="text-sm text-clay-red">{error}</p>}

            <div className="grid gap-3 pt-3 sm:grid-cols-2">
              <Button type="submit" size="lg" disabled={busy}>
                <Users className="h-4 w-4" />
                Start adding my family
                <ArrowRight className="h-4 w-4" />
              </Button>
              <Button
                type="button"
                variant="outline"
                size="lg"
                disabled={busy}
                onClick={() => saveAndContinue(true)}
              >
                <Sprout className="h-4 w-4 text-tulsi" />
                Load [DEMO] sample family
              </Button>
            </div>
            <p className="text-center text-xs text-ink-muted">
              Demo records are explicitly tagged <code>[DEMO]</code> and can be edited or deleted anytime.
            </p>
          </form>
        </Card>
      </div>
    </div>
  );
}
