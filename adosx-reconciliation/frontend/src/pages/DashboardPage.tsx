import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search } from 'lucide-react';
import { DisagreementTable } from '../components/DisagreementTable';
import { ErrorState } from '../components/ErrorState';
import { LoadingState } from '../components/LoadingState';
import { ReasonFilter } from '../components/ReasonFilter';
import { RecordDetails } from '../components/RecordDetails';
import { SummaryCards } from '../components/SummaryCards';
import { ValueSorter } from '../components/ValueSorter';
import type {
  DisagreementItem,
  DisagreementReason,
  DisagreementSummary,
  SortField,
  SortOrder,
} from '../types/reconciliation';

interface DashboardPageProps {
  selectedOrgId: string;
  summary: DisagreementSummary | null;
  disagreements: DisagreementItem[];
  reasonFilter: DisagreementReason | '';
  onReasonFilterChange: (reason: DisagreementReason | '') => void;
  sortBy: SortField;
  onSortByChange: (field: SortField) => void;
  sortOrder: SortOrder;
  onSortOrderChange: (order: SortOrder) => void;
  searchTerm: string;
  onSearchTermChange: (term: string) => void;
  loading: boolean;
  error: string | null;
  onRetry: () => void;
}

export function DashboardPage({
  selectedOrgId,
  summary,
  disagreements,
  reasonFilter,
  onReasonFilterChange,
  sortBy,
  onSortByChange,
  sortOrder,
  onSortOrderChange,
  searchTerm,
  onSearchTermChange,
  loading,
  error,
  onRetry,
}: DashboardPageProps) {
  const navigate = useNavigate();
  const [selectedItem, setSelectedItem] = useState<DisagreementItem | null>(null);

  if (error) {
    return <ErrorState message={error} onRetry={onRetry} />;
  }

  if (loading && !summary) {
    return <LoadingState />;
  }

  const hasData = Boolean(summary?.has_data);
  const hasActiveFilters = Boolean(reasonFilter || searchTerm.trim());

  return (
    <div className="space-y-6">
      <SummaryCards summary={summary} />

      <section aria-label="Disagreement filters and sorting" className="space-y-3">
        <div className="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
          <ReasonFilter
            value={reasonFilter}
            onChange={onReasonFilterChange}
            summary={summary}
          />

          <div className="flex flex-wrap items-center gap-3">
            <div className="relative">
              <Search
                className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400"
                aria-hidden="true"
              />
              <input
                type="search"
                value={searchTerm}
                onChange={(e) => onSearchTermChange(e.target.value)}
                placeholder="Search record ID or location..."
                aria-label="Search disagreements"
                className="h-9 w-56 rounded-lg border border-slate-300 bg-white pl-8 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900"
              />
            </div>

            <ValueSorter
              sortBy={sortBy}
              order={sortOrder}
              onSortByChange={onSortByChange}
              onOrderChange={onSortOrderChange}
            />
          </div>
        </div>
      </section>

      <DisagreementTable
        items={disagreements}
        hasData={hasData}
        hasActiveFilters={hasActiveFilters}
        selectedOrgId={selectedOrgId}
        onSelectItem={(item) => setSelectedItem(item)}
        onOpenImport={() => navigate('/imports')}
        onClearFilters={() => {
          onReasonFilterChange('');
          onSearchTermChange('');
        }}
      />

      <RecordDetails
        item={selectedItem}
        selectedOrgId={selectedOrgId}
        onClose={() => setSelectedItem(null)}
      />
    </div>
  );
}
