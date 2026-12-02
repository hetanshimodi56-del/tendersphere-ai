import { useEffect, useState } from 'react';
import { Download, FileSpreadsheet, FileText } from 'lucide-react';
import { apiDownload, apiRequest } from '../api/client';
import { formatCurrency } from '../utils/formatters';

export default function ReportsPage() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    apiRequest('/api/reports/overview')
      .then((data) => setReport(data))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const exportCsv = () => {
    if (!report) return;
    const rows = [
      ['Group', 'Label', 'Count', 'Total Estimated Value (INR)'],
      ...report.tenders_by_status.map((r) => ['Tender Status', r.label, r.count, r.total_value]),
      ...report.tenders_by_state.map((r) => ['State', r.state, r.count, r.total_value]),
      ...report.tenders_by_department.map((r) => ['Department', r.department, r.count, r.total_value]),
      ...report.bids_by_status.map((r) => ['Bid Status', r.status, r.count, '']),
    ];
    const csv = rows.map((row) => row.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'tendersphere_report.csv';
    link.click();
    URL.revokeObjectURL(url);
  };

  if (loading) return <div className="py-12 text-center text-sm text-slate-500">Loading analytics...</div>;
  if (error) {
    return (
      <div className="rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700 dark:border-rose-900/50 dark:bg-rose-950/30 dark:text-rose-300">
        {error}
      </div>
    );
  }

  const maxStatusCount = Math.max(1, ...(report?.tenders_by_status || []).map((s) => s.count));
  const maxStateVal = Math.max(1, ...(report?.tenders_by_state || []).map((s) => s.total_value));

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Analytics &amp; Reporting</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Live database metrics across tenders, Indian states, departments, bids, and EMD finance.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => apiDownload('/api/reports/export/pdf', 'tendersphere_analytics.pdf').catch((e) => setError(e.message))}
            className="btn-secondary text-xs"
          >
            <FileText className="h-4 w-4 text-rose-600" /> Export PDF
          </button>
          <button
            onClick={() => apiDownload('/api/reports/export/excel', 'tendersphere_analytics.xlsx').catch((e) => setError(e.message))}
            className="btn-secondary text-xs"
          >
            <FileSpreadsheet className="h-4 w-4 text-emerald-600" /> Export Excel
          </button>
          <button onClick={exportCsv} className="btn-secondary text-xs">
            <Download className="h-4 w-4" /> Export CSV
          </button>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-6">
        {[
          { label: 'Total Tenders', value: report?.total_tenders ?? 0 },
          { label: 'Registered Companies', value: report?.total_companies ?? 0 },
          { label: 'Corrigendums', value: report?.total_corrigendums ?? 0 },
          { label: 'Evaluations', value: report?.total_evaluations ?? 0 },
          { label: 'EMD / Fees Collected', value: formatCurrency(report?.emd_collected ?? 0) },
          { label: 'EMD Refunded', value: formatCurrency(report?.emd_refunded ?? 0) },
        ].map((kpi) => (
          <div key={kpi.label} className="card p-4">
            <span className="text-[11px] font-medium uppercase text-slate-500">{kpi.label}</span>
            <p className="mt-1.5 text-xl font-bold">{kpi.value}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="card p-5">
          <h2 className="mb-4 text-base font-semibold">Tenders by Status</h2>
          <div className="space-y-3">
            {report?.tenders_by_status?.map((row) => (
              <div key={row.label} className="space-y-1">
                <div className="flex justify-between text-xs font-medium">
                  <span>{row.label}</span>
                  <span>
                    {row.count} ({formatCurrency(row.total_value)})
                  </span>
                </div>
                <div className="h-3 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                  <div
                    className="h-full rounded-full bg-brand-600 transition-all"
                    style={{ width: `${(row.count / maxStatusCount) * 100}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="card p-5">
          <h2 className="mb-4 text-base font-semibold">State-Wise Procurement Value</h2>
          <div className="space-y-3">
            {report?.tenders_by_state?.map((row) => (
              <div key={row.state} className="space-y-1">
                <div className="flex justify-between text-xs font-medium">
                  <span>{row.state}</span>
                  <span>
                    {row.count} tender(s) &bull; {formatCurrency(row.total_value)}
                  </span>
                </div>
                <div className="h-3 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                  <div
                    className="h-full rounded-full bg-emerald-600 transition-all"
                    style={{ width: `${(row.total_value / maxStateVal) * 100}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>

      <section className="card p-5">
        <h2 className="mb-4 text-base font-semibold">Department-Wise Breakdown</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 text-xs uppercase text-slate-500 dark:border-slate-800">
              <tr>
                <th className="pb-2 pr-4">Department</th>
                <th className="pb-2 pr-4">Tenders</th>
                <th className="pb-2">Total Est. Value</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {report?.tenders_by_department?.map((row) => (
                <tr key={row.department}>
                  <td className="py-2.5 pr-4 font-medium">{row.department}</td>
                  <td className="py-2.5 pr-4">{row.count}</td>
                  <td className="py-2.5 font-semibold">{formatCurrency(row.total_value)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
