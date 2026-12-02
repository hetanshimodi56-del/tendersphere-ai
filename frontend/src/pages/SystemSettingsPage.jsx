import { useEffect, useState } from 'react';
import { Activity, DatabaseBackup, Save, Settings } from 'lucide-react';
import { apiDownload, apiRequest } from '../api/client';

export default function SystemSettingsPage() {
  const [settings, setSettings] = useState([]);
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([apiRequest('/api/settings'), apiRequest('/api/health')])
      .then(([sData, hData]) => {
        setSettings(sData.settings || []);
        setHealth(hData);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const updateValue = (key, val) => {
    setSettings((prev) => prev.map((s) => (s.key === key ? { ...s, value: val } : s)));
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    setFeedback('');
    try {
      const res = await apiRequest('/api/settings', {
        method: 'PUT',
        body: { settings: settings.map((s) => ({ key: s.key, value: s.value, category: s.category })) },
      });
      setSettings(res.settings || []);
      setFeedback('System settings saved securely.');
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <div className="py-12 text-center text-sm text-slate-500">Loading settings...</div>;

  const grouped = settings.reduce((acc, s) => {
    acc[s.category] = acc[s.category] || [];
    acc[s.category].push(s);
    return acc;
  }, {});

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight">
            <Settings className="h-6 w-6 text-brand-600" /> System Settings &amp; Administration
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Configure platform, SMTP email, AI APIs, payment gateway, system health, and backups.
          </p>
        </div>
        <button
          onClick={() => apiDownload('/api/admin/backup', 'tendersphere_backup.json').catch((e) => setError(e.message))}
          className="btn-secondary"
        >
          <DatabaseBackup className="h-4 w-4 text-brand-600" /> Export JSON Backup
        </button>
      </div>

      {health && (
        <div className="card flex flex-wrap items-center justify-between gap-4 p-4 text-sm">
          <div className="flex items-center gap-2">
            <Activity className="h-5 w-5 text-emerald-600" />
            <span className="font-semibold">System Health: {health.status.toUpperCase()}</span>
            <span className="text-xs text-slate-500">({health.service})</span>
          </div>
          <span className="rounded-full bg-emerald-100 px-3 py-1 text-xs font-semibold text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300">
            Database: {health.database}
          </span>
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

      <form onSubmit={handleSave} className="space-y-6">
        {Object.entries(grouped).map(([cat, items]) => (
          <section key={cat} className="card p-5">
            <h2 className="mb-4 text-sm font-bold uppercase tracking-wider text-brand-600">{cat} Settings</h2>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {items.map((item) => (
                <div key={item.key}>
                  <label className="mb-1 block text-xs font-medium">{item.key}</label>
                  <input
                    type={item.is_secret ? 'password' : 'text'}
                    value={item.value || ''}
                    onChange={(e) => updateValue(item.key, e.target.value)}
                    placeholder={item.description || ''}
                    className="input-field"
                  />
                  {item.description && (
                    <span className="mt-1 block text-[11px] text-slate-400">{item.description}</span>
                  )}
                </div>
              ))}
            </div>
          </section>
        ))}

        <div className="flex justify-end">
          <button type="submit" disabled={saving} className="btn-primary">
            <Save className="h-4 w-4" /> {saving ? 'Saving...' : 'Save All Settings'}
          </button>
        </div>
      </form>
    </div>
  );
}
