import { lazy, Suspense, type ReactNode } from 'react';
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MotionConfig } from 'motion/react';
import { AuthProvider, useAuth } from './lib/auth';
import { Layout } from './components/Layout';
import { ErrorBoundary } from './components/ErrorBoundary';

// Route-level code splitting keeps the initial JS bundle small and isolates
// @xyflow/react solely to the /tree chunk.
const AuthPage = lazy(() => import('./pages/AuthPage').then((m) => ({ default: m.AuthPage })));
const OnboardingPage = lazy(() => import('./pages/OnboardingPage').then((m) => ({ default: m.OnboardingPage })));
const DashboardPage = lazy(() => import('./pages/DashboardPage').then((m) => ({ default: m.DashboardPage })));
const RelativesPage = lazy(() => import('./pages/RelativesPage').then((m) => ({ default: m.RelativesPage })));
const RelativeProfilePage = lazy(() => import('./pages/RelativeProfilePage').then((m) => ({ default: m.RelativeProfilePage })));
const FamilyTreePage = lazy(() => import('./pages/FamilyTreePage').then((m) => ({ default: m.FamilyTreePage })));
const RemindersPage = lazy(() => import('./pages/RemindersPage').then((m) => ({ default: m.RemindersPage })));
const SettingsPage = lazy(() => import('./pages/SettingsPage').then((m) => ({ default: m.SettingsPage })));
const ElderViewPage = lazy(() => import('./pages/ElderViewPage').then((m) => ({ default: m.ElderViewPage })));
const PrivacyPage = lazy(() => import('./pages/PrivacyPage').then((m) => ({ default: m.PrivacyPage })));
const TermsPage = lazy(() => import('./pages/TermsPage').then((m) => ({ default: m.TermsPage })));

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 15_000,
      retry: 1,
    },
  },
});

function PageLoader() {
  return (
    <div className="aangan-surface flex min-h-[60vh] items-center justify-center text-sm text-ink-muted">
      Loading...
    </div>
  );
}

function RequireAuth({ children }: { children: ReactNode }) {
  const { isLoading, user, connectionError, refreshUser } = useAuth();
  const { pathname } = useLocation();
  if (isLoading) {
    return (
      <div className="aangan-surface flex min-h-screen items-center justify-center text-sm text-ink-muted">
        Opening your Aangan...
      </div>
    );
  }
  if (!user && connectionError) {
    return (
      <div role="alert" className="aangan-surface flex min-h-screen flex-col items-center justify-center gap-4 px-6 text-center text-ink">
        <p>We could not reach Aangan. You are still signed in.</p>
        <button
          type="button"
          onClick={() => void refreshUser()}
          className="min-h-[44px] cursor-pointer rounded-xl bg-tulsi px-5 font-medium text-white"
        >
          Try again
        </button>
      </div>
    );
  }
  if (!user) {
    // Preserve auth callback hashes (e.g. Supabase #type=signup, #type=recovery, #error_code=)
    // when redirecting unauthenticated users from `/` to `/auth`.
    return <Navigate to={`/auth${window.location.hash}`} replace />;
  }
  if (!user.family_space.onboarding_completed && pathname !== '/onboarding') {
    return <Navigate to="/onboarding" replace />;
  }
  return <>{children}</>;
}

export function App() {
  return (
    <MotionConfig reducedMotion="user">
      <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <BrowserRouter>
            <Suspense fallback={<PageLoader />}>
              <Routes>
                <Route path="/auth" element={<AuthPage />} />
                <Route path="/privacy" element={<PrivacyPage />} />
                <Route path="/terms" element={<TermsPage />} />
                <Route path="/elder/:token" element={<ElderViewPage />} />
                <Route
                  path="/onboarding"
                  element={
                    <RequireAuth>
                      <OnboardingPage />
                    </RequireAuth>
                  }
                />
                <Route
                  element={
                    <RequireAuth>
                      <Layout />
                    </RequireAuth>
                  }
                >
                  <Route path="/" element={<DashboardPage />} />
                  <Route path="/relatives" element={<RelativesPage />} />
                  <Route path="/relatives/:id" element={<RelativeProfilePage />} />
                  <Route path="/tree" element={<FamilyTreePage />} />
                  <Route path="/reminders" element={<RemindersPage />} />
                  <Route path="/settings" element={<SettingsPage />} />
                </Route>
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </Suspense>
          </BrowserRouter>
        </AuthProvider>
      </QueryClientProvider>
      </ErrorBoundary>
    </MotionConfig>
  );
}

export default App;
