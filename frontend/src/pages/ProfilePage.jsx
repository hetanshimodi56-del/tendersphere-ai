import { useState } from 'react';
import { CheckCircle2, KeyRound, LogOut, UserCircle2 } from 'lucide-react';
import { apiRequest } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { ROLE_LABELS } from '../utils/formatters';

export default function ProfilePage() {
  const { user, refreshUser, logout } = useAuth();
  const [name, setName] = useState(user?.name || '');
  const [phone, setPhone] = useState(user?.phone || '');
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [otpCode, setOtpCode] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const handleSave = async (e) => {
    e.preventDefault();
    setError('');
    setMessage('');
    try {
      await apiRequest('/api/auth/profile', {
        method: 'PUT',
        body: {
          name,
          phone,
          ...(newPassword ? { current_password: currentPassword, new_password: newPassword } : {}),
        },
      });
      setCurrentPassword('');
      setNewPassword('');
      await refreshUser();
      setMessage('User profile updated successfully.');
    } catch (err) {
      setError(err.message);
    }
  };

  const handleRequestOtp = async () => {
    setError('');
    try {
      const res = await apiRequest('/api/auth/request-otp', {
        method: 'POST',
        body: { email: user?.email, purpose: 'email_verify' },
      });
      setMessage(`${res.message}${res.otp_preview ? ` (Demo OTP: ${res.otp_preview})` : ''}`);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleVerifyOtp = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await apiRequest('/api/auth/verify-otp', {
        method: 'POST',
        body: { email: user?.email, otp_code: otpCode },
      });
      setOtpCode('');
      await refreshUser();
      setMessage('Email verified.');
    } catch (err) {
      setError(err.message);
    }
  };

  const handleLogoutAll = async () => {
    await apiRequest('/api/auth/logout', { method: 'POST', body: { logout_all: true } });
    logout();
  };

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight">
          <UserCircle2 className="h-6 w-6 text-brand-600" /> My Profile &amp; Security
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Manage your account details, OTP email verification, password, and active sessions.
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

      <div className="card flex flex-wrap items-center justify-between gap-3 p-5 text-sm">
        <div>
          <p className="font-semibold">{user?.email}</p>
          <p className="text-xs text-slate-500">Role: {ROLE_LABELS[user?.role] || user?.role}</p>
        </div>
        <div className="flex items-center gap-2">
          {user?.email_verified ? (
            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-3 py-1 text-xs font-semibold text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300">
              <CheckCircle2 className="h-3.5 w-3.5" /> Email Verified
            </span>
          ) : (
            <button onClick={handleRequestOtp} className="btn-secondary text-xs">
              Send Verification OTP
            </button>
          )}
        </div>
      </div>

      {!user?.email_verified && (
        <form onSubmit={handleVerifyOtp} className="card flex gap-2 p-4">
          <input
            type="text"
            required
            placeholder="Enter 6-digit email OTP"
            value={otpCode}
            onChange={(e) => setOtpCode(e.target.value)}
            className="input-field"
          />
          <button type="submit" className="btn-primary shrink-0 text-xs">Verify Email</button>
        </form>
      )}

      <form onSubmit={handleSave} className="card space-y-4 p-6">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium">Full Name</label>
            <input type="text" required value={name} onChange={(e) => setName(e.target.value)} className="input-field" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Phone</label>
            <input type="text" value={phone} onChange={(e) => setPhone(e.target.value)} className="input-field" />
          </div>
        </div>

        <div className="border-t border-slate-100 pt-4 dark:border-slate-800">
          <p className="mb-3 flex items-center gap-1.5 text-xs font-semibold uppercase text-slate-500">
            <KeyRound className="h-3.5 w-3.5" /> Change Password (Optional)
          </p>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <input
              type="password"
              placeholder="Current Password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="input-field"
            />
            <input
              type="password"
              minLength={8}
              placeholder="New Password (min 8 chars)"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="input-field"
            />
          </div>
        </div>

        <div className="flex flex-wrap justify-between gap-3 pt-2">
          <button type="button" onClick={handleLogoutAll} className="btn-secondary text-xs text-rose-600">
            <LogOut className="h-4 w-4" /> Revoke All Active Sessions
          </button>
          <button type="submit" className="btn-primary">Save Profile</button>
        </div>
      </form>
    </div>
  );
}
