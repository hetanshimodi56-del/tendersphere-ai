export const ROLE_LABELS = {
  super_admin: 'Super Admin',
  tender_authority: 'Tender Authority',
  bidder: 'Company / Bidder',
  technical_evaluator: 'Technical Evaluator',
  financial_evaluator: 'Financial Evaluator',
  public_viewer: 'Public Viewer',
};

export const INDIAN_STATES = [
  'Andhra Pradesh',
  'Assam',
  'Bihar',
  'Chhattisgarh',
  'Delhi',
  'Goa',
  'Gujarat',
  'Haryana',
  'Himachal Pradesh',
  'Jharkhand',
  'Karnataka',
  'Kerala',
  'Madhya Pradesh',
  'Maharashtra',
  'Odisha',
  'Punjab',
  'Rajasthan',
  'Tamil Nadu',
  'Telangana',
  'Uttar Pradesh',
  'Uttarakhand',
  'West Bengal',
];

export const TENDER_STATUSES = [
  'Draft',
  'Published',
  'Amended',
  'Closed',
  'Under Evaluation',
  'Awarded',
  'Cancelled',
];

export const BID_STATUSES = [
  'Draft',
  'Submitted',
  'Under Review',
  'Shortlisted',
  'Rejected',
  'Withdrawn',
  'Awarded',
];

export const CRM_STATUSES = [
  'New',
  'Contacted',
  'Qualified',
  'Proposal',
  'Converted',
  'Closed',
];

export function formatCurrency(amount) {
  if (amount === null || amount === undefined) return 'Sealed';
  const num = Number(amount || 0);
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(num);
}

export function formatDate(isoString, includeTime = false) {
  if (!isoString) return '—';
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return '—';
  return date.toLocaleString('en-IN', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    ...(includeTime ? { hour: '2-digit', minute: '2-digit' } : {}),
  });
}

export function getStatusBadgeClass(status) {
  const map = {
    Draft: 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300',
    Published: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300',
    Amended: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300',
    Closed: 'bg-slate-200 text-slate-800 dark:bg-slate-700 dark:text-slate-200',
    'Under Evaluation': 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900/40 dark:text-indigo-300',
    'Under Review': 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900/40 dark:text-indigo-300',
    Submitted: 'bg-sky-100 text-sky-800 dark:bg-sky-900/40 dark:text-sky-300',
    Shortlisted: 'bg-cyan-100 text-cyan-800 dark:bg-cyan-900/40 dark:text-cyan-300',
    Awarded: 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-300',
    Verified: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300',
    Paid: 'bg-sky-100 text-sky-800 dark:bg-sky-900/40 dark:text-sky-300',
    Refunded: 'bg-purple-100 text-purple-800 dark:bg-purple-900/40 dark:text-purple-300',
    Withdrawn: 'bg-slate-200 text-slate-700 dark:bg-slate-700 dark:text-slate-300',
    Rejected: 'bg-rose-100 text-rose-800 dark:bg-rose-900/40 dark:text-rose-300',
    Cancelled: 'bg-rose-100 text-rose-800 dark:bg-rose-900/40 dark:text-rose-300',
    Open: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300',
    Resolved: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300',
  };
  return map[status] || 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300';
}
