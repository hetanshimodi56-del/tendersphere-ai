import { lazy, Suspense } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import LoginPage from './pages/LoginPage';

const AdminUsersPage = lazy(() => import('./pages/AdminUsersPage'));
const AssistantPage = lazy(() => import('./pages/AssistantPage'));
const BidsPage = lazy(() => import('./pages/BidsPage'));
const CRMPage = lazy(() => import('./pages/CRMPage'));
const CompanyProfilePage = lazy(() => import('./pages/CompanyProfilePage'));
const ComplaintsPage = lazy(() => import('./pages/ComplaintsPage'));
const DashboardPage = lazy(() => import('./pages/DashboardPage'));
const DocIntelligencePage = lazy(() => import('./pages/DocIntelligencePage'));
const FinancePage = lazy(() => import('./pages/FinancePage'));
const NotificationsPage = lazy(() => import('./pages/NotificationsPage'));
const ProfilePage = lazy(() => import('./pages/ProfilePage'));
const PublicPortalPage = lazy(() => import('./pages/PublicPortalPage'));
const ReportsPage = lazy(() => import('./pages/ReportsPage'));
const SystemSettingsPage = lazy(() => import('./pages/SystemSettingsPage'));
const TenderDetailPage = lazy(() => import('./pages/TenderDetailPage'));
const TenderFormPage = lazy(() => import('./pages/TenderFormPage'));
const TendersPage = lazy(() => import('./pages/TendersPage'));
const VaultPage = lazy(() => import('./pages/VaultPage'));

function PageLoader() {
  return (
    <div className="flex min-h-[50vh] items-center justify-center text-sm text-slate-500">
      Loading workspace...
    </div>
  );
}

function ProtectedRoute({ children, allowedRoles }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-2 text-sm text-slate-500">
        <div className="h-6 w-6 animate-spin rounded-full border-2 border-brand-600 border-t-transparent" />
        <span>Connecting to TenderSphere AI...</span>
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to="/" replace />;
  }
  return children;
}

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Suspense fallback={<PageLoader />}>
            <Routes>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/portal" element={<PublicPortalPage />} />
              <Route
                path="/"
                element={
                  <ProtectedRoute>
                    <Layout />
                  </ProtectedRoute>
                }
              >
                <Route index element={<DashboardPage />} />
                <Route path="tenders" element={<TendersPage />} />
                <Route
                  path="tenders/new"
                  element={
                    <ProtectedRoute allowedRoles={['super_admin', 'tender_authority']}>
                      <TenderFormPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="tenders/:id/edit"
                  element={
                    <ProtectedRoute allowedRoles={['super_admin', 'tender_authority']}>
                      <TenderFormPage />
                    </ProtectedRoute>
                  }
                />
                <Route path="tenders/:id" element={<TenderDetailPage />} />
                <Route path="assistant" element={<AssistantPage />} />
                <Route
                  path="doc-intelligence"
                  element={
                    <ProtectedRoute
                      allowedRoles={[
                        'super_admin',
                        'tender_authority',
                        'bidder',
                        'technical_evaluator',
                        'financial_evaluator',
                      ]}
                    >
                      <DocIntelligencePage />
                    </ProtectedRoute>
                  }
                />
                <Route path="vault" element={<VaultPage />} />
                <Route
                  path="bids"
                  element={
                    <ProtectedRoute
                      allowedRoles={[
                        'super_admin',
                        'tender_authority',
                        'bidder',
                        'technical_evaluator',
                        'financial_evaluator',
                      ]}
                    >
                      <BidsPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="finance"
                  element={
                    <ProtectedRoute
                      allowedRoles={[
                        'super_admin',
                        'tender_authority',
                        'bidder',
                        'technical_evaluator',
                        'financial_evaluator',
                      ]}
                    >
                      <FinancePage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="crm"
                  element={
                    <ProtectedRoute allowedRoles={['super_admin', 'tender_authority']}>
                      <CRMPage />
                    </ProtectedRoute>
                  }
                />
                <Route path="notifications" element={<NotificationsPage />} />
                <Route
                  path="company-profile"
                  element={
                    <ProtectedRoute allowedRoles={['bidder']}>
                      <CompanyProfilePage />
                    </ProtectedRoute>
                  }
                />
                <Route path="complaints" element={<ComplaintsPage />} />
                <Route
                  path="reports"
                  element={
                    <ProtectedRoute
                      allowedRoles={[
                        'super_admin',
                        'tender_authority',
                        'technical_evaluator',
                        'financial_evaluator',
                      ]}
                    >
                      <ReportsPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="admin/users"
                  element={
                    <ProtectedRoute allowedRoles={['super_admin']}>
                      <AdminUsersPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="admin/settings"
                  element={
                    <ProtectedRoute allowedRoles={['super_admin']}>
                      <SystemSettingsPage />
                    </ProtectedRoute>
                  }
                />
                <Route path="profile" element={<ProfilePage />} />
              </Route>
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Suspense>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}
