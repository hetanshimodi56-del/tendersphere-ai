import { useEffect, useState } from 'react';
import { MessageSquareWarning } from 'lucide-react';
import { apiRequest } from '../api/client';
import StatusBadge from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { formatDate } from '../utils/formatters';

export default function ComplaintsPage() {
  const { user } = useAuth();
  const [complaints, setComplaints] = useState([]);
  const [subject, setSubject] = useState('');
  const [category, setCategory] = useState('Procurement Process');
  const [description, setDescription] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const isManager = ['super_admin', 'tender_authority'].includes(user?.role);

  const loadComplaints = async () => {
    setLoading(true);
    try {
      const data = await apiRequest('/api/complaints');
      setComplaints(data.complaints || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadComplaints();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await apiRequest('/api/complaints', {
        method: 'POST',
        body: { subject, category, description },
      });
      setSubject('');
      setDescription('');
      await loadComplaints();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleUpdate = async (id, status) => {
    try {
      await apiRequest(`/api/complaints/${id}`, {
        method: 'PUT',
        body: { status, resolution_notes: `Marked ${status} by ${user?.name}` },
      });
      await loadComplaints();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight">
          <MessageSquareWarning className="h-6 w-6 text-brand-600" /> Grievances &amp; Complaints
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Submit procurement clarifications or grievances and track resolution status.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700 dark:border-rose-900/50 dark:bg-rose-950/30 dark:text-rose-300">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="card space-y-3 p-5">
        <h2 className="text-base font-semibold">Submit New Grievance / Query</h2>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <input
            type="text"
            required
            placeholder="Subject *"
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
            className="input-field sm:col-span-2"
          />
          <select value={category} onChange={(e) => setCategory(e.target.value)} className="input-field">
            <option value="Procurement Process">Procurement Process</option>
            <option value="Eligibility Criteria">Eligibility Criteria</option>
            <option value="EMD / Finance">EMD / Finance</option>
            <option value="Technical Support">Technical Support</option>
          </select>
        </div>
        <textarea
          rows={2}
          required
          placeholder="Describe your issue or clarification request..."
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          className="input-field"
        />
        <button type="submit" className="btn-primary text-xs">Submit Grievance</button>
      </form>

      <div className="card divide-y divide-slate-100 dark:divide-slate-800">
        {loading ? (
          <div className="py-10 text-center text-sm text-slate-500">Loading complaints...</div>
        ) : complaints.length === 0 ? (
          <div className="py-10 text-center text-sm text-slate-500">No complaints recorded.</div>
        ) : (
          complaints.map((c) => (
            <div key={c.id} className="flex flex-col justify-between gap-3 p-4 sm:flex-row sm:items-center">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-semibold">{c.subject}</span>
                  <StatusBadge status={c.status} />
                </div>
                <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">{c.description}</p>
                <p className="mt-1 text-[11px] text-slate-400">
                  {c.category} &bull; Filed by {c.reporter_name} &bull; {formatDate(c.created_at, true)}
                </p>
              </div>
              {isManager && (
                <select
                  value={c.status}
                  onChange={(e) => handleUpdate(c.id, e.target.value)}
                  className="rounded border border-slate-300 bg-white px-2 py-1 text-xs dark:border-slate-700 dark:bg-slate-800"
                >
                  <option value="Open">Open</option>
                  <option value="In Progress">In Progress</option>
                  <option value="Resolved">Resolved</option>
                  <option value="Closed">Closed</option>
                </select>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
