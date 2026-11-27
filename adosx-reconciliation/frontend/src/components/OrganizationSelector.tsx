import { Building2 } from 'lucide-react';
import type { Organization } from '../types/reconciliation';

interface OrganizationSelectorProps {
  organizations: Organization[];
  selectedOrgId: string;
  onChange: (orgId: string) => void;
}

const DEFAULT_ORGS: Organization[] = [
  { id: 1, org_id: 'ORG-A' },
  { id: 2, org_id: 'ORG-B' },
];

export function OrganizationSelector({
  organizations,
  selectedOrgId,
  onChange,
}: OrganizationSelectorProps) {
  const options = organizations.length > 0 ? organizations : DEFAULT_ORGS;

  return (
    <div className="flex items-center gap-2 shrink-0">
      <label
        htmlFor="org-selector"
        className="hidden items-center gap-1.5 text-xs font-medium text-slate-500 sm:inline-flex whitespace-nowrap"
      >
        <Building2 className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
        Tenant
      </label>
      <select
        id="org-selector"
        value={selectedOrgId}
        onChange={(e) => onChange(e.target.value)}
        aria-label="Select organization tenant"
        className="h-9 rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-900 transition-colors hover:border-slate-400 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900"
      >
        {options.map((org) => (
          <option key={org.org_id} value={org.org_id}>
            {org.org_id}
          </option>
        ))}
      </select>
    </div>
  );
}
