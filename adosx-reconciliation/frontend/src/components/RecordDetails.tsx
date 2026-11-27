import { useEffect, useState } from 'react';
import { X } from 'lucide-react';
import { extractApiErrorMessage, fetchDisagreementDetail } from '../services/api';
import type { DisagreementItem } from '../types/reconciliation';
import { formatRawOrDash, REASON_META } from '../utils/formatters';

interface RecordDetailsProps {
  item: DisagreementItem | null;
  selectedOrgId: string;
  onClose: () => void;
}

export function RecordDetails({ item, selectedOrgId, onClose }: RecordDetailsProps) {
  const [detail, setDetail] = useState<DisagreementItem | null>(item);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!item) {
      setDetail(null);
      setError(null);
      return;
    }

    let cancelled = false;
    setDetail(item);
    setLoading(true);
    setError(null);

    fetchDisagreementDetail(item.disagreement_id, selectedOrgId)
      .then((res) => {
        if (!cancelled) {
          setDetail(res);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(extractApiErrorMessage(err));
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [item, selectedOrgId]);

  useEffect(() => {
    if (!item) return;
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [item, onClose]);

  if (!item || !detail) return null;

  const meta = REASON_META[detail.reason];

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-slate-900/35"
      role="dialog"
      aria-modal="true"
      aria-labelledby="record-details-title"
      onClick={onClose}
    >
      <div
        className="flex h-full w-full max-w-2xl flex-col border-l border-slate-200 bg-white shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-4 border-b border-slate-200 px-6 py-4">
          <div>
            <p className={`text-xs font-semibold ${meta.textColor}`}>
              {meta.label} · {detail.org_id}
            </p>
            <h2
              id="record-details-title"
              className="mt-1 font-mono-tabular text-lg font-semibold text-slate-900"
            >
              {detail.record_id}
            </h2>
            <p className="mt-0.5 text-xs text-slate-500">
              Normalized ref: <span className="font-mono-tabular text-slate-700">{detail.normalized_ref || '—'}</span>
              {' · '}
              Location: <span className="text-slate-700">{detail.location_name || detail.location_id || '—'}</span>
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close record details"
            className="rounded-lg border border-slate-200 p-2 text-slate-500 transition-colors hover:bg-slate-50 hover:text-slate-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <div className="flex-1 space-y-6 overflow-y-auto px-6 py-5">
          {loading && (
            <p className="text-xs text-slate-500">Refreshing tenant-scoped detail from backend...</p>
          )}
          {error && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">
              {error}
            </div>
          )}

          <div>
            <h3 className="text-xs font-semibold text-slate-500">Disagreement Explanation</h3>
            <p className="mt-1.5 text-sm leading-relaxed text-slate-800">{detail.explanation}</p>
          </div>

          <div className="border-t border-slate-200 pt-5">
            <h3 className="text-xs font-semibold text-slate-500">System A Original Record</h3>
            {detail.system_a_record ? (
              <div className="mt-3 grid grid-cols-2 gap-x-6 gap-y-3 text-xs sm:grid-cols-3">
                <div>
                  <span className="text-slate-500">Record ID</span>
                  <p className="mt-0.5 font-mono-tabular font-medium text-slate-900">
                    {detail.system_a_record.record_id}
                  </p>
                </div>
                <div>
                  <span className="text-slate-500">Event Date</span>
                  <p className="mt-0.5 font-mono-tabular text-slate-900">
                    {detail.system_a_record.event_date || '—'}
                  </p>
                </div>
                <div>
                  <span className="text-slate-500">State</span>
                  <p className="mt-0.5 text-slate-900">{detail.system_a_record.state || '—'}</p>
                </div>
                <div>
                  <span className="text-slate-500">Base Value (Raw)</span>
                  <p className="mt-0.5 font-mono-tabular text-slate-900">
                    {formatRawOrDash(detail.system_a_record.base_value_raw)}
                  </p>
                </div>
                <div>
                  <span className="text-slate-500">Adjustment (Raw)</span>
                  <p className="mt-0.5 font-mono-tabular text-slate-900">
                    {formatRawOrDash(detail.system_a_record.adjustment_raw)}
                  </p>
                </div>
                <div>
                  <span className="text-slate-500">Total Value (Raw)</span>
                  <p className="mt-0.5 font-mono-tabular font-semibold text-slate-900">
                    {formatRawOrDash(detail.system_a_record.total_value_raw)}
                  </p>
                </div>
                <div>
                  <span className="text-slate-500">Parsed Decimal</span>
                  <p className="mt-0.5 font-mono-tabular text-slate-900">
                    {detail.system_a_record.total_value_parsed || 'NULL'} ({detail.system_a_record.total_value_status})
                  </p>
                </div>
                <div>
                  <span className="text-slate-500">Category</span>
                  <p className="mt-0.5 font-mono-tabular text-slate-900">
                    {detail.system_a_record.category_code || '—'}
                  </p>
                </div>
                <div>
                  <span className="text-slate-500">Actor ID</span>
                  <p className="mt-0.5 font-mono-tabular text-slate-900">
                    {detail.system_a_record.actor_id || '—'}
                  </p>
                </div>
              </div>
            ) : (
              <p className="mt-2 text-xs text-slate-500">
                No matching System A record exists within {detail.org_id}.
              </p>
            )}
          </div>

          <div className="border-t border-slate-200 pt-5">
            <h3 className="text-xs font-semibold text-slate-500">
              System B Entries ({detail.system_b_entries.length})
            </h3>
            {detail.system_b_entries.length === 0 ? (
              <p className="mt-2 text-xs text-slate-500">
                No System B entries matched this record within {detail.org_id}.
              </p>
            ) : (
              <div className="mt-3 divide-y divide-slate-200 rounded-lg border border-slate-200">
                {detail.system_b_entries.map((entry) => (
                  <div key={entry.entry_id} className="grid grid-cols-2 gap-x-6 gap-y-2 p-3 text-xs sm:grid-cols-3">
                    <div>
                      <span className="text-slate-500">Entry ID</span>
                      <p className="mt-0.5 font-mono-tabular font-medium text-slate-900">
                        {entry.entry_id}
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-500">Original Ref</span>
                      <p className="mt-0.5 font-mono-tabular text-slate-900">
                        {formatRawOrDash(entry.record_ref)}
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-500">Recorded On</span>
                      <p className="mt-0.5 font-mono-tabular text-slate-900">
                        {entry.recorded_on || '—'}
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-500">Value (Raw)</span>
                      <p className="mt-0.5 font-mono-tabular font-semibold text-slate-900">
                        {formatRawOrDash(entry.value_raw)}
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-500">Parsed Decimal</span>
                      <p className="mt-0.5 font-mono-tabular text-slate-900">
                        {entry.parsed_value || 'NULL'} ({entry.value_status})
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-500">Label</span>
                      <p className="mt-0.5 text-slate-900">{entry.label || '—'}</p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
