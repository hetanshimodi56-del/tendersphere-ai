import { useEffect, useState } from 'react';
import { Bell, CheckCheck, Clock } from 'lucide-react';
import { apiRequest } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { formatDate } from '../utils/formatters';

export default function NotificationsPage() {
  const { user } = useAuth();
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [feedback, setFeedback] = useState('');
  const [error, setError] = useState('');

  const isAuthority = ['super_admin', 'tender_authority'].includes(user?.role);

  const loadNotifications = async () => {
    setLoading(true);
    try {
      const data = await apiRequest('/api/notifications');
      setNotifications(data.notifications || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadNotifications();
  }, []);

  const markRead = async (id) => {
    try {
      await apiRequest(`/api/notifications/${id}/read`, { method: 'POST' });
      await loadNotifications();
    } catch (err) {
      setError(err.message);
    }
  };

  const markAllRead = async () => {
    try {
      await apiRequest('/api/notifications/read-all', { method: 'POST' });
      await loadNotifications();
    } catch (err) {
      setError(err.message);
    }
  };

  const generateReminders = async () => {
    setFeedback('');
    setError('');
    try {
      const res = await apiRequest('/api/notifications/generate-reminders', { method: 'POST' });
      setFeedback(`Generated ${res.reminders_created} reminder(s) for ${res.tenders_closing} closing tender(s).`);
      await loadNotifications();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight">
            <Bell className="h-6 w-6 text-brand-600" /> Notifications &amp; Alert Center
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Tender deadline reminders, corrigendum alerts, and bid lifecycle updates.
          </p>
        </div>
        <div className="flex gap-2">
          {isAuthority && (
            <button onClick={generateReminders} className="btn-secondary text-xs">
              <Clock className="h-4 w-4 text-amber-600" /> Send Deadline Reminders
            </button>
          )}
          <button onClick={markAllRead} className="btn-primary text-xs">
            <CheckCheck className="h-4 w-4" /> Mark All Read
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700 dark:border-rose-900/50 dark:bg-rose-950/30 dark:text-rose-300">
          {error}
        </div>
      )}
      {feedback && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-700 dark:border-emerald-900/50 dark:bg-emerald-950/30 dark:text-emerald-300">
          {feedback}
        </div>
      )}

      <div className="card divide-y divide-slate-100 dark:divide-slate-800">
        {loading ? (
          <div className="py-10 text-center text-sm text-slate-500">Loading notifications...</div>
        ) : notifications.length === 0 ? (
          <div className="py-10 text-center text-sm text-slate-500">No notifications in your inbox.</div>
        ) : (
          notifications.map((n) => (
            <div
              key={n.id}
              className={`flex items-start justify-between gap-4 p-4 ${
                n.read_at ? 'opacity-70' : 'bg-brand-50/40 dark:bg-brand-500/10'
              }`}
            >
              <div>
                <div className="flex items-center gap-2">
                  <span className="rounded bg-slate-200 px-2 py-0.5 text-[10px] font-semibold uppercase dark:bg-slate-800">
                    {n.notification_type}
                  </span>
                  {n.title && <span className="text-sm font-semibold">{n.title}</span>}
                </div>
                <p className="mt-1 text-sm">{n.message}</p>
                <p className="mt-1 text-xs text-slate-400">
                  {formatDate(n.created_at, true)} {n.email_sent ? '• Email dispatched' : ''}
                </p>
              </div>
              {!n.read_at && (
                <button onClick={() => markRead(n.id)} className="btn-secondary shrink-0 py-1 text-xs">
                  Mark Read
                </button>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
