import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Globe, MapPin, Search, ShieldCheck } from 'lucide-react';
import { apiRequest } from '../api/client';
import StatusBadge from '../components/StatusBadge';
import { formatCurrency, formatDate, INDIAN_STATES } from '../utils/formatters';

export default function PublicPortalPage() {
  const [tenders, setTenders] = useState([]);
  const [q, setQ] = useState('');
  const [state, setState] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      try {
        const params = new URLSearchParams();
        if (q.trim()) params.set('q', q.trim());
        if (state) params.set('state', state);
        const data = await apiRequest(`/api/public/tenders?${params.toString()}`);
        if (active) setTenders(data.tenders || []);
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [q, state]);

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950">
      <header className="border-b border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 text-white">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-base font-bold">TenderSphere AI — Public Viewer Portal</h1>
              <p className="text-xs text-slate-500">Transparent Public Procurement Feed (India)</p>
            </div>
          </div>
          <Link to="/login" className="btn-primary text-xs">
            Sign In / Bidder Portal
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6">
        <div className="card grid grid-cols-1 gap-3 p-4 sm:grid-cols-3">
          <div className="relative sm:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search public tenders by ID, title, or department..."
              className="input-field pl-9"
            />
          </div>
          <select value={state} onChange={(e) => setState(e.target.value)} className="input-field">
            <option value="">All Indian States</option>
            {INDIAN_STATES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </div>

        {loading ? (
          <div className="py-12 text-center text-sm text-slate-500">Loading public tenders...</div>
        ) : tenders.length === 0 ? (
          <div className="card p-10 text-center text-sm text-slate-500">No public tenders match your filter.</div>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {tenders.map((t) => (
              <div key={t.id} className="card flex flex-col justify-between p-5">
                <div>
                  <div className="mb-2 flex items-center justify-between">
                    <span className="text-xs font-bold text-brand-600">{t.tender_number}</span>
                    <StatusBadge status={t.status} />
                  </div>
                  <h2 className="text-base font-semibold">{t.title}</h2>
                  <p className="mt-1 text-xs text-slate-500">{t.department}</p>
                  <p className="mt-2 line-clamp-3 text-xs text-slate-600 dark:text-slate-300">{t.description}</p>
                </div>
                <div className="mt-4 space-y-1.5 border-t border-slate-100 pt-3 text-xs dark:border-slate-800">
                  <div className="flex justify-between">
                    <span className="text-slate-500">Est. Value</span>
                    <span className="font-semibold">{formatCurrency(t.estimated_value)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Deadline</span>
                    <span className="font-medium">{formatDate(t.deadline)}</span>
                  </div>
                  <div className="flex items-center justify-between text-slate-500">
                    <span className="inline-flex items-center gap-1">
                      <MapPin className="h-3.5 w-3.5" /> {t.location}
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <Globe className="h-3.5 w-3.5" /> {t.corrigendum_count} amendment(s)
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
