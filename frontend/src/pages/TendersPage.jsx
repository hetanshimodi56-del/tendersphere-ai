import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { MapPin, Plus, Search, Star } from 'lucide-react';
import { apiRequest } from '../api/client';
import StatusBadge from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { formatCurrency, formatDate, INDIAN_STATES, TENDER_STATUSES } from '../utils/formatters';

export default function TendersPage() {
  const { user } = useAuth();
  const [tenders, setTenders] = useState([]);
  const [pagination, setPagination] = useState({ page: 1, pages: 1, total: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [q, setQ] = useState('');
  const [status, setStatus] = useState('');
  const [stateFilter, setStateFilter] = useState('');
  const [cityFilter, setCityFilter] = useState('');
  const [department, setDepartment] = useState('');
  const [category, setCategory] = useState('');
  const [minValue, setMinValue] = useState('');
  const [maxValue, setMaxValue] = useState('');
  const [sortBy, setSortBy] = useState('created_at');
  const [sortDir, setSortDir] = useState('desc');
  const [favouritesOnly, setFavouritesOnly] = useState(false);
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [page, setPage] = useState(1);

  const canCreate = ['super_admin', 'tender_authority'].includes(user?.role);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError('');
      try {
        const params = new URLSearchParams({
          page: String(page),
          per_page: '9',
          sort_by: sortBy,
          sort_dir: sortDir,
        });
        if (q.trim()) params.set('q', q.trim());
        if (status) params.set('status', status);
        if (stateFilter) params.set('state', stateFilter);
        if (cityFilter.trim()) params.set('city', cityFilter.trim());
        if (department.trim()) params.set('department', department.trim());
        if (category.trim()) params.set('category', category.trim());
        if (minValue) params.set('min_value', minValue);
        if (maxValue) params.set('max_value', maxValue);
        if (favouritesOnly) params.set('favourites_only', 'true');

        const data = await apiRequest(`/api/tenders?${params.toString()}`);
        if (active) {
          setTenders(data.tenders || []);
          setPagination(data.pagination || { page: 1, pages: 1, total: 0 });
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
  }, [q, status, stateFilter, cityFilter, department, category, minValue, maxValue, sortBy, sortDir, favouritesOnly, page]);

  const toggleFav = async (e, tenderId) => {
    e.preventDefault();
    e.stopPropagation();
    try {
      const res = await apiRequest(`/api/tenders/${tenderId}/favourite`, { method: 'POST' });
      setTenders((prev) =>
        prev.map((t) => (t.id === tenderId ? { ...t, is_favourite: res.is_favourite } : t))
      );
    } catch {
      // ignore
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">India Tender Discovery &amp; Registry</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Search tenders by state, city, department, value range, closing date, and saved favourites.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setShowAdvanced((p) => !p)}
            className="btn-secondary"
          >
            {showAdvanced ? 'Hide Filters' : 'Advanced Search'}
          </button>
          {canCreate && (
            <Link to="/tenders/new" className="btn-primary">
              <Plus className="h-4 w-4" /> Create Tender
            </Link>
          )}
        </div>
      </div>

      {/* Filters */}
      <div className="card space-y-3 p-4">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
          <div className="relative md:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={q}
              onChange={(e) => {
                setQ(e.target.value);
                setPage(1);
              }}
              placeholder="Search by tender ID, title, department, or keyword..."
              className="input-field pl-9"
            />
          </div>
          <select
            value={stateFilter}
            onChange={(e) => {
              setStateFilter(e.target.value);
              setPage(1);
            }}
            className="input-field"
          >
            <option value="">All States</option>
            {INDIAN_STATES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <select
            value={status}
            onChange={(e) => {
              setStatus(e.target.value);
              setPage(1);
            }}
            className="input-field"
          >
            <option value="">All Statuses</option>
            {TENDER_STATUSES.filter((s) => canCreate || s !== 'Draft').map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </div>

        {showAdvanced && (
          <div className="grid grid-cols-1 gap-3 border-t border-slate-100 pt-3 dark:border-slate-800 sm:grid-cols-2 md:grid-cols-5">
            <input
              type="text"
              value={cityFilter}
              onChange={(e) => {
                setCityFilter(e.target.value);
                setPage(1);
              }}
              placeholder="City (e.g. Mumbai)"
              className="input-field"
            />
            <input
              type="text"
              value={department}
              onChange={(e) => {
                setDepartment(e.target.value);
                setPage(1);
              }}
              placeholder="Department"
              className="input-field"
            />
            <input
              type="text"
              value={category}
              onChange={(e) => {
                setCategory(e.target.value);
                setPage(1);
              }}
              placeholder="Category"
              className="input-field"
            />
            <input
              type="number"
              min="0"
              value={minValue}
              onChange={(e) => {
                setMinValue(e.target.value);
                setPage(1);
              }}
              placeholder="Min Value (INR)"
              className="input-field"
            />
            <input
              type="number"
              min="0"
              value={maxValue}
              onChange={(e) => {
                setMaxValue(e.target.value);
                setPage(1);
              }}
              placeholder="Max Value (INR)"
              className="input-field"
            />
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2 text-xs dark:border-slate-800">
          <label className="inline-flex cursor-pointer items-center gap-2 font-medium">
            <input
              type="checkbox"
              checked={favouritesOnly}
              onChange={(e) => {
                setFavouritesOnly(e.target.checked);
                setPage(1);
              }}
              className="rounded border-slate-300"
            />
            <Star className="h-3.5 w-3.5 text-amber-500" /> Saved Favourites Only
          </label>
          <div className="flex items-center gap-2">
            <span className="text-slate-500">Sort by:</span>
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              className="rounded border border-slate-300 bg-white px-2 py-1 dark:border-slate-700 dark:bg-slate-800"
            >
              <option value="created_at">Newest</option>
              <option value="deadline">Closing Date</option>
              <option value="estimated_value">Estimated Value</option>
              <option value="title">Title</option>
            </select>
            <select
              value={sortDir}
              onChange={(e) => setSortDir(e.target.value)}
              className="rounded border border-slate-300 bg-white px-2 py-1 dark:border-slate-700 dark:bg-slate-800"
            >
              <option value="desc">Desc</option>
              <option value="asc">Asc</option>
            </select>
          </div>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700 dark:border-rose-900/50 dark:bg-rose-950/30 dark:text-rose-300">
          {error}
        </div>
      )}

      {loading ? (
        <div className="py-12 text-center text-sm text-slate-500">Loading tenders...</div>
      ) : tenders.length === 0 ? (
        <div className="card p-10 text-center text-sm text-slate-500">
          No matching tenders found. Try adjusting your search criteria.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {tenders.map((t) => (
            <Link
              key={t.id}
              to={`/tenders/${t.id}`}
              className="card flex flex-col justify-between p-5 transition hover:border-brand-500"
            >
              <div>
                <div className="mb-2 flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-brand-600">{t.tender_number}</span>
                  <div className="flex items-center gap-1.5">
                    <StatusBadge status={t.status} />
                    <button
                      onClick={(e) => toggleFav(e, t.id)}
                      title={t.is_favourite ? 'Remove from favourites' : 'Save favourite'}
                      className="rounded p-1 hover:bg-slate-100 dark:hover:bg-slate-800"
                    >
                      <Star
                        className={`h-4 w-4 ${
                          t.is_favourite ? 'fill-amber-400 text-amber-400' : 'text-slate-400'
                        }`}
                      />
                    </button>
                  </div>
                </div>
                <h2 className="line-clamp-2 text-base font-semibold">{t.title}</h2>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{t.department}</p>
                <p className="mt-2 line-clamp-2 text-xs text-slate-600 dark:text-slate-300">
                  {t.description}
                </p>
              </div>

              <div className="mt-4 space-y-2 border-t border-slate-100 pt-3 text-xs dark:border-slate-800">
                <div className="flex items-center justify-between">
                  <span className="text-slate-500">Est. Value</span>
                  <span className="font-semibold">{formatCurrency(t.estimated_value)}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-500">EMD / Fee</span>
                  <span>
                    {formatCurrency(t.emd_amount)} / {formatCurrency(t.tender_fee || 0)}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-500">Deadline</span>
                  <span className="font-medium">{formatDate(t.deadline)}</span>
                </div>
                <div className="flex items-center justify-between text-slate-500">
                  <span className="inline-flex items-center gap-1">
                    <MapPin className="h-3.5 w-3.5" /> {t.location}
                  </span>
                  <span>{t.corrigendum_count} corrigendum(s)</span>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}

      {pagination.pages > 1 && (
        <div className="flex items-center justify-between text-sm">
          <span className="text-slate-500">
            Showing page {pagination.page} of {pagination.pages} ({pagination.total} tenders)
          </span>
          <div className="flex gap-2">
            <button disabled={page <= 1} onClick={() => setPage((p) => p - 1)} className="btn-secondary">
              Previous
            </button>
            <button
              disabled={page >= pagination.pages}
              onClick={() => setPage((p) => p + 1)}
              className="btn-secondary"
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
