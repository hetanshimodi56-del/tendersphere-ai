import { useEffect, useState } from 'react';
import { FileSearch, GitCompare, Sparkles, Upload } from 'lucide-react';
import { apiRequest } from '../api/client';
import { formatDate } from '../utils/formatters';

export default function DocIntelligencePage() {
  const [analyses, setAnalyses] = useState([]);
  const [selected, setSelected] = useState(null);
  const [file, setFile] = useState(null);
  const [pastedText, setPastedText] = useState('');
  const [fileName, setFileName] = useState('Tender_RFP_Extract.txt');
  const [compareA, setCompareA] = useState('');
  const [compareB, setCompareB] = useState('');
  const [comparison, setComparison] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const loadHistory = async () => {
    setLoading(true);
    try {
      const data = await apiRequest('/api/doc-intelligence/history');
      const list = data.analyses || [];
      setAnalyses(list);
      if (list.length > 0 && !selected) setSelected(list[0]);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const handleAnalyze = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      let res;
      if (file) {
        const fd = new FormData();
        fd.append('file', file);
        res = await apiRequest('/api/doc-intelligence/analyze', {
          method: 'POST',
          body: fd,
          isFormData: true,
        });
      } else {
        res = await apiRequest('/api/doc-intelligence/analyze', {
          method: 'POST',
          body: { file_name: fileName, text: pastedText },
        });
      }
      setFile(null);
      setPastedText('');
      setSelected(res.analysis);
      await loadHistory();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleCompare = async () => {
    if (!compareA || !compareB) return;
    setError('');
    try {
      const data = await apiRequest('/api/doc-intelligence/compare', {
        method: 'POST',
        body: { analysis_id_a: Number(compareA), analysis_id_b: Number(compareB) },
      });
      setComparison(data.comparison);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight">
          <FileSearch className="h-6 w-6 text-brand-600" /> AI Document Intelligence
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Upload PDF, DOCX, or TXT tender documents to extract eligibility, EMD, fees, deadlines, certificates, and compare versions.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700 dark:border-rose-900/50 dark:bg-rose-950/30 dark:text-rose-300">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <form onSubmit={handleAnalyze} className="card space-y-4 p-5">
          <h2 className="text-base font-semibold">Upload or Paste Tender Document</h2>
          <div>
            <label className="mb-1 block text-xs font-medium">Upload PDF / DOCX / TXT</label>
            <input
              type="file"
              accept=".pdf,.docx,.doc,.txt,.csv"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="block w-full text-xs text-slate-600 dark:text-slate-300"
            />
          </div>
          {!file && (
            <>
              <div>
                <label className="mb-1 block text-xs font-medium">Document Reference Name</label>
                <input
                  type="text"
                  value={fileName}
                  onChange={(e) => setFileName(e.target.value)}
                  className="input-field"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Or Paste Tender Document Text</label>
                <textarea
                  rows={5}
                  value={pastedText}
                  onChange={(e) => setPastedText(e.target.value)}
                  placeholder="Paste tender clauses, EMD, eligibility, deadline, and SLA conditions..."
                  className="input-field"
                />
              </div>
            </>
          )}
          <button
            type="submit"
            disabled={submitting || (!file && !pastedText.trim())}
            className="btn-primary"
          >
            <Upload className="h-4 w-4" /> {submitting ? 'Extracting & Analyzing...' : 'Analyze Document'}
          </button>
        </form>

        {/* Compare two analyzed documents */}
        <div className="card space-y-4 p-5">
          <h2 className="flex items-center gap-2 text-base font-semibold">
            <GitCompare className="h-4 w-4 text-brand-600" /> Compare Tender Documents
          </h2>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <select value={compareA} onChange={(e) => setCompareA(e.target.value)} className="input-field">
              <option value="">Select Document A</option>
              {analyses.map((a) => (
                <option key={a.id} value={a.id}>
                  #{a.id} {a.file_name}
                </option>
              ))}
            </select>
            <select value={compareB} onChange={(e) => setCompareB(e.target.value)} className="input-field">
              <option value="">Select Document B</option>
              {analyses.map((a) => (
                <option key={a.id} value={a.id}>
                  #{a.id} {a.file_name}
                </option>
              ))}
            </select>
          </div>
          <button
            type="button"
            onClick={handleCompare}
            disabled={!compareA || !compareB || compareA === compareB}
            className="btn-secondary"
          >
            Compare Selected Documents
          </button>

          {comparison && (
            <div className="space-y-2 rounded-lg bg-slate-50 p-3 text-xs dark:bg-slate-800/60">
              <p className="font-semibold">
                Comparison: {comparison.document_a} vs {comparison.document_b}
              </p>
              {comparison.field_differences.length === 0 ? (
                <p className="text-slate-500">No parameter differences detected.</p>
              ) : (
                comparison.field_differences.map((d, i) => (
                  <div key={i}>
                    <span className="font-semibold">{d.field}:</span>{' '}
                    <span className="text-rose-600">{d.document_a}</span> &rarr;{' '}
                    <span className="text-emerald-600">{d.document_b}</span>
                  </div>
                ))
              )}
              <p className="text-slate-500">
                New lines in Doc B: {comparison.only_in_document_b.length} | Removed from Doc A:{' '}
                {comparison.only_in_document_a.length}
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Selected Analysis Details + History */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <section className="card p-5 lg:col-span-1">
          <h2 className="mb-3 text-base font-semibold">Processing History ({analyses.length})</h2>
          {loading ? (
            <p className="text-xs text-slate-500">Loading...</p>
          ) : analyses.length === 0 ? (
            <p className="text-xs text-slate-500">No analyzed documents yet.</p>
          ) : (
            <ul className="space-y-2">
              {analyses.map((a) => (
                <li
                  key={a.id}
                  onClick={() => setSelected(a)}
                  className={`cursor-pointer rounded-lg border p-3 text-xs transition ${
                    selected?.id === a.id
                      ? 'border-brand-500 bg-brand-50 dark:bg-brand-500/15'
                      : 'border-slate-200 hover:border-slate-300 dark:border-slate-800'
                  }`}
                >
                  <p className="font-semibold">{a.file_name}</p>
                  <p className="mt-1 text-[11px] text-slate-500">{formatDate(a.created_at, true)}</p>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card p-5 lg:col-span-2">
          {selected ? (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="flex items-center gap-2 text-base font-semibold">
                  <Sparkles className="h-4 w-4 text-brand-600" /> {selected.file_name}
                </h2>
                <span className="text-xs text-slate-500">{formatDate(selected.created_at, true)}</span>
              </div>

              <div className="grid grid-cols-2 gap-3 rounded-lg bg-slate-50 p-3 text-xs dark:bg-slate-800/50 sm:grid-cols-4">
                <div>
                  <span className="text-slate-500">EMD Detected</span>
                  <p className="font-semibold">{selected.emd_extracted || 'Missing'}</p>
                </div>
                <div>
                  <span className="text-slate-500">Tender Fee</span>
                  <p className="font-semibold">{selected.tender_fee_extracted || 'Missing'}</p>
                </div>
                <div>
                  <span className="text-slate-500">Deadline</span>
                  <p className="font-semibold">{selected.deadline_extracted || 'Missing'}</p>
                </div>
                <div>
                  <span className="text-slate-500">Certificates</span>
                  <p className="font-semibold">{selected.required_certificates || 'None detected'}</p>
                </div>
              </div>

              <div className="space-y-2 text-sm">
                <div>
                  <h3 className="text-xs font-semibold uppercase text-slate-500">Executive Summary</h3>
                  <p className="mt-1 text-slate-700 dark:text-slate-300">{selected.summary}</p>
                </div>
                {selected.eligibility_conditions && (
                  <div>
                    <h3 className="text-xs font-semibold uppercase text-slate-500">Eligibility Conditions</h3>
                    <p className="mt-1 whitespace-pre-line text-xs text-slate-700 dark:text-slate-300">
                      {selected.eligibility_conditions}
                    </p>
                  </div>
                )}
                {selected.important_clauses && (
                  <div>
                    <h3 className="text-xs font-semibold uppercase text-slate-500">Important Clauses</h3>
                    <p className="mt-1 whitespace-pre-line text-xs text-amber-700 dark:text-amber-300">
                      {selected.important_clauses}
                    </p>
                  </div>
                )}
                <div className="rounded-lg border border-amber-200 bg-amber-50 p-2.5 text-xs text-amber-800 dark:border-amber-900/40 dark:bg-amber-950/20 dark:text-amber-200">
                  <span className="font-semibold">Missing / Review Flag:</span> {selected.missing_info}
                </div>
              </div>
            </div>
          ) : (
            <p className="py-12 text-center text-sm text-slate-500">
              Select a document from history or upload a PDF/DOCX to view extracted intelligence.
            </p>
          )}
        </section>
      </div>
    </div>
  );
}
