import { lazy, Suspense } from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import DashboardPage from './pages/DashboardPage';
import UploadPage from './pages/UploadPage';
import RunDetailPage from './pages/RunDetailPage';
import ReportsPage from './pages/ReportsPage';
import HistoryPage from './pages/HistoryPage';
import { RunProvider } from './lib/RunContext';

const ReportReaderPage = lazy(() => import('./pages/ReportReaderPage'));
const AnalyticsPage = lazy(() => import('./pages/AnalyticsPage'));
const AdvisorPage = lazy(() => import('./pages/AdvisorPage'));

function SettingsPlaceholder() {
  return (
    <div className="card" style={{ padding: 'var(--space-8)' }}>
      <h3>Settings</h3>
      <p style={{ color: 'var(--text-secondary)', marginTop: 'var(--space-2)' }}>
        Configuration variables and sync scheduling options are coming in Phase 7.
      </p>
    </div>
  );
}

export default function App() {
  return (
    <RunProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/analytics" element={
              <Suspense fallback={
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '60vh' }}>
                  <div className="spinner spinner-lg" />
                </div>
              }>
                <AnalyticsPage />
              </Suspense>
            } />
            <Route path="/reports" element={<ReportsPage />} />
            <Route
              path="/reports/:id"
              element={
                <Suspense fallback={
                  <div style={{ maxWidth: '800px', margin: '0 auto', padding: 'var(--space-6) var(--space-4)' }}>
                    <div className="spinner spinner-lg" style={{ margin: 'var(--space-12) auto' }} />
                  </div>
                }>
                  <ReportReaderPage />
                </Suspense>
              }
            />
            <Route path="/advisor" element={
              <Suspense fallback={
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '60vh' }}>
                  <div className="spinner spinner-lg" />
                </div>
              }>
                <AdvisorPage />
              </Suspense>
            } />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/sources" element={<UploadPage />} />
            <Route path="/settings" element={<SettingsPlaceholder />} />
            <Route path="/runs/:id" element={<RunDetailPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </RunProvider>
  );
}
