import { useEffect, useState } from 'react';
import { Briefcase, MessageSquarePlus, Plus } from 'lucide-react';
import { apiRequest } from '../api/client';
import StatusBadge from '../components/StatusBadge';
import { CRM_STATUSES, formatDate } from '../utils/formatters';

export default function CRMPage() {
  const [leads, setLeads] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [companyName, setCompanyName] = useState('');
  const [contactPerson, setContactPerson] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [subject, setSubject] = useState('');

  const [commChannel, setCommChannel] = useState('Email');
  const [commSummary, setCommSummary] = useState('');

  const loadLeads = async () => {
    setLoading(true);
    try {
      const data = await apiRequest('/api/crm/leads');
      const list = data.leads || [];
      setLeads(list);
      if (selected) {
        const refreshed = list.find((l) => l.id === selected.id);
        if (refreshed) setSelected(refreshed);
      } else if (list.length > 0) {
        setSelected(list[0]);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadLeads();
  }, []);

  const handleCreateLead = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const res = await apiRequest('/api/crm/leads', {
        method: 'POST',
        body: {
          company_name: companyName,
          contact_person: contactPerson,
          email,
          phone,
          enquiry_subject: subject,
        },
      });
      setCompanyName('');
      setContactPerson('');
      setEmail('');
      setPhone('');
      setSubject('');
      setSelected(res.lead);
      await loadLeads();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleStatusChange = async (leadId, status) => {
    try {
      await apiRequest(`/api/crm/leads/${leadId}`, { method: 'PUT', body: { status } });
      await loadLeads();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleAddComm = async (e) => {
    e.preventDefault();
    if (!selected) return;
    try {
      await apiRequest(`/api/crm/leads/${selected.id}/communications`, {
        method: 'POST',
        body: { channel: commChannel, summary: commSummary },
      });
      setCommSummary('');
      await loadLeads();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight">
          <Briefcase className="h-6 w-6 text-brand-600" /> CRM &amp; Company Relationship Management
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Track company enquiries, bidder leads, follow-ups, and customer communication logs.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700 dark:border-rose-900/50 dark:bg-rose-950/30 dark:text-rose-300">
          {error}
        </div>
      )}

      <form onSubmit={handleCreateLead} className="card grid grid-cols-1 gap-3 p-5 md:grid-cols-6">
        <input type="text" required placeholder="Company Name *" value={companyName} onChange={(e) => setCompanyName(e.target.value)} className="input-field" />
        <input type="text" required placeholder="Contact Person *" value={contactPerson} onChange={(e) => setContactPerson(e.target.value)} className="input-field" />
        <input type="email" required placeholder="Email *" value={email} onChange={(e) => setEmail(e.target.value)} className="input-field" />
        <input type="text" placeholder="Phone" value={phone} onChange={(e) => setPhone(e.target.value)} className="input-field" />
        <input type="text" required placeholder="Enquiry Subject *" value={subject} onChange={(e) => setSubject(e.target.value)} className="input-field" />
        <button type="submit" className="btn-primary">
          <Plus className="h-4 w-4" /> Add Lead
        </button>
      </form>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <section className="card p-4 lg:col-span-1">
          <h2 className="mb-3 text-base font-semibold">Enquiries &amp; Leads ({leads.length})</h2>
          {loading ? (
            <p className="text-xs text-slate-500">Loading leads...</p>
          ) : (
            <ul className="space-y-2">
              {leads.map((l) => (
                <li
                  key={l.id}
                  onClick={() => setSelected(l)}
                  className={`cursor-pointer rounded-lg border p-3 text-xs transition ${
                    selected?.id === l.id
                      ? 'border-brand-500 bg-brand-50 dark:bg-brand-500/15'
                      : 'border-slate-200 dark:border-slate-800'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold">{l.company_name}</span>
                    <StatusBadge status={l.status} />
                  </div>
                  <p className="mt-1 text-slate-600 dark:text-slate-300">{l.enquiry_subject}</p>
                  <p className="mt-1 text-[11px] text-slate-400">
                    {l.contact_person} &bull; {l.communication_count} note(s)
                  </p>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card p-5 lg:col-span-2">
          {selected ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4 dark:border-slate-800">
                <div>
                  <h2 className="text-lg font-bold">{selected.company_name}</h2>
                  <p className="text-xs text-slate-500">
                    {selected.contact_person} &bull; {selected.email} {selected.phone ? `• ${selected.phone}` : ''}
                  </p>
                  <p className="mt-1 text-sm">{selected.enquiry_subject}</p>
                </div>
                <select
                  value={selected.status}
                  onChange={(e) => handleStatusChange(selected.id, e.target.value)}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium dark:border-slate-700 dark:bg-slate-800"
                >
                  {CRM_STATUSES.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </div>

              <form onSubmit={handleAddComm} className="flex flex-col gap-2 sm:flex-row">
                <select value={commChannel} onChange={(e) => setCommChannel(e.target.value)} className="input-field sm:w-36">
                  <option value="Email">Email</option>
                  <option value="Phone">Phone</option>
                  <option value="Meeting">Meeting</option>
                  <option value="Portal">Portal</option>
                </select>
                <input
                  type="text"
                  required
                  value={commSummary}
                  onChange={(e) => setCommSummary(e.target.value)}
                  placeholder="Log follow-up or communication notes..."
                  className="input-field flex-1"
                />
                <button type="submit" className="btn-primary shrink-0 text-xs">
                  <MessageSquarePlus className="h-4 w-4" /> Log
                </button>
              </form>

              <div className="space-y-2">
                <h3 className="text-xs font-semibold uppercase text-slate-500">Communication History</h3>
                {selected.communications?.length ? (
                  selected.communications.map((c) => (
                    <div key={c.id} className="rounded-lg bg-slate-50 p-3 text-xs dark:bg-slate-800/60">
                      <div className="flex justify-between font-medium">
                        <span>{c.channel} — {c.user_name}</span>
                        <span className="text-slate-400">{formatDate(c.created_at, true)}</span>
                      </div>
                      <p className="mt-1 text-slate-700 dark:text-slate-300">{c.summary}</p>
                    </div>
                  ))
                ) : (
                  <p className="text-xs text-slate-500">No communications logged yet.</p>
                )}
              </div>
            </div>
          ) : (
            <p className="py-12 text-center text-sm text-slate-500">Select a lead to view details.</p>
          )}
        </section>
      </div>
    </div>
  );
}
