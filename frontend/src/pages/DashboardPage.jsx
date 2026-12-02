import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  CalendarClock,
  FileCheck2,
  FileText,
  Gavel,
  Sparkles,
} from 'lucide-react';
import { apiRequest } from '../api/client';
import StatusBadge from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { formatCurrency, formatDate, ROLE_LABELS } from '../utils/formatters';

export default function DashboardPage() {
  const { user } = useAuth();
  const [summary, setSummary] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      try {
        const [dashData, recData] = await Promise.all([
          apiRequest('/api/dashboard/summary'),
          user?.role === 'bidder'
            ? apiRequest('/api/assistant/recommendations')
            : Promise.resolve({ recommendations: [] }),
        ]);
        if (active) {
          setSummary(dashData);
          setRecommendations(recData.recommendations || []);
        }
      } catch (err) {
        if (active) setError(err.message);
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [user?.role]);

  if (loading) {
    return <div className="py-12 text-center text-sm text-slate-500">Loading dashboard...</div>;
  }

  if (error) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700 dark:border-rose-900/50 dark:bg-rose-950/30 dark:text-rose-300">
        {error}
      </div>
    );
  }

  const metrics = summary?.metrics || {};
  const cards = [
    { label: 'Accessible Tenders', value: metrics.total_tenders ?? 0, icon: FileText, tone: 'text-brand-600' },
    { label: 'Active Opportunities', value: metrics.active_tenders ?? 0, icon: FileCheck2, tone: 'text-emerald-600' },
    { label: 'Amended Tenders', value: metrics.amended_tenders ?? 0, icon: CalendarClock, tone: 'text-amber-600' },
    {
      label: user?.role === 'bidder' ? 'My Bids' : 'Total Bids',
      value: metrics.bids_count ?? 0,
      icon: Gavel,
      tone: 'text-indigo-600',
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Welcome back, {user?.name}</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Workspace Role: <span className="font-medium">{ROLE_LABELS[user?.role] || user?.role}</span>
          </p>
        </div>
        <div className="flex gap-2">
          <Link to="/tenders" className="btn-secondary">
            Browse Tenders
          </Link>
          {['super_admin', 'tender_authority'].includes(user?.role) && (
            <Link to="/tenders/new" className="btn-primary">
              + New Tender
            </Link>
          )}
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <div key={c.label} className="card p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  {c.label}
                </span>
                <Icon className={`h-5 w-5 ${c.tone}`} />
              </div>
              <p className="mt-3 text-3xl font-bold">{c.value}</p>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Upcoming Deadlines */}
        <section className="card p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-semibold">Upcoming Deadlines (Next 14 Days)</h2>
            <Link to="/tenders" className="inline-flex items-center gap-1 text-xs font-medium text-brand-600 hover:underline">
              View all <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          {summary?.upcoming_deadlines?.length ? (
            <div className="space-y-3">
              {summary.upcoming_deadlines.map((t) => (
                <Link
                  key={t.id}
                  to={`/tenders/${t.id}`}
                  className="block rounded-lg border border-slate-200 p-3 transition hover:border-brand-500 dark:border-slate-800"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="text-xs font-semibold text-brand-600">{t.tender_number}</span>
                      <p className="text-sm font-medium">{t.title}</p>
                      <p className="text-xs text-slate-500 dark:text-slate-400">
                        {t.department} &bull; Due {formatDate(t.deadline)}
                      </p>
                    </div>
                    <StatusBadge status={t.status} />
                  </div>
                </Link>
              ))}
            </div>
          ) : (
            <p className="py-6 text-center text-sm text-slate-500">No tenders closing in the next 14 days.</p>
          )}
        </section>

        {/* AI Recommendations for Bidders OR Recent Audit Activity for Internal Roles */}
        {user?.role === 'bidder' ? (
          <section className="card p-5">
            <div className="mb-4 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-brand-600" />
                <h2 className="text-base font-semibold">AI Recommended Tenders</h2>
              </div>
              <Link to="/assistant" className="text-xs font-medium text-brand-600 hover:underline">
                Ask AI Assistant
              </Link>
            </div>
            {recommendations.length ? (
              <div className="space-y-3">
                {recommendations.slice(0, 4).map((rec) => (
                  <Link
                    key={rec.tender.id}
                    to={`/tenders/${rec.tender.id}`}
                    className="block rounded-lg border border-slate-200 p-3 transition hover:border-brand-500 dark:border-slate-800"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-brand-600">{rec.tender.tender_number}</span>
                      <span className="rounded bg-emerald-100 px-2 py-0.5 text-[11px] font-semibold text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300">
                        {rec.match_score}% Match
                      </span>
                    </div>
                    <p className="mt-1 text-sm font-medium">{rec.tender.title}</p>
                    <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                      {rec.reasons.join(' • ')}
                    </p>
                  </Link>
                ))}
              </div>
            ) : (
              <p className="py-6 text-center text-sm text-slate-500">
                Complete your company profile to receive tailored recommendations.
              </p>
            )}
          </section>
        ) : (
          <section className="card p-5">
            <div className="mb-4 flex items-center gap-2">
              <Activity className="h-4 w-4 text-brand-600" />
              <h2 className="text-base font-semibold">Recent Activity &amp; Audit Trail</h2>
            </div>
            {summary?.recent_activity?.length ? (
              <ul className="space-y-2.5">
                {summary.recent_activity.slice(0, 6).map((act) => (
                  <li
                    key={act.id}
                    className="rounded-lg bg-slate-50 px-3 py-2 text-xs dark:bg-slate-800/50"
                  >
                    <div className="flex items-center justify-between font-medium">
                      <span>{act.action}</span>
                      <span className="text-[11px] text-slate-500">{formatDate(act.created_at, true)}</span>
                    </div>
                    <p className="mt-0.5 text-slate-600 dark:text-slate-300">{act.details}</p>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="py-6 text-center text-sm text-slate-500">No recent audit activity.</p>
            )}
          </section>
        )}
      </div>

      {/* Recent Bids */}
      {user?.role !== 'public_viewer' && (
        <section className="card p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-semibold">
              {user?.role === 'bidder' ? 'Recent Bid Submissions' : 'Latest Submitted Bids'}
            </h2>
            <Link to="/bids" className="text-xs font-medium text-brand-600 hover:underline">
              Manage Bids
            </Link>
          </div>
          {summary?.recent_bids?.length ? (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-200 text-xs uppercase text-slate-500 dark:border-slate-800">
                  <tr>
                    <th className="pb-2 pr-4">Bid Ref</th>
                    <th className="pb-2 pr-4">Tender</th>
                    <th className="pb-2 pr-4">Company</th>
                    <th className="pb-2 pr-4">Bid Amount</th>
                    <th className="pb-2">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {summary.recent_bids.map((b) => (
                    <tr key={b.id}>
                      <td className="py-2.5 pr-4 font-medium">{b.bid_reference}</td>
                      <td className="py-2.5 pr-4">
                        <Link to={`/tenders/${b.tender_id}`} className="text-brand-600 hover:underline">
                          {b.tender_number}
                        </Link>
                      </td>
                      <td className="py-2.5 pr-4">{b.company_name}</td>
                      <td className="py-2.5 pr-4">{formatCurrency(b.bid_amount)}</td>
                      <td className="py-2.5">
                        <StatusBadge status={b.status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="py-4 text-center text-sm text-slate-500">No bids recorded yet.</p>
          )}
        </section>
      )}
    </div>
  );
}
