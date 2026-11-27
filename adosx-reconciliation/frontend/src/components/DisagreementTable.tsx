import { AlertCircle, CheckCircle2, Eye, Upload } from 'lucide-react';
import type { DisagreementItem } from '../types/reconciliation';
import { formatRawOrDash, REASON_META } from '../utils/formatters';

interface DisagreementTableProps {
  items: DisagreementItem[];
  hasData: boolean;
  hasActiveFilters: boolean;
  selectedOrgId: string;
  onSelectItem: (item: DisagreementItem) => void;
  onOpenImport: () => void;
  onClearFilters: () => void;
}

export function DisagreementTable({
  items,
  hasData,
  hasActiveFilters,
  selectedOrgId,
  onSelectItem,
  onOpenImport,
  onClearFilters,
}: DisagreementTableProps) {
  if (!hasData) {
    return (
      <div className="rounded-lg border border-slate-200 bg-white px-6 py-14 text-center">
        <Upload className="mx-auto h-8 w-8 text-slate-400" aria-hidden="true" />
        <h3 className="mt-4 text-base font-semibold text-slate-900">
          No CSV datasets imported yet
        </h3>
        <p className="mx-auto mt-2 max-w-md text-sm text-slate-600">
          Upload <span className="font-mono-tabular text-slate-800">locations.csv</span>,{' '}
          <span className="font-mono-tabular text-slate-800">system_a.csv</span>, and{' '}
          <span className="font-mono-tabular text-slate-800">system_b.csv</span> to run
          tenant-isolated reconciliation and inspect disagreements.
        </p>
        <div className="mt-6">
          <button
            type="button"
            onClick={onOpenImport}
            className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-xs font-medium text-white transition-colors hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900 whitespace-nowrap"
          >
            <Upload className="h-3.5 w-3.5" aria-hidden="true" />
            Import CSV Files
          </button>
        </div>
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <div className="rounded-lg border border-slate-200 bg-white px-6 py-12 text-center">
        <CheckCircle2 className="mx-auto h-8 w-8 text-emerald-600" aria-hidden="true" />
        <h3 className="mt-3 text-base font-semibold text-slate-900">
          {hasActiveFilters
            ? 'No disagreements match your current filters'
            : `All records reconciled for ${selectedOrgId}`}
        </h3>
        <p className="mx-auto mt-1.5 max-w-md text-sm text-slate-600">
          {hasActiveFilters
            ? 'Adjust your reason filter or search query to view other disagreements.'
            : 'Every System A record and System B entry within this organization matches cleanly.'}
        </p>
        {hasActiveFilters && (
          <div className="mt-5">
            <button
              type="button"
              onClick={onClearFilters}
              className="inline-flex items-center rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 whitespace-nowrap"
            >
              Reset Filters
            </button>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-lg border border-slate-200 bg-white">
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
          <thead className="bg-slate-50 text-xs font-medium text-slate-500">
            <tr>
              <th scope="col" className="px-4 py-3 whitespace-nowrap">
                Record ID
              </th>
              <th scope="col" className="px-4 py-3 whitespace-nowrap">
                Disagreement Reason
              </th>
              <th scope="col" className="px-4 py-3 text-right whitespace-nowrap">
                System A Value
              </th>
              <th scope="col" className="px-4 py-3 text-right whitespace-nowrap">
                System B Value
              </th>
              <th scope="col" className="px-4 py-3 whitespace-nowrap">
                Location
              </th>
              <th scope="col" className="px-4 py-3 whitespace-nowrap">
                Organization
              </th>
              <th scope="col" className="px-4 py-3 text-right whitespace-nowrap">
                Details
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 bg-white">
            {items.map((item) => {
              const meta = REASON_META[item.reason];
              return (
                <tr
                  key={item.disagreement_id}
                  className="transition-colors hover:bg-slate-50/80"
                >
                  <td className="px-4 py-2.5 align-middle">
                    <div className="font-mono-tabular text-xs font-medium text-slate-900">
                      {item.record_id}
                    </div>
                    {item.normalized_ref && item.normalized_ref !== item.record_id && (
                      <div className="font-mono-tabular text-[11px] text-slate-500">
                        Norm: {item.normalized_ref}
                      </div>
                    )}
                  </td>
                  <td className="px-4 py-2.5 align-middle">
                    <div className="flex items-center gap-1.5">
                      <AlertCircle
                        className={`h-3.5 w-3.5 shrink-0 ${meta.textColor}`}
                        aria-hidden="true"
                      />
                      <span className={`text-xs font-semibold ${meta.textColor} whitespace-nowrap`}>
                        {meta.label}
                      </span>
                    </div>
                    {item.secondary_reasons.length > 0 && (
                      <div className="mt-0.5 text-[11px] text-slate-500">
                        Also: {item.secondary_reasons.join(', ')}
                      </div>
                    )}
                  </td>
                  <td className="px-4 py-2.5 text-right align-middle font-mono-tabular text-xs text-slate-800 whitespace-nowrap">
                    {formatRawOrDash(item.system_a_value_raw)}
                  </td>
                  <td className="px-4 py-2.5 text-right align-middle font-mono-tabular text-xs text-slate-800">
                    <div className="max-w-[220px] truncate ml-auto" title={item.system_b_value_raw || ''}>
                      {formatRawOrDash(item.system_b_value_raw)}
                    </div>
                  </td>
                  <td className="px-4 py-2.5 align-middle text-xs text-slate-700 whitespace-nowrap">
                    <span>{item.location_name || item.location_id || '—'}</span>
                    {item.location_id && item.location_name && item.location_name !== item.location_id && (
                      <span className="ml-1.5 font-mono-tabular text-[11px] text-slate-400">
                        · {item.location_id}
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-2.5 align-middle font-mono-tabular text-xs text-slate-600 whitespace-nowrap">
                    {item.org_id}
                  </td>
                  <td className="px-4 py-2.5 text-right align-middle whitespace-nowrap">
                    <button
                      type="button"
                      onClick={() => onSelectItem(item)}
                      className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 transition-colors hover:border-slate-300 hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900 whitespace-nowrap"
                    >
                      <Eye className="h-3.5 w-3.5 text-slate-500" aria-hidden="true" />
                      View
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
