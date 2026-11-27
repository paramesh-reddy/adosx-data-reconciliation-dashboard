import type { DisagreementReason, DisagreementSummary } from '../types/reconciliation';

interface ReasonFilterProps {
  value: DisagreementReason | '';
  onChange: (reason: DisagreementReason | '') => void;
  summary: DisagreementSummary | null;
}

const FILTER_OPTIONS: { value: DisagreementReason | ''; label: string }[] = [
  { value: '', label: 'All Disagreements' },
  { value: 'MISSING_IN_B', label: 'Missing in System B' },
  { value: 'ORPHAN_IN_B', label: 'Orphan in System B' },
  { value: 'DUPLICATE_IN_B', label: 'Duplicate Entries' },
  { value: 'VALUE_MISMATCH', label: 'Value Mismatch' },
  { value: 'INVALID_VALUE', label: 'Invalid Values' },
];

export function ReasonFilter({ value, onChange, summary }: ReasonFilterProps) {
  const getCount = (reason: DisagreementReason | ''): number | null => {
    if (!summary) return null;
    switch (reason) {
      case '':
        return summary.total_disagreements;
      case 'MISSING_IN_B':
        return summary.missing_in_b;
      case 'ORPHAN_IN_B':
        return summary.orphan_in_b;
      case 'DUPLICATE_IN_B':
        return summary.duplicate_in_b;
      case 'VALUE_MISMATCH':
        return summary.value_mismatch;
      case 'INVALID_VALUE':
        return summary.invalid_value;
      default:
        return null;
    }
  };

  return (
    <div
      className="flex flex-wrap items-center gap-1 rounded-lg bg-slate-100 p-1"
      role="group"
      aria-label="Filter disagreements by reason"
    >
      {FILTER_OPTIONS.map((option) => {
        const isActive = value === option.value;
        const count = getCount(option.value);
        return (
          <button
            key={option.label}
            type="button"
            onClick={() => onChange(option.value)}
            aria-pressed={isActive}
            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition-colors whitespace-nowrap shrink-0 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900 ${
              isActive
                ? 'bg-white text-slate-900 shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <span>{option.label}</span>
            {count !== null && (
              <span className="font-mono-tabular text-[11px] text-slate-500">
                ({count})
              </span>
            )}
          </button>
        );
      })}
    </div>
  );
}
