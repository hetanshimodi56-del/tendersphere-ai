import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { apiRequest } from '../api/client';
import { INDIAN_STATES, TENDER_STATUSES } from '../utils/formatters';

export default function TenderFormPage() {
  const { id } = useParams();
  const isEdit = Boolean(id);
  const navigate = useNavigate();

  const [departments, setDepartments] = useState([]);
  const [categories, setCategories] = useState([]);
  const [form, setForm] = useState({
    tender_number: '',
    title: '',
    department: 'Ministry of Electronics & IT',
    category: 'IT & Cloud Infrastructure',
    state: 'Maharashtra',
    city: 'Mumbai',
    location: 'Mumbai, Maharashtra',
    description: '',
    eligibility_criteria: '',
    min_turnover: '',
    min_experience_years: '',
    required_certifications: '',
    estimated_value: '',
    emd_amount: '',
    tender_fee: '',
    deadline: '',
    status: 'Published',
    is_public: true,
  });
  const [loading, setLoading] = useState(isEdit);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([apiRequest('/api/departments'), apiRequest('/api/categories')])
      .then(([d, c]) => {
        setDepartments(d.departments || []);
        setCategories(c.categories || []);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!isEdit) return;
    apiRequest(`/api/tenders/${id}`)
      .then((data) => {
        const t = data.tender;
        setForm({
          tender_number: t.tender_number || '',
          title: t.title || '',
          department: t.department || '',
          category: t.category || '',
          state: t.state || '',
          city: t.city || '',
          location: t.location || '',
          description: t.description || '',
          eligibility_criteria: t.eligibility_criteria || '',
          min_turnover: t.min_turnover ?? '',
          min_experience_years: t.min_experience_years ?? '',
          required_certifications: t.required_certifications || '',
          estimated_value: t.estimated_value ?? '',
          emd_amount: t.emd_amount ?? '',
          tender_fee: t.tender_fee ?? '',
          deadline: t.deadline ? t.deadline.slice(0, 16) : '',
          status: t.status || 'Draft',
          is_public: t.is_public ?? true,
        });
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [id, isEdit]);

  const handleChange = (field) => (e) => {
    const val = e.target.type === 'checkbox' ? e.target.checked : e.target.value;
    setForm((prev) => ({ ...prev, [field]: val }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSaving(true);
    try {
      const payload = {
        ...form,
        location: form.location || `${form.city}, ${form.state}`,
        deadline: form.deadline ? new Date(form.deadline).toISOString() : '',
      };
      const data = isEdit
        ? await apiRequest(`/api/tenders/${id}`, { method: 'PUT', body: payload })
        : await apiRequest('/api/tenders', { method: 'POST', body: payload });
      navigate(`/tenders/${data.tender.id}`);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <div className="py-12 text-center text-sm text-slate-500">Loading tender...</div>;

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">
          {isEdit ? 'Edit Tender Notice' : 'Create New Tender'}
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Configure Indian jurisdiction, financial thresholds, fees, and publication settings.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700 dark:border-rose-900/50 dark:bg-rose-950/30 dark:text-rose-300">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="card space-y-4 p-6">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium">Tender Number *</label>
            <input
              type="text"
              required
              disabled={isEdit}
              value={form.tender_number}
              onChange={handleChange('tender_number')}
              placeholder="TS-2026-010"
              className="input-field"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Status *</label>
            <select value={form.status} onChange={handleChange('status')} className="input-field">
              {TENDER_STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium">Tender Title *</label>
          <input type="text" required value={form.title} onChange={handleChange('title')} className="input-field" />
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium">Department *</label>
            <input
              list="dept-list"
              required
              value={form.department}
              onChange={handleChange('department')}
              className="input-field"
            />
            <datalist id="dept-list">
              {departments.map((d) => (
                <option key={d.id} value={d.name} />
              ))}
            </datalist>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Category *</label>
            <input
              list="cat-list"
              required
              value={form.category}
              onChange={handleChange('category')}
              className="input-field"
            />
            <datalist id="cat-list">
              {categories.map((c) => (
                <option key={c.id} value={c.name} />
              ))}
            </datalist>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-medium">State</label>
            <select value={form.state} onChange={handleChange('state')} className="input-field">
              <option value="">Select State</option>
              {INDIAN_STATES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">City</label>
            <input type="text" value={form.city} onChange={handleChange('city')} className="input-field" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Display Location *</label>
            <input type="text" required value={form.location} onChange={handleChange('location')} className="input-field" />
          </div>
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium">Scope &amp; Description *</label>
          <textarea rows={4} required value={form.description} onChange={handleChange('description')} className="input-field" />
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium">Eligibility Criteria</label>
          <textarea rows={2} value={form.eligibility_criteria} onChange={handleChange('eligibility_criteria')} className="input-field" />
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
          <div>
            <label className="mb-1 block text-xs font-medium">Est. Value (INR) *</label>
            <input type="number" min="0" required value={form.estimated_value} onChange={handleChange('estimated_value')} className="input-field" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">EMD Amount (INR) *</label>
            <input type="number" min="0" required value={form.emd_amount} onChange={handleChange('emd_amount')} className="input-field" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Tender Fee (INR)</label>
            <input type="number" min="0" value={form.tender_fee} onChange={handleChange('tender_fee')} className="input-field" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Deadline *</label>
            <input type="datetime-local" required value={form.deadline} onChange={handleChange('deadline')} className="input-field" />
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-medium">Min Turnover (INR)</label>
            <input type="number" min="0" value={form.min_turnover} onChange={handleChange('min_turnover')} className="input-field" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Min Experience (Years)</label>
            <input type="number" min="0" value={form.min_experience_years} onChange={handleChange('min_experience_years')} className="input-field" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Required Certifications</label>
            <input type="text" value={form.required_certifications} onChange={handleChange('required_certifications')} className="input-field" />
          </div>
        </div>

        <label className="inline-flex items-center gap-2 text-xs font-medium">
          <input type="checkbox" checked={form.is_public} onChange={handleChange('is_public')} className="rounded border-slate-300" />
          Visible on Public Viewer Portal when published
        </label>

        <div className="flex justify-end gap-3 pt-2">
          <button type="button" onClick={() => navigate(-1)} className="btn-secondary">
            Cancel
          </button>
          <button type="submit" disabled={saving} className="btn-primary">
            {saving ? 'Saving...' : isEdit ? 'Save Changes' : 'Create Tender'}
          </button>
        </div>
      </form>
    </div>
  );
}
