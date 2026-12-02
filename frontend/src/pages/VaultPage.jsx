import { useEffect, useState } from 'react';
import { AlertTriangle, Download, Eye, FolderLock, Upload } from 'lucide-react';
import { apiDownload, apiRequest } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { formatDate } from '../utils/formatters';

export default function VaultPage() {
  const { user } = useAuth();
  const [documents, setDocuments] = useState([]);
  const [expiringAlerts, setExpiringAlerts] = useState([]);
  const [categoryFilter, setCategoryFilter] = useState('');
  const [previewDoc, setPreviewDoc] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [file, setFile] = useState(null);
  const [docCategory, setDocCategory] = useState('company_certificate');
  const [expiryDate, setExpiryDate] = useState('');

  const loadVault = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (categoryFilter) params.set('document_category', categoryFilter);
      const data = await apiRequest(`/api/vault/documents?${params.toString()}`);
      setDocuments(data.documents || []);
      setExpiringAlerts(data.expiring_alerts || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadVault();
  }, [categoryFilter]);

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) return;
    setError('');
    try {
      const fd = new FormData();
      fd.append('file', file);
      fd.append('owner_type', user?.role === 'bidder' ? 'company' : 'tender');
      fd.append('document_category', docCategory);
      if (expiryDate) fd.append('expiry_date', new Date(expiryDate).toISOString());
      await apiRequest('/api/vault/documents', { method: 'POST', body: fd, isFormData: true });
      setFile(null);
      setExpiryDate('');
      await loadVault();
    } catch (err) {
      setError(err.message);
    }
  };

  const handlePreview = async (docId) => {
    try {
      const res = await apiRequest(`/api/documents/${docId}/preview`);
      setPreviewDoc(res.document);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight">
          <FolderLock className="h-6 w-6 text-brand-600" /> Document Vault
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Secure storage for PDF, DOCX, and Excel tender documents, GST certificates, and expiry alerts.
        </p>
      </div>

      {expiringAlerts.length > 0 && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-200">
          <div className="flex items-center gap-2 font-semibold">
            <AlertTriangle className="h-4 w-4" /> Document Expiry Alerts ({expiringAlerts.length})
          </div>
          <ul className="mt-1 list-disc pl-5 text-xs">
            {expiringAlerts.map((d) => (
              <li key={d.id}>
                {d.file_name} expires on {formatDate(d.expiry_date)}
              </li>
            ))}
          </ul>
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700 dark:border-rose-900/50 dark:bg-rose-950/30 dark:text-rose-300">
          {error}
        </div>
      )}

      {user?.role !== 'public_viewer' && (
        <form onSubmit={handleUpload} className="card grid grid-cols-1 gap-3 p-5 md:grid-cols-4">
          <input
            type="file"
            required
            accept=".pdf,.doc,.docx,.xls,.xlsx,.csv,.txt"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="text-xs text-slate-600 dark:text-slate-300"
          />
          <select value={docCategory} onChange={(e) => setDocCategory(e.target.value)} className="input-field">
            <option value="company_certificate">Company Certificate</option>
            <option value="gst_document">GST / Tax Document</option>
            <option value="tender_document">Tender Document</option>
            <option value="bid_document">Bid Document</option>
          </select>
          <input
            type="date"
            value={expiryDate}
            onChange={(e) => setExpiryDate(e.target.value)}
            title="Optional expiry date"
            className="input-field"
          />
          <button type="submit" disabled={!file} className="btn-primary">
            <Upload className="h-4 w-4" /> Upload to Vault
          </button>
        </form>
      )}

      <div className="flex items-center gap-3">
        <select
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="input-field max-w-xs"
        >
          <option value="">All Document Categories</option>
          <option value="tender_document">Tender Documents</option>
          <option value="company_certificate">Company Certificates</option>
          <option value="gst_document">GST Documents</option>
          <option value="bid_document">Bid Documents</option>
        </select>
      </div>

      <section className="card overflow-hidden">
        {loading ? (
          <div className="py-10 text-center text-sm text-slate-500">Loading vault...</div>
        ) : documents.length === 0 ? (
          <div className="p-10 text-center text-sm text-slate-500">No documents found in vault.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500 dark:border-slate-800 dark:bg-slate-800/40">
                <tr>
                  <th className="px-4 py-3">File Name</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Version</th>
                  <th className="px-4 py-3">Expiry</th>
                  <th className="px-4 py-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {documents.map((d) => (
                  <tr key={d.id}>
                    <td className="px-4 py-3 font-medium">{d.file_name}</td>
                    <td className="px-4 py-3 text-xs">{d.document_category}</td>
                    <td className="px-4 py-3 text-xs">v{d.version}</td>
                    <td className="px-4 py-3 text-xs">{formatDate(d.expiry_date)}</td>
                    <td className="px-4 py-3">
                      <div className="flex gap-2">
                        <button onClick={() => handlePreview(d.id)} className="btn-secondary py-1 text-xs">
                          <Eye className="h-3.5 w-3.5" /> Preview
                        </button>
                        <button
                          onClick={() => apiDownload(`/api/documents/${d.id}/download`, d.file_name).catch((e) => setError(e.message))}
                          className="btn-secondary py-1 text-xs"
                        >
                          <Download className="h-3.5 w-3.5" /> Download
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {previewDoc && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="card max-h-[80vh] w-full max-w-2xl overflow-y-auto p-6">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-base font-semibold">{previewDoc.file_name}</h3>
              <button onClick={() => setPreviewDoc(null)} className="btn-secondary py-1 text-xs">
                Close
              </button>
            </div>
            <pre className="whitespace-pre-wrap rounded-lg bg-slate-50 p-4 text-xs dark:bg-slate-800">
              {previewDoc.extracted_text || 'No extracted text available for preview.'}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}
