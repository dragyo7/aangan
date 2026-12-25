/** Unsaved notes, kept for this browser tab only so an expired session or reload loses nothing. */
const PREFIX = 'aangan_draft:';

export function loadDraft(relativeId: string): string {
  try {
    return sessionStorage.getItem(PREFIX + relativeId) ?? '';
  } catch {
    return '';
  }
}

export function saveDraft(relativeId: string, text: string): void {
  try {
    if (text) sessionStorage.setItem(PREFIX + relativeId, text);
    else sessionStorage.removeItem(PREFIX + relativeId);
  } catch {
    // Ignore storage errors (private mode)
  }
}

export function clearDrafts(): void {
  try {
    Object.keys(sessionStorage)
      .filter((k) => k.startsWith(PREFIX))
      .forEach((k) => sessionStorage.removeItem(k));
  } catch {
    // Ignore storage errors (private mode)
  }
}
