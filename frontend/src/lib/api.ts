const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '');
const TOKEN_KEY = 'aangan_access_token';
const REFRESH_KEY = 'aangan_refresh_token';
export const SESSION_EXPIRED_EVENT = 'aangan:session-expired';

export function getStoredToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setStoredToken(token: string | null): void {
  try {
    if (token) {
      localStorage.setItem(TOKEN_KEY, token);
    } else {
      localStorage.removeItem(TOKEN_KEY);
    }
  } catch {
    // Ignore storage errors (private mode)
  }
}

export function getRefreshToken(): string | null {
  try {
    return localStorage.getItem(REFRESH_KEY);
  } catch {
    return null;
  }
}

export function setRefreshToken(token: string | null): void {
  try {
    if (token) localStorage.setItem(REFRESH_KEY, token);
    else localStorage.removeItem(REFRESH_KEY);
  } catch {
    // Ignore storage errors (private mode)
  }
}

/** Swaps an expired token for a fresh one. Resolves false when the user must sign in again. */
type SessionRefresher = (expiredToken: string) => Promise<boolean>;
let sessionRefresher: SessionRefresher | null = null;
let refreshing: Promise<boolean> | null = null;

export function setSessionRefresher(fn: SessionRefresher): void {
  sessionRefresher = fn;
}

function refreshOnce(expiredToken: string): Promise<boolean> {
  if (!sessionRefresher) return Promise.resolve(false);
  refreshing ??= sessionRefresher(expiredToken).finally(() => {
    refreshing = null;
  });
  return refreshing;
}

function errorMessage(data: unknown, status: number): string {
  const detail = typeof data === 'object' && data !== null && 'detail' in data ? data.detail : null;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return 'Please check the details you entered and try again.';
  return `Request failed (${status})`;
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function rawApiFetch<T>(
  path: string,
  options: RequestInit = {},
  { auth = true }: { auth?: boolean } = {}
): Promise<{ data: T; headers: Headers }> {
  const headers = new Headers(options.headers);
  if (options.body && !(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const send = () => {
    const token = auth ? getStoredToken() : null;
    if (token) headers.set('Authorization', `Bearer ${token}`);
    return fetch(`${API_BASE}${path}`, { ...options, headers });
  };

  const usedToken = auth ? getStoredToken() : null;
  let resp = await send();
  if (resp.status === 401 && usedToken) {
    if (await refreshOnce(usedToken)) resp = await send();
    if (resp.status === 401) window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
  }

  if (resp.status === 204) {
    return { data: undefined as T, headers: resp.headers };
  }

  let data: unknown = null;
  const ct = resp.headers.get('content-type') ?? '';
  if (ct.includes('application/json')) {
    data = await resp.json();
  } else {
    data = await resp.text();
  }

  if (!resp.ok) {
    throw new ApiError(resp.status, errorMessage(data, resp.status));
  }

  return { data: data as T, headers: resp.headers };
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  opts: { auth?: boolean } = {}
): Promise<T> {
  const { data } = await rawApiFetch<T>(path, options, opts);
  return data;
}

export interface PaginatedResult<T> {
  items: T[];
  totalCount: number;
}

export const api = {
  get: <T>(path: string, opts?: { auth?: boolean }) => apiRequest<T>(path, { method: 'GET' }, opts),
  getPage: async <T>(path: string, opts?: { auth?: boolean }): Promise<PaginatedResult<T>> => {
    const { data, headers } = await rawApiFetch<T[]>(path, { method: 'GET' }, opts);
    const raw = headers.get('X-Total-Count');
    const parsed = raw !== null ? Number.parseInt(raw, 10) : Number.NaN;
    return {
      items: data,
      totalCount: Number.isFinite(parsed) && parsed >= data.length ? parsed : data.length,
    };
  },
  post: <T>(path: string, body?: unknown, opts?: { auth?: boolean }) =>
    apiRequest<T>(
      path,
      {
        method: 'POST',
        body: body instanceof FormData ? body : body !== undefined ? JSON.stringify(body) : undefined,
      },
      opts
    ),
  patch: <T>(path: string, body: unknown) =>
    apiRequest<T>(path, { method: 'PATCH', body: JSON.stringify(body) }),
  del: (path: string) => apiRequest<void>(path, { method: 'DELETE' }),
};
