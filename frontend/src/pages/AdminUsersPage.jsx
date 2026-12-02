import { useEffect, useState } from 'react';
import { UserPlus } from 'lucide-react';
import { apiRequest } from '../api/client';
import { formatDate, ROLE_LABELS } from '../utils/formatters';

export default function AdminUsersPage() {
  const [tab, setTab] = useState('users'); // users | rbac | catalogs | audit
  const [users, setUsers] = useState([]);
  const [roles, setRoles] = useState([]);
  const [permissions, setPermissions] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [categories, setCategories] = useState([]);
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('tender_authority');

  const [deptName, setDeptName] = useState('');
  const [deptCode, setDeptCode] = useState('');
  const [catName, setCatName] = useState('');
  const [catCode, setCatCode] = useState('');

  const loadData = async () => {
    setLoading(true);
    try {
      const [userData, roleData, deptData, catData, logData] = await Promise.all([
        apiRequest('/api/users'),
        apiRequest('/api/roles'),
        apiRequest('/api/departments'),
        apiRequest('/api/categories'),
        apiRequest('/api/audit-logs?per_page=30'),
      ]);
      setUsers(userData.users || []);
      setRoles(roleData.roles || []);
      setPermissions(roleData.permissions || []);
      setDepartments(deptData.departments || []);
      setCategories(catData.categories || []);
      setLogs(logData.audit_logs || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreateUser = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await apiRequest('/api/users', { method: 'POST', body: { name, email, password, role } });
      setName('');
      setEmail('');
      setPassword('');
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const toggleActive = async (u) => {
    try {
      await apiRequest(`/api/users/${u.id}`, { method: 'PUT', body: { is_active: !u.is_active } });
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const changeRole = async (u, newRole) => {
    try {
      await apiRequest(`/api/users/${u.id}`, { method: 'PUT', body: { role: newRole } });
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const toggleRolePermission = async (roleObj, permCode) => {
    const has = roleObj.permissions.includes(permCode);
    const updated = has
      ? roleObj.permissions.filter((p) => p !== permCode)
      : [...roleObj.permissions, permCode];
    try {
      await apiRequest(`/api/roles/${roleObj.id}/permissions`, {
        method: 'PUT',
        body: { permissions: updated },
      });
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCreateDept = async (e) => {
    e.preventDefault();
    try {
      await apiRequest('/api/departments', { method: 'POST', body: { name: deptName, code: deptCode } });
      setDeptName('');
      setDeptCode('');
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCreateCat = async (e) => {
    e.preventDefault();
    try {
      await apiRequest('/api/categories', { method: 'POST', body: { name: catName, code: catCode } });
      setCatName('');
      setCatCode('');
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  if (loading) return <div className="py-12 text-center text-sm text-slate-500">Loading administration panel...</div>;

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Super Admin &amp; RBAC Control</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Administer users, role permission matrix, departments, categories, and security audit logs.
          </p>
        </div>
        <div className="flex flex-wrap gap-1 rounded-lg bg-slate-200/70 p-1 text-xs dark:bg-slate-800">
          {[
            { id: 'users', label: 'Users' },
            { id: 'rbac', label: 'Roles & Permissions' },
            { id: 'catalogs', label: 'Departments & Categories' },
            { id: 'audit', label: 'Audit Logs' },
          ].map((t) => (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={`rounded-md px-3 py-1.5 font-medium transition ${
                tab === t.id ? 'bg-white shadow-sm dark:bg-slate-700' : 'text-slate-600 dark:text-slate-300'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700 dark:border-rose-900/50 dark:bg-rose-950/30 dark:text-rose-300">
          {error}
        </div>
      )}

      {tab === 'users' && (
        <>
          <form onSubmit={handleCreateUser} className="card grid grid-cols-1 gap-3 p-5 md:grid-cols-5">
            <input type="text" required placeholder="Full Name" value={name} onChange={(e) => setName(e.target.value)} className="input-field" />
            <input type="email" required placeholder="Email Address" value={email} onChange={(e) => setEmail(e.target.value)} className="input-field" />
            <input type="password" required minLength={8} placeholder="Password (min 8)" value={password} onChange={(e) => setPassword(e.target.value)} className="input-field" />
            <select value={role} onChange={(e) => setRole(e.target.value)} className="input-field">
              {Object.entries(ROLE_LABELS).map(([key, label]) => (
                <option key={key} value={key}>{label}</option>
              ))}
            </select>
            <button type="submit" className="btn-primary">
              <UserPlus className="h-4 w-4" /> Add User
            </button>
          </form>

          <section className="card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500 dark:border-slate-800 dark:bg-slate-800/40">
                  <tr>
                    <th className="px-4 py-3">Name</th>
                    <th className="px-4 py-3">Email</th>
                    <th className="px-4 py-3">Role</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td className="px-4 py-3 font-medium">{u.name}</td>
                      <td className="px-4 py-3 text-slate-500">{u.email}</td>
                      <td className="px-4 py-3">
                        <select
                          value={u.role}
                          onChange={(e) => changeRole(u, e.target.value)}
                          className="rounded border border-slate-300 bg-white px-2 py-1 text-xs dark:border-slate-700 dark:bg-slate-800"
                        >
                          {Object.entries(ROLE_LABELS).map(([k, l]) => (
                            <option key={k} value={k}>{l}</option>
                          ))}
                        </select>
                      </td>
                      <td className="px-4 py-3">
                        <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${u.is_active ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300' : 'bg-rose-100 text-rose-800 dark:bg-rose-900/40 dark:text-rose-300'}`}>
                          {u.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <button onClick={() => toggleActive(u)} className="btn-secondary py-1 text-xs">
                          {u.is_active ? 'Deactivate' : 'Activate'}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}

      {tab === 'rbac' && (
        <section className="card overflow-x-auto p-5">
          <h2 className="mb-4 text-base font-semibold">Role Permission Matrix</h2>
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 uppercase text-slate-500 dark:border-slate-800">
              <tr>
                <th className="pb-2 pr-4">Permission</th>
                {roles.map((r) => (
                  <th key={r.id} className="pb-2 px-2 text-center">{r.display_name}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {permissions.map((p) => (
                <tr key={p.id}>
                  <td className="py-2.5 pr-4">
                    <span className="font-semibold">{p.code}</span>
                    <span className="block text-[11px] text-slate-400">{p.description}</span>
                  </td>
                  {roles.map((r) => (
                    <td key={`${r.id}-${p.id}`} className="py-2.5 px-2 text-center">
                      <input
                        type="checkbox"
                        checked={r.permissions.includes(p.code)}
                        onChange={() => toggleRolePermission(r, p.code)}
                        className="h-4 w-4 rounded border-slate-300"
                      />
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}

      {tab === 'catalogs' && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <section className="card space-y-4 p-5">
            <h2 className="text-base font-semibold">Departments ({departments.length})</h2>
            <form onSubmit={handleCreateDept} className="flex gap-2">
              <input type="text" required placeholder="Department Name" value={deptName} onChange={(e) => setDeptName(e.target.value)} className="input-field" />
              <input type="text" required placeholder="Code" value={deptCode} onChange={(e) => setDeptCode(e.target.value)} className="input-field w-28" />
              <button type="submit" className="btn-primary text-xs">Add</button>
            </form>
            <ul className="divide-y divide-slate-100 text-xs dark:divide-slate-800">
              {departments.map((d) => (
                <li key={d.id} className="flex justify-between py-2">
                  <span className="font-medium">{d.name}</span>
                  <span className="text-slate-500">{d.code}</span>
                </li>
              ))}
            </ul>
          </section>

          <section className="card space-y-4 p-5">
            <h2 className="text-base font-semibold">Tender Categories ({categories.length})</h2>
            <form onSubmit={handleCreateCat} className="flex gap-2">
              <input type="text" required placeholder="Category Name" value={catName} onChange={(e) => setCatName(e.target.value)} className="input-field" />
              <input type="text" required placeholder="Code" value={catCode} onChange={(e) => setCatCode(e.target.value)} className="input-field w-28" />
              <button type="submit" className="btn-primary text-xs">Add</button>
            </form>
            <ul className="divide-y divide-slate-100 text-xs dark:divide-slate-800">
              {categories.map((c) => (
                <li key={c.id} className="flex justify-between py-2">
                  <span className="font-medium">{c.name}</span>
                  <span className="text-slate-500">{c.code}</span>
                </li>
              ))}
            </ul>
          </section>
        </div>
      )}

      {tab === 'audit' && (
        <section className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 uppercase text-slate-500 dark:border-slate-800 dark:bg-slate-800/40">
                <tr>
                  <th className="px-4 py-2.5">Timestamp</th>
                  <th className="px-4 py-2.5">Actor</th>
                  <th className="px-4 py-2.5">Action</th>
                  <th className="px-4 py-2.5">IP</th>
                  <th className="px-4 py-2.5">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {logs.map((l) => (
                  <tr key={l.id}>
                    <td className="px-4 py-2.5 whitespace-nowrap text-slate-500">{formatDate(l.created_at, true)}</td>
                    <td className="px-4 py-2.5 font-medium">{l.user_name}</td>
                    <td className="px-4 py-2.5 font-semibold text-brand-600">{l.action}</td>
                    <td className="px-4 py-2.5 text-slate-400">{l.ip_address || '—'}</td>
                    <td className="px-4 py-2.5">{l.details}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
