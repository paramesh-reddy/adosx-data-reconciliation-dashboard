import { Upload } from 'lucide-react';
import type { Organization } from '../types/reconciliation';
import { OrganizationSelector } from './OrganizationSelector';

interface HeaderProps {
  title: string;
  organizations: Organization[];
  selectedOrgId: string;
  onOrgChange: (orgId: string) => void;
  onNavigateImport: () => void;
}

export function Header({
  title,
  organizations,
  selectedOrgId,
  onOrgChange,
  onNavigateImport,
}: HeaderProps) {
  return (
    <header className="flex h-16 items-center justify-between gap-8 border-b border-slate-200 bg-white px-6">
      <div className="min-w-0">
        <h1 className="truncate font-display text-base font-semibold text-slate-900">
          {title}
        </h1>
      </div>

      <div className="flex items-center gap-3 shrink-0">
        <OrganizationSelector
          organizations={organizations}
          selectedOrgId={selectedOrgId}
          onChange={onOrgChange}
        />
        <button
          type="button"
          onClick={onNavigateImport}
          className="inline-flex h-9 items-center gap-2 rounded-lg bg-slate-900 px-4 text-xs font-medium text-white transition-colors hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900 whitespace-nowrap shrink-0"
        >
          <Upload className="h-3.5 w-3.5" aria-hidden="true" />
          Import CSVs
        </button>
      </div>
    </header>
  );
}
