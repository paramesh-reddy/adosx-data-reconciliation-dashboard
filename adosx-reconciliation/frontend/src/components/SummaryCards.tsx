import type { DisagreementSummary } from '../types/reconciliation';
import { formatNumber } from '../utils/formatters';

interface SummaryCardsProps {
  summary: DisagreementSummary | null;
}

export function SummaryCards({ summary }: SummaryCardsProps) {
  const cards = [
    {
      label: 'System A Records',
      value: summary ? formatNumber(summary.total_system_a_records) : '0',
      sub: summary ? `${formatNumber(summary.matched_records)} matched` : 'No data',
      tone: 'text-slate-900',
    },
    {
      label: 'System B Entries',
      value: summary ? formatNumber(summary.total_system_b_entries) : '0',
      sub: summary ? `Scoped to ${summary.org_id}` : 'No data',
      tone: 'text-slate-900',
    },
    {
      label: 'Total Disagreements',
      value: summary ? formatNumber(summary.total_disagreements) : '0',
      sub: summary
        ? `${formatNumber(summary.value_mismatch)} mismatch · ${formatNumber(summary.invalid_value)} invalid`
        : 'No data',
      tone: summary && summary.total_disagreements > 0 ? 'text-slate-900' : 'text-emerald-700',
    },
    {
      label: 'Missing Records',
      value: summary ? formatNumber(summary.missing_in_b) : '0',
      sub: 'Absent in System B',
      tone: summary && summary.missing_in_b > 0 ? 'text-rose-700' : 'text-slate-900',
    },
    {
      label: 'Duplicate Records',
      value: summary ? formatNumber(summary.duplicate_in_b) : '0',
      sub: 'Multiple System B entries',
      tone: summary && summary.duplicate_in_b > 0 ? 'text-orange-700' : 'text-slate-900',
    },
    {
      label: 'Orphan Entries',
      value: summary ? formatNumber(summary.orphan_in_b) : '0',
      sub: 'No System A match',
      tone: summary && summary.orphan_in_b > 0 ? 'text-amber-700' : 'text-slate-900',
    },
  ];

  return (
    <section aria-label="Reconciliation summary metrics">
      <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-6">
        {cards.map((card) => (
          <div
            key={card.label}
            className="rounded-lg border border-slate-200 bg-white p-4"
          >
            <p className="text-xs font-medium text-slate-500">{card.label}</p>
            <p className={`mt-2 text-2xl font-semibold tabular-nums tracking-tight ${card.tone}`}>
              {card.value}
            </p>
            <p className="mt-1 text-xs text-slate-500 truncate">{card.sub}</p>
          </div>
        ))}
      </div>
    </section>
  );
}
