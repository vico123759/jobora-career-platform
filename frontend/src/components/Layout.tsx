import { ReactNode, useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { apiFetch } from '../lib/api';
import './Layout.css';
import {
  Menu, X, Sun, Moon, ArrowUp, Briefcase, LayoutDashboard, Search, Sparkles,
  BookOpen, Calendar, Building2, FileText, BarChart3, Settings, HelpCircle, Image, Compass, Mic
} from 'lucide-react';

const NAV = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/discover', label: 'Discover Jobs', icon: Search },
  { to: '/applications', label: 'My Applications', icon: Briefcase },
  { to: '/interviews', label: 'Interview Prep', icon: Mic },
  { to: '/ai', label: 'Jobora AI', icon: Sparkles },
  { to: '/research', label: 'Deep Research', icon: Compass },
  { to: '/images', label: 'Create Image', icon: Image },
  { to: '/study', label: 'Study', icon: BookOpen },
  { to: '/calendar', label: 'Calendar', icon: Calendar },
  { to: '/companies', label: 'Companies', icon: Building2 },
  { to: '/documents', label: 'Documents', icon: FileText },
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
  { to: '/settings', label: 'Settings', icon: Settings },
  { to: '/help', label: 'Help & Support', icon: HelpCircle },
];

export function Layout({ children }: { children: ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [dark, setDark] = useState(true);
  const [q, setQ] = useState('');
  const [searchRes, setSearchRes] = useState<any>(null);
  const [cookieDismissed, setCookieDismissed] = useState(() => localStorage.getItem('jobora_cookie') === '1');
  const [accountOpen, setAccountOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const loc = useLocation();
  const navigate = useNavigate();

  const storedUser = (() => {
    try {
      return JSON.parse(localStorage.getItem('jobora_user') || 'null');
    } catch {
      return null;
    }
  })();
  const token = localStorage.getItem('jobora_token');
  const displayName = storedUser?.full_name || storedUser?.email || 'Jobora User';
  const initials = displayName
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part: string) => part[0]?.toUpperCase())
    .join('') || 'JU';

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setAccountOpen(false);
        setMobileOpen(false);
      }
    };
    const onScroll = () => setScrolled(window.scrollY > 24);
    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
    return () => {
      window.removeEventListener('keydown', onKeyDown);
      window.removeEventListener('scroll', onScroll);
    };
  }, []);

  const logout = () => {
    localStorage.removeItem('jobora_token');
    localStorage.removeItem('jobora_user');
    setAccountOpen(false);
    navigate('/auth');
  };

  const toggleTheme = () => {
    setDark(!dark);
    document.documentElement.classList.toggle('dark');
  };

  const runSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!q.trim()) return;
    try {
      const data = await apiFetch(`/search?q=${encodeURIComponent(q.trim())}`);
      setSearchRes(data);
    } catch {
      setSearchRes({ applications: [], companies: [], research: [] });
    }
  };

  return (
    <div className="jobora-layout min-h-screen flex bg-zinc-50 dark:bg-[#111116] text-zinc-900 dark:text-zinc-100">
      <aside className="jobora-sidebar hidden md:flex md:w-64 md:flex-col p-4 sticky top-0 h-screen">
        <Link to="/" className="jobora-logo text-2xl font-bold tracking-tight mb-6">Jobora</Link>
        <nav className="flex-1 space-y-1 overflow-y-auto">
          {NAV.map((item) => {
            const Icon = item.icon;
            const active = loc.pathname === item.to;
            return (
              <Link
                key={item.to}
                to={item.to}
                className={`jobora-nav-link flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition ${active ? 'is-active' : ''}`}
              >
                <Icon className="w-4 h-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        <header className={`jobora-header sticky top-0 z-30 flex items-center justify-between gap-3 px-4 py-3 ${scrolled ? 'is-scrolled' : ''}`}>
          <div className="flex items-center gap-3 flex-1 max-w-lg">
            <button onClick={() => setMobileOpen(!mobileOpen)} className="md:hidden p-2 rounded hover:bg-zinc-800" aria-label="Toggle menu" aria-expanded={mobileOpen} aria-controls="jobora-mobile-menu">
              {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
            <form onSubmit={runSearch} className="relative flex-1">
              <input
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Search applications, companies, research..."
                className="w-full pl-9 pr-3 py-1.5 rounded-lg bg-zinc-100 dark:bg-[#191922] border border-zinc-300 dark:border-zinc-700 text-xs"
              />
              <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-zinc-400" />
            </form>
          </div>
          <button onClick={toggleTheme} className="p-2 rounded-lg border border-zinc-300 dark:border-zinc-700" aria-label="Toggle theme">
            {dark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
          {token && (
            <div className="jobora-account">
              <button
                type="button"
                className="jobora-avatar"
                aria-haspopup="menu"
                aria-expanded={accountOpen}
                onClick={() => setAccountOpen((open) => !open)}
                aria-label="Open account menu"
              >
                {initials}
              </button>
              {accountOpen && (
                <div className="jobora-account-menu" role="menu">
                  <div className="jobora-account-name">{displayName}</div>
                  <Link role="menuitem" to="/settings" onClick={() => setAccountOpen(false)}>Settings</Link>
                  <button type="button" role="menuitem" onClick={logout}>Log out</button>
                </div>
              )}
            </div>
          )}
        </header>

        {searchRes && (
          <div className="mx-6 mt-4 p-4 rounded-xl bg-[#191922] border border-zinc-700 text-xs space-y-2">
            <div className="flex justify-between items-center">
              <strong>Search results for "{q}"</strong>
              <button onClick={() => setSearchRes(null)} className="text-zinc-400 hover:text-white">Close</button>
            </div>
            <div>Applications: {searchRes.applications?.length || 0} · Companies: {searchRes.companies?.length || 0} · Research: {searchRes.research?.length || 0}</div>
          </div>
        )}

        {mobileOpen && (
          <nav id="jobora-mobile-menu" className="jobora-mobile-menu md:hidden">
            {NAV.map((item, index) => (
              <Link key={item.to} to={item.to} onClick={() => setMobileOpen(false)} style={{ '--mobile-item-index': index } as React.CSSProperties}>
                {item.label}
              </Link>
            ))}
          </nav>
        )}

        <main id="main-content" className="flex-1 p-6 max-w-7xl w-full mx-auto">
          {children}
        </main>

        <button
          onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}
          className="no-print fixed bottom-5 right-5 p-3 rounded-full bg-purple-600 text-white shadow-lg hover:bg-purple-500"
          aria-label="Back to top"
        >
          <ArrowUp className="w-4 h-4" />
        </button>

        {!cookieDismissed && (
          <div className="no-print fixed bottom-4 left-4 right-20 max-w-xl bg-[#191922] border border-zinc-700 rounded-xl p-4 shadow-xl text-sm flex flex-col sm:flex-row gap-3 items-start sm:items-center justify-between">
            <span>We use essential cookies to run Jobora. Optional analytics are disabled until you consent.</span>
            <div className="flex gap-2 shrink-0">
              <button onClick={() => { localStorage.setItem('jobora_cookie', '1'); setCookieDismissed(true); }} className="px-3 py-1.5 rounded bg-zinc-700 hover:bg-zinc-600">Reject optional</button>
              <button onClick={() => { localStorage.setItem('jobora_cookie', '1'); setCookieDismissed(true); }} className="px-3 py-1.5 rounded bg-purple-600 hover:bg-purple-500 text-white">Accept all</button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
