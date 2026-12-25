import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react';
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
  logout: () => Promise<void>;
  updateFamilySpace: (space: FamilySpace) => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [isLoading, setIsLoading] = useState(true);
  const [config, setConfig] = useState<AuthConfig | null>(null);
  const [user, setUser] = useState<UserMe | null>(null);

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
      setStoredToken(null);
      setUser(null);
    }
  }, []);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const cfg = await api.get<AuthConfig>('/api/v1/auth/config', { auth: false });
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

  const login = useCallback(async (email: string, password: string) => {
    const session = await api.post<AuthSession>('/api/v1/auth/login', { email, password }, { auth: false });
    setStoredToken(session.access_token);
    setUser({ user_id: session.user_id, email: session.email, family_space: session.family_space });
  }, []);

  const register = useCallback(
    async (payload: {
      email: string;
      password: string;
      display_name: string;
      family_name: string;
      preferred_language: string;
    }) => {
      const session = await api.post<AuthSession>('/api/v1/auth/register', payload, { auth: false });
      setStoredToken(session.access_token);
      setUser({ user_id: session.user_id, email: session.email, family_space: session.family_space });
    },
    []
  );

  const logout = useCallback(async () => {
    try {
      await api.post('/api/v1/auth/logout');
    } catch {
      // Clear local session regardless
    }
    setStoredToken(null);
    setUser(null);
  }, []);

  const updateFamilySpace = useCallback((space: FamilySpace) => {
    setUser((prev) => (prev ? { ...prev, family_space: space } : prev));
  }, []);

  return (
    <AuthContext.Provider value={{ isLoading, config, user, login, register, logout, updateFamilySpace, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
