import { ArrowDown, ArrowUp } from 'lucide-react';
import type { SortField, SortOrder } from '../types/reconciliation';

interface ValueSorterProps {
  sortBy: SortField;
  order: SortOrder;
  onSortByChange: (field: SortField) => void;
  onOrderChange: (order: SortOrder) => void;
}

export function ValueSorter({
  sortBy,
  order,
  onSortByChange,
  onOrderChange,
}: ValueSorterProps) {
  return (
    <div className="flex items-center gap-2 shrink-0">
      <label htmlFor="sort-field" className="text-xs font-medium text-slate-500 whitespace-nowrap">
        Sort by
      </label>
      <select
        id="sort-field"
        value={sortBy}
        onChange={(e) => onSortByChange(e.target.value as SortField)}
        aria-label="Sort disagreements by field"
        className="h-9 rounded-lg border border-slate-300 bg-white px-3 text-xs font-medium text-slate-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900"
      >
        <option value="record_id">Record ID</option>
        <option value="system_a_value">System A Value</option>
        <option value="system_b_value">System B Value</option>
      </select>
      <button
        type="button"
        onClick={() => onOrderChange(order === 'asc' ? 'desc' : 'asc')}
        aria-label={`Toggle sort order, currently ${order === 'asc' ? 'ascending' : 'descending'}`}
        className="inline-flex h-9 items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 text-xs font-medium text-slate-700 transition-colors hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900 whitespace-nowrap shrink-0"
      >
        {order === 'asc' ? (
          <>
            <ArrowUp className="h-3.5 w-3.5 text-slate-500" aria-hidden="true" />
            Asc
          </>
        ) : (
          <>
            <ArrowDown className="h-3.5 w-3.5 text-slate-500" aria-hidden="true" />
            Desc
          </>
        )}
      </button>
    </div>
  );
}
