import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import AdminUsersPage from './pages/AdminUsersPage';
import AssistantPage from './pages/AssistantPage';
import BidsPage from './pages/BidsPage';
import CRMPage from './pages/CRMPage';
import CompanyProfilePage from './pages/CompanyProfilePage';
import ComplaintsPage from './pages/ComplaintsPage';
import DashboardPage from './pages/DashboardPage';
import DocIntelligencePage from './pages/DocIntelligencePage';
import FinancePage from './pages/FinancePage';
import LoginPage from './pages/LoginPage';
import NotificationsPage from './pages/NotificationsPage';
import ProfilePage from './pages/ProfilePage';
import PublicPortalPage from './pages/PublicPortalPage';
import ReportsPage from './pages/ReportsPage';
import SystemSettingsPage from './pages/SystemSettingsPage';
import TenderDetailPage from './pages/TenderDetailPage';
import TenderFormPage from './pages/TenderFormPage';
import TendersPage from './pages/TendersPage';
import VaultPage from './pages/VaultPage';

function ProtectedRoute({ children, allowedRoles }) {
  const { user, loading } = useAuth();
  if (loading) {
    return <div className="flex min-h-screen items-center justify-center text-sm text-slate-500">Loading...</div>;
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
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}
