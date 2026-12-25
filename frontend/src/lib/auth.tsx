import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { api, getStoredToken, setStoredToken } from './api';
import type { AuthConfig, AuthSession, FamilySpace, UserMe } from '../types/api';

interface AuthContextValue {
  isLoading: boolean;
  config: AuthConfig | null;
  user: UserMe | null;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    email: string;
    password: string;
    display_name: string;
    family_name: string;
    preferred_language: string;
  }) => Promise<void>;
  requestPasswordReset: (email: string) => Promise<string>;
  completePasswordReset: (recoveryToken: string, newPassword: string) => Promise<void>;
  logout: () => Promise<void>;
  updateFamilySpace: (space: FamilySpace) => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);
let cachedConfigPromise: Promise<AuthConfig> | null = null;

function fetchAuthConfigOnce(): Promise<AuthConfig> {
  if (!cachedConfigPromise) {
    cachedConfigPromise = api.get<AuthConfig>('/api/v1/auth/config', { auth: false }).catch((err) => {
      cachedConfigPromise = null;
      throw err;
    });
  }
  return cachedConfigPromise;
}

async function supabaseAuthRequest(
  supabaseUrl: string,
  anonKey: string,
  path: string,
  body?: unknown,
  accessToken?: string,
  method: 'POST' | 'PUT' = 'POST'
): Promise<Response> {
  const headers: Record<string, string> = {
    apikey: anonKey,
    'Content-Type': 'application/json',
  };
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`;
  return fetch(`${supabaseUrl.replace(/\/$/, '')}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [isLoading, setIsLoading] = useState(true);
  const [config, setConfig] = useState<AuthConfig | null>(null);
  const [user, setUser] = useState<UserMe | null>(null);

  const clearPrivateState = useCallback(() => {
    setStoredToken(null);
    setUser(null);
    // Security invariant: purge ALL cached React Query data on account switch / sign-out.
    queryClient.clear();
  }, [queryClient]);

  const refreshUser = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      return;
    }
    try {
      const me = await api.get<UserMe>('/api/v1/auth/me');
      setUser(me);
    } catch {
      clearPrivateState();
    }
  }, [clearPrivateState]);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const cfg = await fetchAuthConfigOnce();
        if (active) setConfig(cfg);
      } catch {
        // Backend may still be booting
      }
      if (getStoredToken()) {
        await refreshUser();
      }
      if (active) setIsLoading(false);
    })();
    return () => {
      active = false;
    };
  }, [refreshUser]);

  const login = useCallback(
    async (email: string, password: string) => {
      queryClient.clear();
      if (config?.auth_mode === 'supabase' && config.supabase_url && config.supabase_anon_key) {
        const resp = await supabaseAuthRequest(
          config.supabase_url,
          config.supabase_anon_key,
          '/auth/v1/token?grant_type=password',
          { email, password }
        );
        const data = (await resp.json()) as { access_token?: string; error_description?: string; msg?: string };
        if (!resp.ok || !data.access_token) {
          throw new Error(data.error_description ?? data.msg ?? 'Incorrect email or password.');
        }
        setStoredToken(data.access_token);
        const me = await api.get<UserMe>('/api/v1/auth/me');
        setUser(me);
        return;
      }

      const session = await api.post<AuthSession>('/api/v1/auth/login', { email, password }, { auth: false });
      setStoredToken(session.access_token);
      setUser({ user_id: session.user_id, email: session.email, family_space: session.family_space });
    },
    [config, queryClient]
  );

  const register = useCallback(
    async (payload: {
      email: string;
      password: string;
      display_name: string;
      family_name: string;
      preferred_language: string;
    }) => {
      queryClient.clear();
      if (config?.auth_mode === 'supabase' && config.supabase_url && config.supabase_anon_key) {
        const resp = await supabaseAuthRequest(
          config.supabase_url,
          config.supabase_anon_key,
          '/auth/v1/signup',
          {
            email: payload.email,
            password: payload.password,
            data: { display_name: payload.display_name },
          }
        );
        const data = (await resp.json()) as { access_token?: string; error_description?: string; msg?: string };
        if (!resp.ok) {
          throw new Error(data.error_description ?? data.msg ?? 'Could not create account.');
        }
        if (!data.access_token) {
          throw new Error('Account created! Please check your email to confirm before signing in.');
        }
        setStoredToken(data.access_token);
        await api.patch<FamilySpace>('/api/v1/auth/onboarding', {
          display_name: payload.display_name,
          family_name: payload.family_name,
          preferred_language: payload.preferred_language,
        });
        const me = await api.get<UserMe>('/api/v1/auth/me');
        setUser(me);
        return;
      }

      const session = await api.post<AuthSession>('/api/v1/auth/register', payload, { auth: false });
      setStoredToken(session.access_token);
      setUser({ user_id: session.user_id, email: session.email, family_space: session.family_space });
    },
    [config, queryClient]
  );

  const requestPasswordReset = useCallback(
    async (email: string): Promise<string> => {
      const cfg = config ?? (await fetchAuthConfigOnce());
      if (cfg.auth_mode !== 'supabase' || !cfg.supabase_url || !cfg.supabase_anon_key) {
        throw new Error('Password recovery email is only available when Supabase Auth is enabled.');
      }
      const redirectTo = `${window.location.origin}/auth`;
      const resp = await supabaseAuthRequest(
        cfg.supabase_url,
        cfg.supabase_anon_key,
        `/auth/v1/recover?redirect_to=${encodeURIComponent(redirectTo)}`,
        { email: email.trim() }
      );
      if (!resp.ok) {
        const errBody = (await resp.json().catch(() => ({}))) as { msg?: string; error_description?: string };
        throw new Error(errBody.error_description ?? errBody.msg ?? 'Could not send reset email right now.');
      }
      return 'If an account exists for that email, we sent a password reset link. Check your inbox (or Mailpit on local dev).';
    },
    [config]
  );

  const completePasswordReset = useCallback(
    async (recoveryToken: string, newPassword: string): Promise<void> => {
      const cfg = config ?? (await fetchAuthConfigOnce());
      if (cfg.auth_mode !== 'supabase' || !cfg.supabase_url || !cfg.supabase_anon_key) {
        throw new Error('Password recovery is only available when Supabase Auth is enabled.');
      }
      const resp = await supabaseAuthRequest(
        cfg.supabase_url,
        cfg.supabase_anon_key,
        '/auth/v1/user',
        { password: newPassword },
        recoveryToken,
        'PUT'
      );
      if (!resp.ok) {
        const errBody = (await resp.json().catch(() => ({}))) as { msg?: string; error_description?: string };
        throw new Error(
          errBody.error_description ?? errBody.msg ?? 'This reset link is invalid or expired. Please request a new one.'
        );
      }
      clearPrivateState();
    },
    [config, clearPrivateState]
  );

  const logout = useCallback(async () => {
    const token = getStoredToken();
    try {
      if (config?.auth_mode === 'supabase' && config.supabase_url && config.supabase_anon_key && token) {
        await supabaseAuthRequest(config.supabase_url, config.supabase_anon_key, '/auth/v1/logout', undefined, token);
      } else if (token) {
        await api.post('/api/v1/auth/logout');
      }
    } catch {
      // Clear local session regardless of network outcome
    }
    clearPrivateState();
  }, [config, clearPrivateState]);

  const updateFamilySpace = useCallback((space: FamilySpace) => {
    setUser((prev) => (prev ? { ...prev, family_space: space } : prev));
  }, []);

  return (
    <AuthContext.Provider
      value={{
        isLoading,
        config,
        user,
        login,
        register,
        requestPasswordReset,
        completePasswordReset,
        logout,
        updateFamilySpace,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
