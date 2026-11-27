import type { ReactNode } from 'react';
import { useNavigate } from 'react-router-dom';
import type { LocationItem, Organization } from '../types/reconciliation';
import { Header } from './Header';
import { Sidebar } from './Sidebar';

interface DashboardLayoutProps {
  title: string;
  organizations: Organization[];
  selectedOrgId: string;
  onOrgChange: (orgId: string) => void;
  locations: LocationItem[];
  children: ReactNode;
}

export function DashboardLayout({
  title,
  organizations,
  selectedOrgId,
  onOrgChange,
  locations,
  children,
}: DashboardLayoutProps) {
  const navigate = useNavigate();

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 lg:flex-row">
      <Sidebar selectedOrgId={selectedOrgId} locations={locations} />

      <div className="flex min-w-0 flex-1 flex-col">
        <Header
          title={title}
          organizations={organizations}
          selectedOrgId={selectedOrgId}
          onOrgChange={onOrgChange}
          onNavigateImport={() => navigate('/imports')}
        />
        <main className="flex-1 p-6">
          <div className="mx-auto max-w-[1440px]">{children}</div>
        </main>
      </div>
    </div>
  );
}
