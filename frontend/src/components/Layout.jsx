import { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  Bell,
  Bot,
  Briefcase,
  Building2,
  FilePlus2,
  FileSearch,
  FileText,
  FolderLock,
  Gavel,
  IndianRupee,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquareWarning,
  Moon,
  Settings,
  ShieldCheck,
  Sun,
  UserCircle2,
  Users,
  X,
} from 'lucide-react';
import { apiRequest } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { formatDate, ROLE_LABELS } from '../utils/formatters';

export default function Layout() {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const loadNotifications = async () => {
    try {
      const data = await apiRequest('/api/notifications');
      setNotifications(data.notifications || []);
      setUnreadCount(data.unread_count || 0);
    } catch {
      // Ignore transient notification fetch failures
    }
  };

  useEffect(() => {
    loadNotifications();
  }, []);

  const markRead = async (id) => {
    try {
      await apiRequest(`/api/notifications/${id}/read`, { method: 'POST' });
      loadNotifications();
    } catch {
      // ignore
    }
  };

  const isAdmin = user?.role === 'super_admin';
  const isAuthority = ['super_admin', 'tender_authority'].includes(user?.role);
  const isInternal = ['super_admin', 'tender_authority', 'technical_evaluator', 'financial_evaluator'].includes(
    user?.role
  );

  const navItems = [
    { to: '/', label: 'Dashboard', icon: LayoutDashboard, show: true },
    { to: '/tenders', label: 'Tender Discovery', icon: FileText, show: true },
    { to: '/tenders/new', label: 'Create Tender', icon: FilePlus2, show: isAuthority },
    { to: '/assistant', label: 'AI Assistant', icon: Bot, show: true },
    { to: '/doc-intelligence', label: 'Document Intelligence', icon: FileSearch, show: user?.role !== 'public_viewer' },
    { to: '/vault', label: 'Document Vault', icon: FolderLock, show: true },
    {
      to: '/bids',
      label: user?.role === 'bidder' ? 'My Bids' : 'Bids & Evaluation',
      icon: Gavel,
      show: user?.role !== 'public_viewer',
    },
    { to: '/finance', label: 'EMD & Finance', icon: IndianRupee, show: user?.role !== 'public_viewer' },
    { to: '/crm', label: 'CRM & Leads', icon: Briefcase, show: isAuthority },
    { to: '/notifications', label: 'Alerts & Reminders', icon: Bell, show: true },
    { to: '/reports', label: 'Analytics & Reports', icon: BarChart3, show: isInternal },
    { to: '/company-profile', label: 'Company Profile', icon: Building2, show: user?.role === 'bidder' },
    { to: '/complaints', label: 'Grievances', icon: MessageSquareWarning, show: true },
    { to: '/admin/users', label: 'Admin & RBAC', icon: Users, show: isAdmin },
    { to: '/admin/settings', label: 'System Settings', icon: Settings, show: isAdmin },
    { to: '/profile', label: 'My Profile', icon: UserCircle2, show: true },
  ].filter((item) => item.show);

  const handleLogout = async () => {
    try {
      await apiRequest('/api/auth/logout', { method: 'POST', body: {} });
    } catch {
      // ignore
    }
    logout();
    navigate('/login');
  };

  const SidebarContent = () => (
    <div className="flex h-full flex-col justify-between">
      <div className="flex min-h-0 flex-1 flex-col">
        <Link
          to="/"
          onClick={() => setMobileOpen(false)}
          className="flex items-center gap-2.5 border-b border-slate-200 px-5 py-4 dark:border-slate-800"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 text-white shadow-sm">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <div>
            <span className="block text-sm font-bold tracking-tight">TenderSphere AI</span>
            <span className="block text-[11px] text-slate-500 dark:text-slate-400">
              India E-Procurement
            </span>
          </div>
        </Link>

        <nav className="flex-1 space-y-0.5 overflow-y-auto p-3">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/' || item.to === '/tenders'}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition ${
                    isActive
                      ? 'bg-brand-50 text-brand-700 dark:bg-brand-500/15 dark:text-brand-100'
                      : 'text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </div>

      <div className="border-t border-slate-200 p-4 dark:border-slate-800">
        <div className="mb-3 rounded-lg bg-slate-100 p-3 dark:bg-slate-800/70">
          <p className="truncate text-sm font-semibold">{user?.name}</p>
          <p className="truncate text-xs text-slate-500 dark:text-slate-400">{user?.email}</p>
          <span className="mt-1.5 inline-block rounded bg-brand-100 px-2 py-0.5 text-[11px] font-medium text-brand-700 dark:bg-brand-500/20 dark:text-brand-100">
            {ROLE_LABELS[user?.role] || user?.role}
          </span>
        </div>
        <button
          onClick={handleLogout}
          className="flex w-full items-center justify-center gap-2 rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
        >
          <LogOut className="h-4 w-4" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50 dark:bg-slate-950">
      <aside className="hidden w-64 shrink-0 border-r border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900 lg:block">
        <div className="sticky top-0 h-screen">
          <SidebarContent />
        </div>
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-900/50" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 w-64 bg-white dark:bg-slate-900">
            <button
              onClick={() => setMobileOpen(false)}
              aria-label="Close navigation"
              className="absolute right-3 top-4 rounded-lg p-1 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              <X className="h-5 w-5" />
            </button>
            <SidebarContent />
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200 bg-white/90 px-4 backdrop-blur dark:border-slate-800 dark:bg-slate-900/90 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className="text-sm font-medium text-slate-500 dark:text-slate-400">
              Enterprise E-Procurement &amp; Tender Intelligence
            </span>
          </div>

          <div className="flex items-center gap-2">
            <Link
              to="/portal"
              className="hidden rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800 sm:inline-block"
            >
              Public Portal
            </Link>
            <div className="relative">
              <button
                onClick={() => setNotifOpen((prev) => !prev)}
                aria-label="Notifications"
                className="relative rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
              >
                <Bell className="h-5 w-5" />
                {unreadCount > 0 && (
                  <span className="absolute right-1 top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-rose-600 px-1 text-[10px] font-bold text-white">
                    {unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 rounded-xl border border-slate-200 bg-white p-3 shadow-lg dark:border-slate-700 dark:bg-slate-900">
                  <div className="mb-2 flex items-center justify-between">
                    <span className="text-sm font-semibold">Notifications</span>
                    <Link
                      to="/notifications"
                      onClick={() => setNotifOpen(false)}
                      className="text-xs font-medium text-brand-600 hover:underline"
                    >
                      View all
                    </Link>
                  </div>
                  {notifications.length === 0 ? (
                    <p className="py-4 text-center text-xs text-slate-500">No notifications yet.</p>
                  ) : (
                    <ul className="max-h-72 space-y-2 overflow-y-auto">
                      {notifications.slice(0, 8).map((n) => (
                        <li
                          key={n.id}
                          onClick={() => !n.read_at && markRead(n.id)}
                          className={`cursor-pointer rounded-lg p-2.5 text-xs transition ${
                            n.read_at
                              ? 'bg-slate-50 text-slate-500 dark:bg-slate-800/40 dark:text-slate-400'
                              : 'bg-brand-50 text-slate-800 dark:bg-brand-500/15 dark:text-slate-100'
                          }`}
                        >
                          <p>{n.message}</p>
                          <p className="mt-1 text-[10px] opacity-75">{formatDate(n.created_at, true)}</p>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </div>

            <button
              onClick={toggleTheme}
              aria-label="Toggle theme"
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
              title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
            >
              {theme === 'dark' ? <Sun className="h-5 w-5 text-amber-400" /> : <Moon className="h-5 w-5" />}
            </button>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
