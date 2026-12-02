import { useEffect, useState } from 'react';
import { apiRequest } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { INDIAN_STATES } from '../utils/formatters';

export default function CompanyProfilePage() {
  const { refreshUser } = useAuth();
  const [form, setForm] = useState({
    company_name: '',
    registration_id: '',
    gstin: '',
    pan_number: '',
    contact_email: '',
    phone: '',
    website: '',
    sector: '',
    state: '',
    city: '',
    location: '',
    annual_turnover: '',
    years_experience: '',
    certifications: '',
    msme_registered: false,
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    apiRequest('/api/company/profile')
      .then((data) => {
        if (data.company) {
          const c = data.company;
          setForm({
            company_name: c.company_name || '',
            registration_id: c.registration_id || '',
            gstin: c.gstin || '',
            pan_number: c.pan_number || '',
            contact_email: c.contact_email || '',
            phone: c.phone || '',
            website: c.website || '',
            sector: c.sector || '',
            state: c.state || '',
            city: c.city || '',
            location: c.location || '',
            annual_turnover: c.annual_turnover ?? '',
            years_experience: c.years_experience ?? '',
            certifications: c.certifications || '',
            msme_registered: Boolean(c.msme_registered),
          });
        }
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setMessage('');
    setSaving(true);
    try {
      await apiRequest('/api/company/profile', { method: 'PUT', body: form });
      await refreshUser();
      setMessage('Company profile saved. AI recommendations and eligibility checks will reflect these details.');
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const setField = (key) => (e) => {
    const val = e.target.type === 'checkbox' ? e.target.checked : e.target.value;
    setForm((prev) => ({ ...prev, [key]: val }));
  };

  if (loading) return <div className="py-12 text-center text-sm text-slate-500">Loading company profile...</div>;

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Bidder Company Profile</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Maintain CIN, GSTIN, PAN, MSME status, and eligibility metrics for Indian e-procurement.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700 dark:border-rose-900/50 dark:bg-rose-950/30 dark:text-rose-300">
          {error}
        </div>
      )}
      {message && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-700 dark:border-emerald-900/50 dark:bg-emerald-950/30 dark:text-emerald-300">
          {message}
        </div>
      )}

      <form onSubmit={handleSubmit} className="card space-y-4 p-6">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium">Company Name *</label>
            <input type="text" required value={form.company_name} onChange={setField('company_name')} className="input-field" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">CIN / Registration ID *</label>
            <input type="text" required value={form.registration_id} onChange={setField('registration_id')} className="input-field" />
          </div>
        </div>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-medium">GSTIN</label>
            <input type="text" value={form.gstin} onChange={setField('gstin')} className="input-field" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">PAN Number</label>
            <input type="text" value={form.pan_number} onChange={setField('pan_number')} className="input-field" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Phone</label>
            <input type="text" value={form.phone} onChange={setField('phone')} className="input-field" />
          </div>
        </div>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-medium">Primary Sector</label>
            <input type="text" value={form.sector} onChange={setField('sector')} className="input-field" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">State</label>
            <select value={form.state} onChange={setField('state')} className="input-field">
              <option value="">Select State</option>
              {INDIAN_STATES.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">City</label>
            <input type="text" value={form.city} onChange={setField('city')} className="input-field" />
          </div>
        </div>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium">Annual Turnover (INR)</label>
            <input type="number" min="0" value={form.annual_turnover} onChange={setField('annual_turnover')} className="input-field" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Years of Experience</label>
            <input type="number" min="0" value={form.years_experience} onChange={setField('years_experience')} className="input-field" />
          </div>
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium">Certifications (comma-separated)</label>
          <input type="text" value={form.certifications} onChange={setField('certifications')} className="input-field" />
        </div>
        <label className="inline-flex items-center gap-2 text-xs font-medium">
          <input type="checkbox" checked={form.msme_registered} onChange={setField('msme_registered')} className="rounded border-slate-300" />
          MSME / Udyam Registered Enterprise (Eligible for EMD Exemption where applicable)
        </label>
        <div className="flex justify-end">
          <button type="submit" disabled={saving} className="btn-primary">
            {saving ? 'Saving...' : 'Save Company Profile'}
          </button>
        </div>
      </form>
    </div>
  );
}
