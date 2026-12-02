import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2 } from 'lucide-react';
import { apiRequest } from '../api/client';
import StatusBadge from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { BID_STATUSES, formatCurrency, formatDate } from '../utils/formatters';

export default function BidsPage() {
  const { user } = useAuth();
  const [bids, setBids] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [evalModalBid, setEvalModalBid] = useState(null);
  const [score, setScore] = useState('85');
  const [remarks, setRemarks] = useState('');
  const [recommendation, setRecommendation] = useState('Qualified');
  const [eligibilityVerified, setEligibilityVerified] = useState(true);
  const [documentsVerified, setDocumentsVerified] = useState(true);

  const isInternal = ['super_admin', 'tender_authority', 'technical_evaluator', 'financial_evaluator'].includes(
    user?.role
  );
  const isAuthority = ['super_admin', 'tender_authority'].includes(user?.role);
  const canEvaluate = ['super_admin', 'technical_evaluator', 'financial_evaluator'].includes(user?.role);

  const loadBids = async () => {
    setLoading(true);
    try {
      const data = await apiRequest('/api/bids');
      setBids(data.bids || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadBids();
  }, []);

  const handleStatusChange = async (bidId, status) => {
    try {
      await apiRequest(`/api/bids/${bidId}/status`, { method: 'PUT', body: { status } });
      await loadBids();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleSaveEvaluation = async (e) => {
    e.preventDefault();
    if (!evalModalBid) return;
    try {
      await apiRequest(`/api/bids/${evalModalBid.id}/evaluations`, {
        method: 'POST',
        body: {
          evaluation_type: user?.role === 'financial_evaluator' ? 'financial' : 'technical',
          score: Number(score),
          remarks,
          recommendation,
          eligibility_verified: eligibilityVerified,
          documents_verified: documentsVerified,
        },
      });
      setEvalModalBid(null);
      setRemarks('');
      await loadBids();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleApproveEval = async (evalId) => {
    try {
      await apiRequest(`/api/evaluations/${evalId}/approve`, {
        method: 'POST',
        body: { approval_status: 'Approved' },
      });
      await loadBids();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleWithdraw = async (bidId) => {
    try {
      await apiRequest(`/api/bids/${bidId}/withdraw`, {
        method: 'POST',
        body: { reason: 'Withdrawn by bidder prior to tender deadline.' },
      });
      await loadBids();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">
          {user?.role === 'bidder' ? 'My Bid Submissions' : 'Bid Management & Evaluation'}
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Track submitted bids, eligibility/document verification, scoring, approvals, and withdrawals.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700 dark:border-rose-900/50 dark:bg-rose-950/30 dark:text-rose-300">
          {error}
        </div>
      )}

      <div className="card overflow-hidden">
        {loading ? (
          <div className="py-12 text-center text-sm text-slate-500">Loading bids...</div>
        ) : bids.length === 0 ? (
          <div className="p-10 text-center text-sm text-slate-500">No bid records found.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500 dark:border-slate-800 dark:bg-slate-800/40">
                <tr>
                  <th className="px-4 py-3">Bid Ref</th>
                  <th className="px-4 py-3">Tender</th>
                  <th className="px-4 py-3">Company</th>
                  <th className="px-4 py-3">Bid Amount</th>
                  <th className="px-4 py-3">Evaluations</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {bids.map((b) => (
                  <tr key={b.id}>
                    <td className="px-4 py-3 font-medium">
                      {b.bid_reference}
                      <span className="block text-[11px] text-slate-400">{formatDate(b.submitted_at)}</span>
                    </td>
                    <td className="px-4 py-3">
                      <Link to={`/tenders/${b.tender_id}`} className="font-medium text-brand-600 hover:underline">
                        {b.tender_number}
                      </Link>
                      <span className="block max-w-xs truncate text-xs text-slate-500">{b.tender_title}</span>
                    </td>
                    <td className="px-4 py-3">{b.company_name}</td>
                    <td className="px-4 py-3 font-semibold">{formatCurrency(b.bid_amount)}</td>
                    <td className="px-4 py-3 text-xs">
                      {b.evaluations?.length ? (
                        <div className="space-y-1">
                          {b.evaluations.map((ev) => (
                            <div key={ev.id} className="flex items-center gap-2">
                              <span>
                                {ev.evaluation_type}: <b>{ev.score}/100</b> ({ev.approval_status})
                              </span>
                              {isAuthority && ev.approval_status === 'Pending' && (
                                <button
                                  onClick={() => handleApproveEval(ev.id)}
                                  className="inline-flex items-center gap-0.5 text-emerald-600 hover:underline"
                                >
                                  <CheckCircle2 className="h-3 w-3" /> Approve
                                </button>
                              )}
                            </div>
                          ))}
                        </div>
                      ) : (
                        <span className="text-slate-400">Pending</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={b.status} />
                    </td>
                    <td className="px-4 py-3">
                      {isInternal ? (
                        <div className="flex flex-wrap items-center gap-2">
                          <select
                            value={b.status}
                            onChange={(e) => handleStatusChange(b.id, e.target.value)}
                            className="rounded border border-slate-300 bg-white px-2 py-1 text-xs dark:border-slate-700 dark:bg-slate-800"
                          >
                            {BID_STATUSES.map((s) => (
                              <option key={s} value={s}>{s}</option>
                            ))}
                          </select>
                          {canEvaluate && b.status !== 'Withdrawn' && (
                            <button onClick={() => setEvalModalBid(b)} className="btn-secondary py-1 text-xs">
                              Evaluate
                            </button>
                          )}
                        </div>
                      ) : (
                        b.status !== 'Withdrawn' &&
                        b.status !== 'Awarded' && (
                          <button onClick={() => handleWithdraw(b.id)} className="btn-secondary py-1 text-xs text-rose-600">
                            Withdraw
                          </button>
                        )
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {evalModalBid && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="card w-full max-w-md p-6">
            <h2 className="text-lg font-semibold">Evaluate Bid {evalModalBid.bid_reference}</h2>
            <p className="mb-4 text-xs text-slate-500">{evalModalBid.company_name}</p>
            <form onSubmit={handleSaveEvaluation} className="space-y-4">
              <div>
                <label className="mb-1 block text-xs font-medium">Score (0 - 100)</label>
                <input type="number" min="0" max="100" required value={score} onChange={(e) => setScore(e.target.value)} className="input-field" />
              </div>
              <div className="flex gap-4 text-xs">
                <label className="inline-flex items-center gap-1.5">
                  <input type="checkbox" checked={eligibilityVerified} onChange={(e) => setEligibilityVerified(e.target.checked)} />
                  Eligibility Verified
                </label>
                <label className="inline-flex items-center gap-1.5">
                  <input type="checkbox" checked={documentsVerified} onChange={(e) => setDocumentsVerified(e.target.checked)} />
                  Documents Verified
                </label>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Recommendation</label>
                <select value={recommendation} onChange={(e) => setRecommendation(e.target.value)} className="input-field">
                  <option value="Qualified">Qualified</option>
                  <option value="Clarification Needed">Clarification Needed</option>
                  <option value="Disqualified">Disqualified</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Evaluation Remarks</label>
                <textarea rows={3} required value={remarks} onChange={(e) => setRemarks(e.target.value)} className="input-field" />
              </div>
              <div className="flex justify-end gap-2">
                <button type="button" onClick={() => setEvalModalBid(null)} className="btn-secondary">Cancel</button>
                <button type="submit" className="btn-primary">Save Evaluation</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
