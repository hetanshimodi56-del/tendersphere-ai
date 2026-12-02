import { useEffect, useState } from 'react';
import { CheckCircle2, IndianRupee, RefreshCw } from 'lucide-react';
import { apiRequest } from '../api/client';
import StatusBadge from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { formatCurrency, formatDate } from '../utils/formatters';

export default function FinancePage() {
  const { user } = useAuth();
  const [payments, setPayments] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [tenders, setTenders] = useState([]);
  const [summary, setSummary] = useState(null);
  const [gatewayInfo, setGatewayInfo] = useState({ configured: false, provider: 'razorpay' });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [feedback, setFeedback] = useState('');

  const [tenderId, setTenderId] = useState('');
  const [paymentType, setPaymentType] = useState('EMD');
  const [paymentMode, setPaymentMode] = useState('Online Gateway');
  const [amount, setAmount] = useState('');
  const [remarks, setRemarks] = useState('');

  const isFinanceAdmin = ['super_admin', 'tender_authority', 'financial_evaluator'].includes(user?.role);

  const loadData = async () => {
    setLoading(true);
    try {
      const [payData, tenderData, sumData] = await Promise.all([
        apiRequest('/api/finance/payments'),
        apiRequest('/api/tenders?per_page=50'),
        isFinanceAdmin ? apiRequest('/api/finance/summary') : Promise.resolve(null),
      ]);
      setPayments(payData.payments || []);
      setTransactions(payData.transactions || []);
      setGatewayInfo({ configured: payData.gateway_configured, provider: payData.gateway_provider });
      setTenders(tenderData.tenders || []);
      setSummary(sumData);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [isFinanceAdmin]);

  const handleRecordPayment = async (e) => {
    e.preventDefault();
    setError('');
    setFeedback('');
    try {
      await apiRequest('/api/finance/payments', {
        method: 'POST',
        body: {
          tender_id: Number(tenderId),
          payment_type: paymentType,
          payment_mode: paymentMode,
          amount: amount ? Number(amount) : undefined,
          remarks,
        },
      });
      setFeedback('Payment recorded and transaction ledger updated.');
      setAmount('');
      setRemarks('');
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleVerify = async (id) => {
    try {
      await apiRequest(`/api/finance/payments/${id}/verify`, { method: 'POST' });
      setFeedback('Payment verified.');
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleRefund = async (id) => {
    try {
      await apiRequest(`/api/finance/payments/${id}/refund`, { method: 'POST' });
      setFeedback('EMD/Fee refund processed.');
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight">
            <IndianRupee className="h-6 w-6 text-brand-600" /> EMD &amp; Finance Management
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Track EMD deposits, tender fees, MSME exemptions, refunds, and ledger transactions.
          </p>
        </div>
        <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium dark:bg-slate-800">
          Gateway: {gatewayInfo.provider} ({gatewayInfo.configured ? 'Live Keys Configured' : 'Sandbox Mode'})
        </span>
      </div>

      {summary && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="card p-5">
            <span className="text-xs font-medium uppercase text-slate-500">Total Collected / Verified</span>
            <p className="mt-2 text-2xl font-bold text-emerald-600">{formatCurrency(summary.total_collected)}</p>
          </div>
          <div className="card p-5">
            <span className="text-xs font-medium uppercase text-slate-500">Total Refunded</span>
            <p className="mt-2 text-2xl font-bold text-purple-600">{formatCurrency(summary.total_refunded)}</p>
          </div>
        </div>
      )}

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

      {['bidder', 'super_admin', 'tender_authority'].includes(user?.role) && (
        <form onSubmit={handleRecordPayment} className="card grid grid-cols-1 gap-3 p-5 md:grid-cols-5">
          <select required value={tenderId} onChange={(e) => setTenderId(e.target.value)} className="input-field">
            <option value="">Select Tender *</option>
            {tenders.map((t) => (
              <option key={t.id} value={t.id}>
                {t.tender_number} ({formatCurrency(t.emd_amount)})
              </option>
            ))}
          </select>
          <select value={paymentType} onChange={(e) => setPaymentType(e.target.value)} className="input-field">
            <option value="EMD">EMD Deposit</option>
            <option value="Tender Fee">Tender Fee</option>
          </select>
          <select value={paymentMode} onChange={(e) => setPaymentMode(e.target.value)} className="input-field">
            <option value="Online Gateway">Online Gateway</option>
            <option value="NEFT/RTGS">NEFT / RTGS</option>
            <option value="Bank Guarantee">Bank Guarantee</option>
            <option value="MSME Exemption">MSME Exemption</option>
          </select>
          <input
            type="number"
            min="0"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            placeholder="Amount (auto if blank)"
            className="input-field"
          />
          <button type="submit" className="btn-primary">Record Payment</button>
        </form>
      )}

      <section className="card overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3 dark:border-slate-800">
          <h2 className="text-base font-semibold">EMD &amp; Fee Payment Records ({payments.length})</h2>
        </div>
        {loading ? (
          <div className="py-10 text-center text-sm text-slate-500">Loading payments...</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500 dark:border-slate-800 dark:bg-slate-800/40">
                <tr>
                  <th className="px-4 py-3">Reference</th>
                  <th className="px-4 py-3">Tender</th>
                  <th className="px-4 py-3">Company</th>
                  <th className="px-4 py-3">Type / Mode</th>
                  <th className="px-4 py-3">Amount</th>
                  <th className="px-4 py-3">Status</th>
                  {isFinanceAdmin && <th className="px-4 py-3">Actions</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {payments.map((p) => (
                  <tr key={p.id}>
                    <td className="px-4 py-3 font-medium">{p.payment_reference}</td>
                    <td className="px-4 py-3">{p.tender_number}</td>
                    <td className="px-4 py-3">{p.company_name}</td>
                    <td className="px-4 py-3 text-xs">
                      {p.payment_type} ({p.payment_mode})
                    </td>
                    <td className="px-4 py-3 font-semibold">{formatCurrency(p.amount)}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={p.status} />
                    </td>
                    {isFinanceAdmin && (
                      <td className="px-4 py-3">
                        <div className="flex gap-2">
                          {p.status === 'Paid' && (
                            <button onClick={() => handleVerify(p.id)} className="btn-secondary py-1 text-xs">
                              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" /> Verify
                            </button>
                          )}
                          {p.status !== 'Refunded' && (
                            <button onClick={() => handleRefund(p.id)} className="btn-secondary py-1 text-xs">
                              <RefreshCw className="h-3.5 w-3.5 text-purple-600" /> Refund
                            </button>
                          )}
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="card overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3 dark:border-slate-800">
          <h2 className="text-base font-semibold">Transaction Ledger ({transactions.length})</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 uppercase text-slate-500 dark:border-slate-800 dark:bg-slate-800/40">
              <tr>
                <th className="px-4 py-2.5">Transaction Ref</th>
                <th className="px-4 py-2.5">Type</th>
                <th className="px-4 py-2.5">Amount</th>
                <th className="px-4 py-2.5">Status</th>
                <th className="px-4 py-2.5">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {transactions.map((tx) => (
                <tr key={tx.id}>
                  <td className="px-4 py-2.5 font-medium">{tx.transaction_ref}</td>
                  <td className="px-4 py-2.5">{tx.tx_type}</td>
                  <td className="px-4 py-2.5 font-semibold">{formatCurrency(tx.amount)}</td>
                  <td className="px-4 py-2.5">{tx.status}</td>
                  <td className="px-4 py-2.5 text-slate-500">{formatDate(tx.created_at, true)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
