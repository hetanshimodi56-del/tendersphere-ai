import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Globe, Moon, ShieldCheck, Sun } from 'lucide-react';
import { apiRequest } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';

const DEMO_ACCOUNTS = [
  { label: 'Super Admin', email: 'admin@tendersphere.local', password: 'Admin@12345' },
  { label: 'Tender Authority', email: 'authority@tendersphere.local', password: 'Authority@123' },
  { label: 'Bidder / Company', email: 'bidder@tendersphere.local', password: 'Bidder@12345' },
  { label: 'Tech Evaluator', email: 'tech.eval@tendersphere.local', password: 'Eval@12345' },
  { label: 'Fin Evaluator', email: 'fin.eval@tendersphere.local', password: 'Eval@12345' },
  { label: 'Public Viewer', email: 'viewer@tendersphere.local', password: 'Viewer@12345' },
];

export default function LoginPage() {
  const { login, register } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [mode, setMode] = useState('login'); // login | register | forgot | verify
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [companyName, setCompanyName] = useState('');
  const [registrationId, setRegistrationId] = useState('');
  const [gstin, setGstin] = useState('');
  const [stateName, setStateName] = useState('Maharashtra');
  const [city, setCity] = useState('Mumbai');
  const [role, setRole] = useState('bidder');
  const [otpCode, setOtpCode] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setInfo('');
    setSubmitting(true);
    try {
      if (mode === 'login') {
        await login(email, password);
        navigate('/');
      } else if (mode === 'register') {
        await register({
          name,
          email,
          phone,
          password,
          role,
          company_name: companyName,
          registration_id: registrationId,
          gstin,
          state: stateName,
          city,
        });
        navigate('/');
      } else if (mode === 'forgot') {
        const res = await apiRequest('/api/auth/reset-password', {
          method: 'POST',
          body: { email, otp_code: otpCode, new_password: newPassword },
        });
        setInfo(res.message);
        setMode('login');
      } else if (mode === 'verify') {
        const res = await apiRequest('/api/auth/verify-otp', {
          method: 'POST',
          body: { email, otp_code: otpCode },
        });
        setInfo(res.message);
      }
    } catch (err) {
      setError(err.message || 'Authentication failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleSendOtp = async (purpose) => {
    setError('');
    setInfo('');
    if (!email) {
      setError('Enter your email address first.');
      return;
    }
    try {
      const endpoint = purpose === 'password_reset' ? '/api/auth/forgot-password' : '/api/auth/request-otp';
      const res = await apiRequest(endpoint, { method: 'POST', body: { email, purpose } });
      setInfo(`${res.message}${res.otp_preview ? ` (Demo OTP: ${res.otp_preview})` : ''}`);
    } catch (err) {
      setError(err.message);
    }
  };

  const quickFill = (account) => {
    setMode('login');
    setEmail(account.email);
    setPassword(account.password);
    setError('');
    setInfo('');
  };

  return (
    <div className="flex min-h-screen flex-col justify-center bg-slate-50 px-4 py-10 dark:bg-slate-950 sm:px-6 lg:px-8">
      <div className="fixed right-5 top-5 flex items-center gap-2">
        <Link
          to="/portal"
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 shadow-sm hover:bg-slate-100 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200"
        >
          <Globe className="h-4 w-4 text-brand-600" /> Public Tender Portal
        </Link>
        <button
          onClick={toggleTheme}
          aria-label="Toggle theme"
          className="rounded-lg border border-slate-200 bg-white p-2 text-slate-600 shadow-sm hover:bg-slate-100 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300"
        >
          {theme === 'dark' ? <Sun className="h-5 w-5 text-amber-400" /> : <Moon className="h-5 w-5" />}
        </button>
      </div>

      <div className="mx-auto w-full max-w-md">
        <div className="mb-6 text-center">
          <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-brand-600 text-white shadow">
            <ShieldCheck className="h-7 w-7" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight">TenderSphere AI</h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Enterprise E-Procurement &amp; AI Tender Discovery (India)
          </p>
        </div>

        <div className="card p-6 sm:p-8">
          <div className="mb-5 grid grid-cols-4 gap-1 rounded-lg bg-slate-100 p-1 text-xs dark:bg-slate-800">
            {[
              { id: 'login', label: 'Sign In' },
              { id: 'register', label: 'Register' },
              { id: 'verify', label: 'Verify OTP' },
              { id: 'forgot', label: 'Reset PW' },
            ].map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => {
                  setMode(tab.id);
                  setError('');
                  setInfo('');
                }}
                className={`rounded-md py-1.5 font-medium transition ${
                  mode === tab.id
                    ? 'bg-white text-slate-900 shadow-sm dark:bg-slate-700 dark:text-white'
                    : 'text-slate-500 dark:text-slate-400'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {error && (
            <div className="mb-4 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700 dark:border-rose-900/50 dark:bg-rose-950/40 dark:text-rose-300">
              {error}
            </div>
          )}
          {info && (
            <div className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-700 dark:border-emerald-900/50 dark:bg-emerald-950/40 dark:text-emerald-300">
              {info}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-3.5">
            {mode === 'register' && (
              <>
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-xs font-medium">Full Name *</label>
                    <input type="text" required value={name} onChange={(e) => setName(e.target.value)} className="input-field" />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium">Phone</label>
                    <input type="text" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+91-..." className="input-field" />
                  </div>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium">Account Role</label>
                  <select value={role} onChange={(e) => setRole(e.target.value)} className="input-field">
                    <option value="bidder">Company / Bidder</option>
                    <option value="public_viewer">Public Viewer</option>
                  </select>
                </div>
                {role === 'bidder' && (
                  <>
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                      <div>
                        <label className="mb-1 block text-xs font-medium">Company Name *</label>
                        <input type="text" required value={companyName} onChange={(e) => setCompanyName(e.target.value)} className="input-field" />
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-medium">CIN / Registration ID *</label>
                        <input type="text" required value={registrationId} onChange={(e) => setRegistrationId(e.target.value)} className="input-field" />
                      </div>
                    </div>
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                      <div>
                        <label className="mb-1 block text-xs font-medium">GSTIN</label>
                        <input type="text" value={gstin} onChange={(e) => setGstin(e.target.value)} className="input-field" />
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-medium">State</label>
                        <input type="text" value={stateName} onChange={(e) => setStateName(e.target.value)} className="input-field" />
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-medium">City</label>
                        <input type="text" value={city} onChange={(e) => setCity(e.target.value)} className="input-field" />
                      </div>
                    </div>
                  </>
                )}
              </>
            )}

            <div>
              <label className="mb-1 block text-xs font-medium">Email Address *</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@tendersphere.local"
                className="input-field"
              />
            </div>

            {(mode === 'login' || mode === 'register') && (
              <div>
                <label className="mb-1 block text-xs font-medium">Password *</label>
                <input
                  type="password"
                  required
                  minLength={8}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter password"
                  className="input-field"
                />
              </div>
            )}

            {(mode === 'verify' || mode === 'forgot') && (
              <>
                <div className="flex items-end gap-2">
                  <div className="flex-1">
                    <label className="mb-1 block text-xs font-medium">6-Digit OTP Code *</label>
                    <input
                      type="text"
                      required
                      value={otpCode}
                      onChange={(e) => setOtpCode(e.target.value)}
                      placeholder="123456"
                      className="input-field"
                    />
                  </div>
                  <button
                    type="button"
                    onClick={() => handleSendOtp(mode === 'forgot' ? 'password_reset' : 'email_verify')}
                    className="btn-secondary shrink-0"
                  >
                    Send OTP
                  </button>
                </div>
                {mode === 'forgot' && (
                  <div>
                    <label className="mb-1 block text-xs font-medium">New Password *</label>
                    <input
                      type="password"
                      required
                      minLength={8}
                      value={newPassword}
                      onChange={(e) => setNewPassword(e.target.value)}
                      placeholder="Minimum 8 characters"
                      className="input-field"
                    />
                  </div>
                )}
              </>
            )}

            <button type="submit" disabled={submitting} className="btn-primary w-full py-2.5">
              {submitting
                ? 'Please wait...'
                : mode === 'login'
                ? 'Sign In'
                : mode === 'register'
                ? 'Register Company / Account'
                : mode === 'verify'
                ? 'Verify Email OTP'
                : 'Reset Password'}
            </button>
          </form>

          {mode === 'login' && (
            <div className="mt-5 border-t border-slate-200 pt-4 dark:border-slate-800">
              <p className="mb-2 text-xs font-medium text-slate-500 dark:text-slate-400">
                Demo Role Accounts (click to fill):
              </p>
              <div className="grid grid-cols-2 gap-2">
                {DEMO_ACCOUNTS.map((acc) => (
                  <button
                    key={acc.email}
                    type="button"
                    onClick={() => quickFill(acc)}
                    className="rounded-lg border border-slate-200 px-2.5 py-1.5 text-left text-xs transition hover:border-brand-500 hover:bg-brand-50 dark:border-slate-700 dark:hover:bg-slate-800"
                  >
                    <span className="block font-semibold">{acc.label}</span>
                    <span className="block truncate text-[10px] text-slate-500">{acc.email}</span>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
