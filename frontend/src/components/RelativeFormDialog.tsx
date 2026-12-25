import { useEffect, useState, type FormEvent } from 'react';
import type { Gender, Relative } from '../types/api';
import { LANGUAGE_OPTIONS } from '../lib/utils';
import { Button, Dialog, Input, Label, Select, Textarea } from './ui';

interface RelativeFormDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  initial?: Relative | null;
  onSubmit: (payload: {
    full_name: string;
    nickname?: string;
    gender: Gender;
    relationship_label?: string;
    relationship_override?: string;
    birth_date?: string | null;
    preferred_language: string;
    phone?: string;
    email?: string;
    city?: string;
    notes?: string;
  }) => Promise<void>;
}

export function RelativeFormDialog({ open, onOpenChange, initial, onSubmit }: RelativeFormDialogProps) {
  const [fullName, setFullName] = useState('');
  const [nickname, setNickname] = useState('');
  const [gender, setGender] = useState<Gender>('unspecified');
  const [relationshipLabel, setRelationshipLabel] = useState('');
  const [relationshipOverride, setRelationshipOverride] = useState('');
  const [birthDate, setBirthDate] = useState('');
  const [language, setLanguage] = useState('hi-IN');
  const [phone, setPhone] = useState('');
  const [email, setEmail] = useState('');
  const [city, setCity] = useState('');
  const [notes, setNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (open) {
      setFullName(initial?.full_name ?? '');
      setNickname(initial?.nickname ?? '');
      setGender(initial?.gender ?? 'unspecified');
      setRelationshipLabel(initial?.relationship_label ?? '');
      setRelationshipOverride(initial?.relationship_override ?? '');
      setBirthDate(initial?.birth_date ?? '');
      setLanguage(initial?.preferred_language ?? 'hi-IN');
      setPhone(initial?.phone ?? '');
      setEmail(initial?.email ?? '');
      setCity(initial?.city ?? '');
      setNotes(initial?.notes ?? '');
      setError(null);
    }
  }, [open, initial]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!fullName.trim()) {
      setError('Please enter their full name.');
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await onSubmit({
        full_name: fullName.trim(),
        nickname: nickname.trim() || undefined,
        gender,
        relationship_label: relationshipLabel.trim() || undefined,
        relationship_override: relationshipOverride.trim() || undefined,
        birth_date: birthDate || null,
        preferred_language: language,
        phone: phone.trim() || undefined,
        email: email.trim() || undefined,
        city: city.trim() || undefined,
        notes: notes.trim() || undefined,
      });
      onOpenChange(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save relative.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Dialog
      open={open}
      onOpenChange={onOpenChange}
      title={initial ? `Edit ${initial.full_name}` : 'Add a relative'}
      description="Add structured details so Aangan can derive accurate family relationships and prepare warm conversations."
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <Label htmlFor="rel-name">Full name *</Label>
            <Input
              id="rel-name"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="e.g. Kamla Sharma"
            />
          </div>
          <div>
            <Label htmlFor="rel-nick">Nickname / What you call them</Label>
            <Input
              id="rel-nick"
              value={nickname}
              onChange={(e) => setNickname(e.target.value)}
              placeholder="e.g. Dadi ji"
            />
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <Label htmlFor="rel-gender">Gender (for kinship terms)</Label>
            <Select id="rel-gender" value={gender} onChange={(e) => setGender(e.target.value as Gender)}>
              <option value="unspecified">Prefer not to say / Unspecified</option>
              <option value="female">Female</option>
              <option value="male">Male</option>
              <option value="non_binary">Non-binary</option>
            </Select>
          </div>
          <div>
            <Label htmlFor="rel-lang">Preferred language</Label>
            <Select id="rel-lang" value={language} onChange={(e) => setLanguage(e.target.value)}>
              {LANGUAGE_OPTIONS.map((l) => (
                <option key={l.code} value={l.code}>
                  {l.label}
                </option>
              ))}
            </Select>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <Label htmlFor="rel-label">Relationship note (optional)</Label>
            <Input
              id="rel-label"
              value={relationshipLabel}
              onChange={(e) => setRelationshipLabel(e.target.value)}
              placeholder="e.g. Father's mother"
            />
          </div>
          <div>
            <Label htmlFor="rel-override">Override derived label</Label>
            <Input
              id="rel-override"
              value={relationshipOverride}
              onChange={(e) => setRelationshipOverride(e.target.value)}
              placeholder="e.g. Badi Dadi"
            />
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <Label htmlFor="rel-bday">Birth date</Label>
            <Input
              id="rel-bday"
              type="date"
              value={birthDate}
              onChange={(e) => setBirthDate(e.target.value)}
            />
          </div>
          <div>
            <Label htmlFor="rel-phone">Phone</Label>
            <Input
              id="rel-phone"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              placeholder="+91 98..."
            />
          </div>
          <div>
            <Label htmlFor="rel-city">City</Label>
            <Input
              id="rel-city"
              value={city}
              onChange={(e) => setCity(e.target.value)}
              placeholder="e.g. Jaipur"
            />
          </div>
        </div>

        <div>
          <Label htmlFor="rel-email">Email (optional)</Label>
          <Input
            id="rel-email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="name@example.com"
          />
        </div>

        <div>
          <Label htmlFor="rel-notes">Private personal notes</Label>
          <Textarea
            id="rel-notes"
            rows={2}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Best time to call, favourite topics, gentle reminders..."
          />
        </div>

        {error && <p className="text-sm text-clay-red">{error}</p>}

        <div className="flex justify-end gap-2 pt-2">
          <Button variant="ghost" onClick={() => onOpenChange(false)} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" disabled={submitting}>
            {submitting ? 'Saving...' : initial ? 'Save changes' : 'Add to Aangan'}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
