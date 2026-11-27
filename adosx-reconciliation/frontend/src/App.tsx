import { BrowserRouter, Route, Routes, useLocation } from 'react-router-dom';
import { DashboardLayout } from './components/DashboardLayout';
import { useReconciliation } from './hooks/useReconciliation';
import { DashboardPage } from './pages/DashboardPage';
import { ImportsPage } from './pages/ImportsPage';

function AppShell() {
  const location = useLocation();
  const rec = useReconciliation();

  const pageTitle =
    location.pathname === '/imports'
      ? 'CSV Imports & Audit History'
      : `Reconciliation / ${rec.selectedOrgId}`;

  return (
    <DashboardLayout
      title={pageTitle}
      organizations={rec.organizations}
      selectedOrgId={rec.selectedOrgId}
      onOrgChange={rec.setSelectedOrgId}
      locations={rec.locations}
    >
      <Routes>
        <Route
          path="/"
          element={
            <DashboardPage
              selectedOrgId={rec.selectedOrgId}
              summary={rec.summary}
              disagreements={rec.disagreements}
              reasonFilter={rec.reasonFilter}
              onReasonFilterChange={rec.setReasonFilter}
              sortBy={rec.sortBy}
              onSortByChange={rec.setSortBy}
              sortOrder={rec.sortOrder}
              onSortOrderChange={rec.setSortOrder}
              searchTerm={rec.searchTerm}
              onSearchTermChange={rec.setSearchTerm}
              loading={rec.loading}
              error={rec.error}
              onRetry={() => void rec.refreshAll()}
            />
          }
        />
        <Route
          path="/imports"
          element={
            <ImportsPage
              importRuns={rec.importRuns}
              onImportSuccess={rec.refreshAll}
            />
          }
        />
      </Routes>
    </DashboardLayout>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppShell />
    </BrowserRouter>
  );
}
