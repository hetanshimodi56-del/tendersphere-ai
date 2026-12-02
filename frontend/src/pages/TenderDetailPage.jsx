import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  Award,
  Ban,
  CalendarClock,
  CheckCircle2,
  ClipboardCheck,
  Download,
  Edit3,
  FileText,
  History,
  Plus,
  Send,
  Sparkles,
  Star,
  Upload,
} from 'lucide-react';
import { apiDownload, apiRequest } from '../api/client';
import StatusBadge from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { formatCurrency, formatDate } from '../utils/formatters';

export default function TenderDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();

  const [tender, setTender] = useState(null);
  const [bids, setBids] = useState([]);
  const [summary, setSummary] = useState(null);
  const [eligibility, setEligibility] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [feedback, setFeedback] = useState('');

  const [bidAmount, setBidAmount] = useState('');
  const [technicalProposal, setTechnicalProposal] = useState('');
  const [emdRef, setEmdRef] = useState('');
  const [feeRef, setFeeRef] = useState('');
  const [complianceNotes, setComplianceNotes] = useState('');

  const [showCorrForm, setShowCorrForm] = useState(false);
  const [corrNumber, setCorrNumber] = useState('');
  const [corrDesc, setCorrDesc] = useState('');
  const [corrDeadline, setCorrDeadline] = useState('');
  const [corrAttachment, setCorrAttachment] = useState('');

  const [extendDeadlineVal, setExtendDeadlineVal] = useState('');
  const [cancelReason, setCancelReason] = useState('');
  const [showExtend, setShowExtend] = useState(false);
  const [showCancel, setShowCancel] = useState(false);

  const [docName, setDocName] = useState('');
  const [docFile, setDocFile] = useState(null);

  const isAuthority = ['super_admin', 'tender_authority'].includes(user?.role);
  const isInternal = ['super_admin', 'tender_authority', 'technical_evaluator', 'financial_evaluator'].includes(
    user?.role
  );

  const loadTender = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiRequest(`/api/tenders/${id}`);
      setTender(data.tender);
      if (isInternal) {
        const bidData = await apiRequest(`/api/tenders/${id}/bids`);
        setBids(bidData.bids || []);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [id, isInternal]);

  useEffect(() => {
    loadTender();
  }, [loadTender]);

  const handleFavourite = async () => {
    try {
      const res = await apiRequest(`/api/tenders/${id}/favourite`, { method: 'POST' });
      setTender((prev) => ({ ...prev, is_favourite: res.is_favourite }));
    } catch (err) {
      setError(err.message);
    }
  };

  const handleLoadSummary = async () => {
    try {
      const data = await apiRequest(`/api/tenders/${id}/summary`);
      setSummary(data.summary);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCheckEligibility = async () => {
    try {
      const data = await apiRequest(`/api/tenders/${id}/eligibility-check`, { method: 'POST' });
      setEligibility(data.eligibility);
    } catch (err) {
      setError(err.message);
    }
  };

  const handlePublish = async () => {
    setError('');
    try {
      await apiRequest(`/api/tenders/${id}/publish`, { method: 'POST' });
      setFeedback('Tender published successfully.');
      await loadTender();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleExtendDeadline = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await apiRequest(`/api/tenders/${id}/extend-deadline`, {
        method: 'POST',
        body: { deadline: new Date(extendDeadlineVal).toISOString() },
      });
      setShowExtend(false);
      setFeedback('Submission deadline extended and interested bidders notified.');
      await loadTender();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCancelTender = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await apiRequest(`/api/tenders/${id}/cancel`, {
        method: 'POST',
        body: { reason: cancelReason },
      });
      setShowCancel(false);
      setFeedback('Tender cancelled.');
      await loadTender();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleSubmitBid = async (e) => {
    e.preventDefault();
    setError('');
    setFeedback('');
    try {
      await apiRequest(`/api/tenders/${id}/bids`, {
        method: 'POST',
        body: {
          bid_amount: bidAmount,
          technical_proposal: technicalProposal,
          emd_reference: emdRef,
          tender_fee_reference: feeRef,
          compliance_notes: complianceNotes,
        },
      });
      setFeedback('Your bid has been submitted successfully.');
      await loadTender();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleWithdrawBid = async (bidId) => {
    setError('');
    try {
      await apiRequest(`/api/bids/${bidId}/withdraw`, {
        method: 'POST',
        body: { reason: 'Withdrawn by bidder prior to tender deadline.' },
      });
      setFeedback('Your bid has been withdrawn.');
      await loadTender();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleAddCorrigendum = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await apiRequest(`/api/tenders/${id}/corrigendums`, {
        method: 'POST',
        body: {
          corrigendum_number: corrNumber,
          description: corrDesc,
          revised_deadline: corrDeadline ? new Date(corrDeadline).toISOString() : undefined,
          attachment_name: corrAttachment,
        },
      });
      setFeedback('Corrigendum published and amendment history updated.');
      setShowCorrForm(false);
      setCorrNumber('');
      setCorrDesc('');
      setCorrDeadline('');
      setCorrAttachment('');
      await loadTender();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleAddDocument = async (e) => {
    e.preventDefault();
    setError('');
    try {
      if (docFile) {
        const fd = new FormData();
        fd.append('file', docFile);
        await apiRequest(`/api/tenders/${id}/documents`, { method: 'POST', body: fd, isFormData: true });
      } else {
        await apiRequest(`/api/tenders/${id}/documents`, { method: 'POST', body: { file_name: docName } });
      }
      setDocName('');
      setDocFile(null);
      setFeedback('Document attached to tender vault.');
      await loadTender();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleAward = async (bidId) => {
    setError('');
    try {
      await apiRequest(`/api/tenders/${id}/award`, { method: 'POST', body: { bid_id: bidId } });
      setFeedback('Tender awarded and contract reference generated.');
      await loadTender();
    } catch (err) {
      setError(err.message);
    }
  };

  if (loading) return <div className="py-12 text-center text-sm text-slate-500">Loading tender details...</div>;
  if (error && !tender) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700 dark:border-rose-900/50 dark:bg-rose-950/30 dark:text-rose-300">
        {error}
      </div>
    );
  }
  if (!tender) return null;

  const canBid =
    user?.role === 'bidder' &&
    ['Published', 'Amended'].includes(tender.status) &&
    (!tender.my_bid || tender.my_bid.status === 'Withdrawn');

  return (
    <div className="space-y-6">
      <div className="card p-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="text-sm font-bold text-brand-600">{tender.tender_number}</span>
              <StatusBadge status={tender.status} />
              <span className="text-xs text-slate-500">{tender.category}</span>
            </div>
            <h1 className="mt-2 text-2xl font-bold tracking-tight">{tender.title}</h1>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              {tender.department} &bull; {tender.location}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button onClick={handleFavourite} className="btn-secondary">
              <Star className={`h-4 w-4 ${tender.is_favourite ? 'fill-amber-400 text-amber-400' : ''}`} />
              {tender.is_favourite ? 'Saved' : 'Save'}
            </button>
            <button onClick={handleLoadSummary} className="btn-secondary">
              <Sparkles className="h-4 w-4 text-brand-600" /> AI Summary
            </button>
            {user?.role === 'bidder' && (
              <button onClick={handleCheckEligibility} className="btn-secondary">
                <ClipboardCheck className="h-4 w-4 text-emerald-600" /> Eligibility
              </button>
            )}
            {isAuthority && (
              <>
                {tender.status === 'Draft' && (
                  <button onClick={handlePublish} className="btn-primary">
                    <Send className="h-4 w-4" /> Publish
                  </button>
                )}
                <button onClick={() => setShowExtend((p) => !p)} className="btn-secondary">
                  <CalendarClock className="h-4 w-4" /> Extend
                </button>
                <button onClick={() => setShowCancel((p) => !p)} className="btn-secondary text-rose-600">
                  <Ban className="h-4 w-4" /> Cancel
                </button>
                <Link to={`/tenders/${tender.id}/edit`} className="btn-primary">
                  <Edit3 className="h-4 w-4" /> Edit
                </Link>
              </>
            )}
          </div>
        </div>

        {showExtend && isAuthority && (
          <form onSubmit={handleExtendDeadline} className="mt-4 flex flex-wrap items-end gap-3 rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60">
            <div>
              <label className="mb-1 block text-xs font-medium">New Submission Deadline</label>
              <input type="datetime-local" required value={extendDeadlineVal} onChange={(e) => setExtendDeadlineVal(e.target.value)} className="input-field" />
            </div>
            <button type="submit" className="btn-primary text-xs">Confirm Extension</button>
          </form>
        )}

        {showCancel && isAuthority && (
          <form onSubmit={handleCancelTender} className="mt-4 flex flex-wrap items-end gap-3 rounded-lg bg-rose-50 p-3 dark:bg-rose-950/30">
            <div className="flex-1">
              <label className="mb-1 block text-xs font-medium">Cancellation Reason</label>
              <input type="text" required value={cancelReason} onChange={(e) => setCancelReason(e.target.value)} placeholder="Administrative reason..." className="input-field" />
            </div>
            <button type="submit" className="rounded-lg bg-rose-600 px-4 py-2 text-xs font-medium text-white hover:bg-rose-700">Confirm Cancellation</button>
          </form>
        )}

        <div className="mt-6 grid grid-cols-2 gap-4 border-t border-slate-100 pt-4 text-sm dark:border-slate-800 sm:grid-cols-5">
          <div>
            <span className="block text-xs text-slate-500">Estimated Value</span>
            <span className="font-semibold">{formatCurrency(tender.estimated_value)}</span>
          </div>
          <div>
            <span className="block text-xs text-slate-500">EMD Amount</span>
            <span className="font-semibold">{formatCurrency(tender.emd_amount)}</span>
          </div>
          <div>
            <span className="block text-xs text-slate-500">Tender Fee</span>
            <span className="font-semibold">{formatCurrency(tender.tender_fee || 0)}</span>
          </div>
          <div>
            <span className="block text-xs text-slate-500">Published</span>
            <span className="font-medium">{formatDate(tender.publication_date)}</span>
          </div>
          <div>
            <span className="block text-xs text-slate-500">Submission Deadline</span>
            <span className="font-semibold text-amber-600 dark:text-amber-400">
              {formatDate(tender.deadline, true)}
            </span>
          </div>
        </div>

        <div className="mt-5 space-y-3 text-sm">
          <div>
            <h3 className="font-semibold">Scope &amp; Description</h3>
            <p className="mt-1 text-slate-600 dark:text-slate-300">{tender.description}</p>
          </div>
          {tender.eligibility_criteria && (
            <div>
              <h3 className="font-semibold">Eligibility Criteria</h3>
              <p className="mt-1 text-slate-600 dark:text-slate-300">{tender.eligibility_criteria}</p>
            </div>
          )}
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

      {summary && (
        <section className="card border-brand-200 p-5 dark:border-brand-900/50">
          <div className="mb-3 flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-brand-600" />
            <h2 className="text-base font-semibold">AI Document &amp; Tender Summary</h2>
          </div>
          <ul className="list-disc space-y-1.5 pl-5 text-sm text-slate-700 dark:text-slate-300">
            {summary.key_points.map((pt, idx) => (
              <li key={idx}>{pt}</li>
            ))}
          </ul>
          <p className="mt-3 text-xs italic text-slate-500">{summary.advisory_notice}</p>
        </section>
      )}

      {eligibility && (
        <section className="card p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-semibold">Pre-Qualification Eligibility Check</h2>
            <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold dark:bg-slate-800">
              {eligibility.overall_status}
            </span>
          </div>
          <div className="space-y-2">
            {eligibility.checks.map((chk, idx) => (
              <div key={idx} className="flex items-start justify-between gap-3 rounded-lg border border-slate-200 p-3 text-sm dark:border-slate-800">
                <div>
                  <p className="font-medium">{chk.criterion}</p>
                  <p className="text-xs text-slate-500 dark:text-slate-400">{chk.detail}</p>
                </div>
                <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-semibold dark:bg-slate-800">{chk.status}</span>
              </div>
            ))}
          </div>
          <p className="mt-3 text-xs italic text-slate-500">{eligibility.advisory_notice}</p>
        </section>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="card p-5">
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <History className="h-4 w-4 text-amber-600" />
              <h2 className="text-base font-semibold">Corrigendums ({tender.corrigendums?.length || 0})</h2>
            </div>
            {isAuthority && (
              <button onClick={() => setShowCorrForm((prev) => !prev)} className="btn-secondary py-1.5 text-xs">
                <Plus className="h-3.5 w-3.5" /> Add Corrigendum
              </button>
            )}
          </div>

          {showCorrForm && isAuthority && (
            <form onSubmit={handleAddCorrigendum} className="mb-4 space-y-3 rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60">
              <input type="text" required placeholder="Corrigendum Number" value={corrNumber} onChange={(e) => setCorrNumber(e.target.value)} className="input-field" />
              <textarea rows={2} required placeholder="Describe amendment details..." value={corrDesc} onChange={(e) => setCorrDesc(e.target.value)} className="input-field" />
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                <input type="datetime-local" value={corrDeadline} onChange={(e) => setCorrDeadline(e.target.value)} className="input-field" />
                <input type="text" placeholder="Attachment Reference" value={corrAttachment} onChange={(e) => setCorrAttachment(e.target.value)} className="input-field" />
              </div>
              <div className="flex justify-end gap-2">
                <button type="button" onClick={() => setShowCorrForm(false)} className="btn-secondary text-xs">Cancel</button>
                <button type="submit" className="btn-primary text-xs">Publish</button>
              </div>
            </form>
          )}

          {tender.corrigendums?.length ? (
            <div className="space-y-3">
              {tender.corrigendums.map((c) => (
                <div key={c.id} className="rounded-lg border border-amber-200/70 bg-amber-50/50 p-3 text-sm dark:border-amber-900/40 dark:bg-amber-950/20">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-amber-800 dark:text-amber-300">{c.corrigendum_number}</span>
                    <span className="text-xs text-slate-500">{formatDate(c.publication_date)}</span>
                  </div>
                  <p className="mt-1 text-xs text-slate-700 dark:text-slate-300">{c.description}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="py-4 text-center text-xs text-slate-500">No corrigendums published.</p>
          )}

          {tender.amendment_history?.length > 0 && (
            <div className="mt-5 border-t border-slate-100 pt-4 dark:border-slate-800">
              <h3 className="mb-2 text-xs font-semibold uppercase text-slate-500">Old vs. New Amendment Comparison</h3>
              <div className="space-y-1.5 text-xs">
                {tender.amendment_history.map((a) => (
                  <div key={a.id} className="rounded bg-slate-50 px-2.5 py-1.5 dark:bg-slate-800/50">
                    <span className="font-semibold">{a.field_name}:</span>{' '}
                    <span className="text-rose-600 line-through">{a.old_value || '—'}</span> &rarr;{' '}
                    <span className="font-medium text-emerald-600">{a.new_value || '—'}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </section>

        <section className="card p-5">
          <div className="mb-4 flex items-center gap-2">
            <FileText className="h-4 w-4 text-brand-600" />
            <h2 className="text-base font-semibold">Tender Documents ({tender.documents?.length || 0})</h2>
          </div>

          {isAuthority && (
            <form onSubmit={handleAddDocument} className="mb-4 flex flex-col gap-2 rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60 sm:flex-row">
              <input type="file" onChange={(e) => setDocFile(e.target.files?.[0] || null)} className="text-xs" />
              {!docFile && (
                <input type="text" placeholder="Or reference filename" value={docName} onChange={(e) => setDocName(e.target.value)} className="input-field text-xs" />
              )}
              <button type="submit" disabled={!docFile && !docName.trim()} className="btn-primary shrink-0 text-xs">
                <Upload className="h-3.5 w-3.5" /> Add
              </button>
            </form>
          )}

          {tender.documents?.length ? (
            <ul className="space-y-2">
              {tender.documents.map((doc) => (
                <li key={doc.id} className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-xs dark:border-slate-800">
                  <div>
                    <span className="font-medium">{doc.file_name}</span>
                    <span className="ml-2 text-slate-500">v{doc.version}</span>
                  </div>
                  <button
                    onClick={() => apiDownload(`/api/documents/${doc.id}/download`, doc.file_name).catch((e) => setError(e.message))}
                    className="inline-flex items-center gap-1 text-brand-600 hover:underline"
                  >
                    <Download className="h-3.5 w-3.5" /> Download
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <p className="py-4 text-center text-xs text-slate-500">No documents attached yet.</p>
          )}
        </section>
      </div>

      {user?.role === 'bidder' && tender.my_bid && (
        <section className="card border-emerald-200 p-5 dark:border-emerald-900/50">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="h-5 w-5 text-emerald-600" />
              <h2 className="text-base font-semibold">Your Bid ({tender.my_bid.bid_reference})</h2>
            </div>
            <div className="flex items-center gap-2">
              <StatusBadge status={tender.my_bid.status} />
              {tender.my_bid.status !== 'Withdrawn' && tender.my_bid.status !== 'Awarded' && (
                <button onClick={() => handleWithdrawBid(tender.my_bid.id)} className="btn-secondary py-1 text-xs text-rose-600">
                  Withdraw Bid
                </button>
              )}
            </div>
          </div>
          <div className="mt-3 grid grid-cols-1 gap-3 text-sm sm:grid-cols-3">
            <div>
              <span className="text-xs text-slate-500">Quoted Amount</span>
              <p className="font-semibold">{formatCurrency(tender.my_bid.bid_amount)}</p>
            </div>
            <div>
              <span className="text-xs text-slate-500">EMD / Fee Ref</span>
              <p className="font-medium">{tender.my_bid.emd_reference || '—'} / {tender.my_bid.tender_fee_reference || '—'}</p>
            </div>
            <div>
              <span className="text-xs text-slate-500">Submitted At</span>
              <p className="font-medium">{formatDate(tender.my_bid.submitted_at, true)}</p>
            </div>
          </div>
        </section>
      )}

      {canBid && (
        <section className="card p-6">
          <h2 className="mb-4 text-base font-semibold">Submit Online Bid</h2>
          <form onSubmit={handleSubmitBid} className="space-y-4">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div>
                <label className="mb-1 block text-xs font-medium">Financial Bid Amount (INR) *</label>
                <input type="number" min="1" required value={bidAmount} onChange={(e) => setBidAmount(e.target.value)} className="input-field" />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">EMD Payment Ref</label>
                <input type="text" value={emdRef} onChange={(e) => setEmdRef(e.target.value)} placeholder="UTR / BG Ref" className="input-field" />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Tender Fee Ref</label>
                <input type="text" value={feeRef} onChange={(e) => setFeeRef(e.target.value)} placeholder="Fee Receipt Ref" className="input-field" />
              </div>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Technical Proposal Summary *</label>
              <textarea rows={3} required value={technicalProposal} onChange={(e) => setTechnicalProposal(e.target.value)} className="input-field" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Compliance Notes</label>
              <input type="text" value={complianceNotes} onChange={(e) => setComplianceNotes(e.target.value)} className="input-field" />
            </div>
            <div className="flex justify-end">
              <button type="submit" className="btn-primary">Submit Bid</button>
            </div>
          </form>
        </section>
      )}

      {isInternal && (
        <section className="card p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-semibold">Bid Comparison &amp; L1 Ranking ({bids.length})</h2>
            {tender.contract && (
              <span className="inline-flex items-center gap-1 rounded-full bg-green-100 px-3 py-1 text-xs font-semibold text-green-800 dark:bg-green-900/40 dark:text-green-300">
                <Award className="h-3.5 w-3.5" /> Contract: {tender.contract.contract_reference}
              </span>
            )}
          </div>
          {bids.length ? (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-200 text-xs uppercase text-slate-500 dark:border-slate-800">
                  <tr>
                    <th className="pb-2 pr-4">Rank</th>
                    <th className="pb-2 pr-4">Bid Ref</th>
                    <th className="pb-2 pr-4">Company</th>
                    <th className="pb-2 pr-4">Amount</th>
                    <th className="pb-2 pr-4">Evaluations</th>
                    <th className="pb-2 pr-4">Status</th>
                    {isAuthority && !tender.contract && <th className="pb-2">Action</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {bids.map((b) => (
                    <tr key={b.id}>
                      <td className="py-3 pr-4 font-bold">{b.financial_rank ? `L${b.financial_rank}` : '—'}</td>
                      <td className="py-3 pr-4 font-medium">{b.bid_reference}</td>
                      <td className="py-3 pr-4">{b.company_name}</td>
                      <td className="py-3 pr-4 font-semibold">{formatCurrency(b.bid_amount)}</td>
                      <td className="py-3 pr-4 text-xs text-slate-500">
                        {b.evaluations?.length
                          ? b.evaluations.map((ev) => `${ev.evaluation_type}: ${ev.score}/100 (${ev.approval_status})`).join(', ')
                          : 'Pending'}
                      </td>
                      <td className="py-3 pr-4">
                        <StatusBadge status={b.status} />
                      </td>
                      {isAuthority && !tender.contract && b.status !== 'Withdrawn' && (
                        <td className="py-3">
                          <button onClick={() => handleAward(b.id)} className="btn-secondary py-1 text-xs">
                            Award Tender
                          </button>
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="py-4 text-center text-sm text-slate-500">No bids submitted yet.</p>
          )}
        </section>
      )}
    </div>
  );
}
