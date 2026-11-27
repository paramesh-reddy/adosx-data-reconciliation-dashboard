import type { DisagreementReason } from '../types/reconciliation';

export const REASON_META: Record<
  DisagreementReason,
  { label: string; textColor: string; dotColor: string; description: string }
> = {
  MISSING_IN_B: {
    label: 'Missing in B',
    textColor: 'text-rose-700',
    dotColor: 'bg-rose-600',
    description: 'System A record has no corresponding System B entry in this organization.',
  },
  ORPHAN_IN_B: {
    label: 'Orphan in B',
    textColor: 'text-amber-700',
    dotColor: 'bg-amber-600',
    description: 'System B entry references a record not present in System A for this organization.',
  },
  DUPLICATE_IN_B: {
    label: 'Duplicate in B',
    textColor: 'text-orange-700',
    dotColor: 'bg-orange-600',
    description: 'Multiple System B entries reference the same System A record.',
  },
  VALUE_MISMATCH: {
    label: 'Value Mismatch',
    textColor: 'text-blue-700',
    dotColor: 'bg-blue-600',
    description: 'System A total_value differs from System B entry value.',
  },
  INVALID_VALUE: {
    label: 'Invalid Value',
    textColor: 'text-purple-700',
    dotColor: 'bg-purple-600',
    description: 'A required numeric value is blank or cannot be parsed.',
  },
};

export function formatRawOrDash(raw?: string | null): string {
  if (raw === undefined || raw === null) return '—';
  const trimmed = String(raw).trim();
  if (trimmed === '') return '(blank)';
  return trimmed;
}

export function formatNumber(val: number): string {
  return new Intl.NumberFormat('en-IN').format(val);
}

export function formatTimestamp(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat('en-US', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date);
}
