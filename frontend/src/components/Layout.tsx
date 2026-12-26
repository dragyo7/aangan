import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { motion } from 'motion/react';
import {
  Bell,
  Home,
  LogOut,
  Network,
  Settings,
  ShieldCheck,
  Users,
} from 'lucide-react';
import { useAuth } from '../lib/auth';
import { cn } from '../lib/utils';
import { AANGAN_EASE, AANGAN_SPRING } from './MotionPrimitives';

const NAV_ITEMS = [
  { to: '/', label: 'Home', icon: Home },
  { to: '/relatives', label: 'Family', icon: Users },
  { to: '/tree', label: 'Tree', icon: Network },
  { to: '/reminders', label: 'Reminders', icon: Bell },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const handleSignOut = async () => {
    await logout();
    navigate('/auth');
  };

  return (
    <div className="aangan-surface flex min-h-screen flex-col md:flex-row">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-50 focus:rounded-lg focus:bg-tulsi focus:px-4 focus:py-2 focus:text-sm focus:font-medium focus:text-white"
      >
        Skip to content
      </a>
      {/* Desktop Sidebar */}
      <aside className="hidden md:sticky md:top-0 md:flex md:h-screen md:w-64 md:shrink-0 md:flex-col md:justify-between md:border-r md:border-line md:bg-surface/90 md:px-4 md:py-6">
        <div>
          <NavLink to="/" className="mb-8 flex items-center gap-3 px-2">
            <img src="/favicon.svg" alt="Aangan logo" className="h-9 w-9 rounded-xl" />
            <div>
              <span className="font-display block text-2xl font-semibold leading-none text-tulsi">
                Aangan
              </span>
              <span className="mt-0.5 block text-[11px] text-ink-muted">
                {user?.family_space.family_name ?? 'Family Courtyard'}
              </span>
            </div>
          </NavLink>

          <nav className="space-y-1" aria-label="Primary navigation">
            {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/'}
                className={({ isActive }) =>
                  cn(
                    'relative flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors',
                    isActive ? 'text-tulsi' : 'text-ink-muted hover:bg-courtyard/70 hover:text-ink'
                  )
                }
              >
                {({ isActive }) => (
                  <>
                    {isActive && (
                      <motion.span
                        layoutId="desktop-nav-pill"
                        transition={AANGAN_SPRING}
                        aria-hidden="true"
                        className="absolute inset-0 -z-10 rounded-xl bg-tulsi-soft"
                      />
                    )}
                    <Icon className="h-4 w-4 shrink-0" />
                    <span>{label}</span>
                  </>
                )}
              </NavLink>
            ))}
          </nav>
        </div>

        <div className="space-y-3 border-t border-line pt-4">
          <div className="flex items-start gap-2 rounded-xl bg-courtyard/70 px-3 py-2.5 text-xs text-ink-muted">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-tulsi" />
            <span>Private by default. Memories only save when you approve them.</span>
          </div>
          <div className="flex items-center justify-between gap-2 px-2">
            <div className="min-w-0">
              <p className="truncate text-sm font-medium text-ink">
                {user?.family_space.display_name}
              </p>
              <p className="truncate text-xs text-ink-muted">{user?.email}</p>
            </div>
            <button
              type="button"
              onClick={handleSignOut}
              aria-label="Sign out"
              title="Sign out"
              className="inline-flex h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-lg text-ink-muted hover:bg-courtyard hover:text-ink"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Mobile Top Bar */}
      <header className="sticky top-0 z-30 flex items-center justify-between border-b border-line bg-surface/95 px-4 py-3 backdrop-blur-sm md:hidden">
        <NavLink to="/" className="flex items-center gap-2.5">
          <img src="/favicon.svg" alt="Aangan" className="h-8 w-8 rounded-lg" />
          <span className="font-display text-xl font-semibold text-tulsi">Aangan</span>
        </NavLink>
        <button
          type="button"
          onClick={handleSignOut}
          aria-label="Sign out"
          className="inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-lg px-2.5 text-xs font-medium text-ink-muted hover:bg-courtyard"
        >
          <LogOut className="h-4 w-4" />
          Sign out
        </button>
      </header>

      {/* Main Content */}
      <main id="main-content" tabIndex={-1} className="mx-auto w-full min-w-0 max-w-6xl flex-1 overflow-x-clip px-4 pb-24 pt-6 focus:outline-none md:px-8 md:pb-12 md:pt-8">
        <motion.div
          key={location.pathname}
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.18, ease: AANGAN_EASE }}
        >
          <Outlet />
        </motion.div>
      </main>

      {/* Mobile Bottom Nav */}
      <nav
        aria-label="Mobile navigation"
        className="fixed bottom-0 left-0 right-0 z-30 flex items-center justify-between gap-1 border-t border-line bg-surface/95 px-1.5 py-1.5 backdrop-blur-sm md:hidden"
      >
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              cn(
                'relative flex min-h-[44px] min-w-0 flex-1 flex-col items-center justify-center gap-0.5 rounded-xl px-1 py-1.5 text-[10px] font-medium transition-colors sm:text-[11px]',
                isActive ? 'text-tulsi' : 'text-ink-muted hover:text-ink'
              )
            }
          >
            {({ isActive }) => (
              <>
                {isActive && (
                  <motion.span
                    layoutId="mobile-nav-pill"
                    transition={AANGAN_SPRING}
                    aria-hidden="true"
                    className="absolute inset-0 -z-10 rounded-xl bg-tulsi-soft"
                  />
                )}
                <Icon className="h-4 w-4 shrink-0" />
                <span className="truncate">{label}</span>
              </>
            )}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
