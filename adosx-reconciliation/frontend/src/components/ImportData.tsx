import { useState, type FormEvent } from 'react';
import { ChevronDown, ChevronRight, FolderInput, Upload } from 'lucide-react';
import { extractApiErrorMessage, importCsvFiles } from '../services/api';
import type { ImportRun } from '../types/reconciliation';
import { formatTimestamp } from '../utils/formatters';

interface ImportDataProps {
  importRuns: ImportRun[];
  onImportSuccess: () => Promise<void>;
}

export function ImportData({ importRuns, onImportSuccess }: ImportDataProps) {
  const [locationsFile, setLocationsFile] = useState<File | null>(null);
  const [systemAFile, setSystemAFile] = useState<File | null>(null);
  const [systemBFile, setSystemBFile] = useState<File | null>(null);

  const [submitting, setSubmitting] = useState<boolean>(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [expandedRunId, setExpandedRunId] = useState<number | null>(null);

  const handleUploadSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!locationsFile && !systemAFile && !systemBFile) {
      setErrorMessage('Select at least one CSV file (locations, system_a, or system_b) to import.');
      return;
    }

    setSubmitting(true);
    setStatusMessage(null);
    setErrorMessage(null);
    try {
      const res = await importCsvFiles({
        locationsFile,
        systemAFile,
        systemBFile,
      });
      setStatusMessage(res.message);
      setLocationsFile(null);
      setSystemAFile(null);
      setSystemBFile(null);
      await onImportSuccess();
    } catch (err) {
      setErrorMessage(extractApiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleDataDirImport = async () => {
    setSubmitting(true);
    setStatusMessage(null);
    setErrorMessage(null);
    try {
      const res = await importCsvFiles({ useDataDir: true });
      setStatusMessage(res.message);
      await onImportSuccess();
    } catch (err) {
      setErrorMessage(extractApiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <section className="rounded-lg border border-slate-200 bg-white p-6">
        <div className="flex flex-col gap-4 border-b border-slate-200 pb-5 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-base font-semibold text-slate-900">Import CSV Datasets</h2>
            <p className="mt-1 text-sm text-slate-600">
              Upload <span className="font-mono-tabular text-slate-800">locations.csv</span>,{' '}
              <span className="font-mono-tabular text-slate-800">system_a.csv</span>, and{' '}
              <span className="font-mono-tabular text-slate-800">system_b.csv</span>. Raw values and dirty rows are preserved for reconciliation.
            </p>
          </div>
          <button
            type="button"
            onClick={handleDataDirImport}
            disabled={submitting}
            className="inline-flex shrink-0 items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-medium text-slate-700 transition-colors hover:bg-slate-50 disabled:opacity-50 whitespace-nowrap"
          >
            <FolderInput className="h-3.5 w-3.5 text-slate-500" aria-hidden="true" />
            Import from /data folder
          </button>
        </div>

        <form onSubmit={handleUploadSubmit} className="mt-5 space-y-5">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <div className="rounded-lg border border-slate-200 p-4">
              <label htmlFor="file-locations" className="block text-xs font-semibold text-slate-800">
                1. Locations Mapping (locations.csv)
              </label>
              <p className="mt-1 text-xs text-slate-500">
                Maps each location_id to exactly one org_id.
              </p>
              <input
                id="file-locations"
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => setLocationsFile(e.target.files?.[0] || null)}
                className="mt-3 block w-full text-xs text-slate-600 file:mr-3 file:rounded-md file:border file:border-slate-300 file:bg-slate-50 file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-slate-700 hover:file:bg-slate-100"
              />
            </div>

            <div className="rounded-lg border border-slate-200 p-4">
              <label htmlFor="file-system-a" className="block text-xs font-semibold text-slate-800">
                2. System A Records (system_a.csv)
              </label>
              <p className="mt-1 text-xs text-slate-500">
                Original records including base, adjustment, and total values.
              </p>
              <input
                id="file-system-a"
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => setSystemAFile(e.target.files?.[0] || null)}
                className="mt-3 block w-full text-xs text-slate-600 file:mr-3 file:rounded-md file:border file:border-slate-300 file:bg-slate-50 file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-slate-700 hover:file:bg-slate-100"
              />
            </div>

            <div className="rounded-lg border border-slate-200 p-4">
              <label htmlFor="file-system-b" className="block text-xs font-semibold text-slate-800">
                3. System B Entries (system_b.csv)
              </label>
              <p className="mt-1 text-xs text-slate-500">
                Associated entries including duplicates, orphans, and dirty refs.
              </p>
              <input
                id="file-system-b"
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => setSystemBFile(e.target.files?.[0] || null)}
                className="mt-3 block w-full text-xs text-slate-600 file:mr-3 file:rounded-md file:border file:border-slate-300 file:bg-slate-50 file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-slate-700 hover:file:bg-slate-100"
              />
            </div>
          </div>

          {errorMessage && (
            <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">
              {errorMessage}
            </div>
          )}

          {statusMessage && (
            <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs text-emerald-800">
              {statusMessage}
            </div>
          )}

          <div className="flex items-center justify-end">
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-xs font-medium text-white transition-colors hover:bg-slate-800 disabled:opacity-50 whitespace-nowrap"
            >
              <Upload className="h-3.5 w-3.5" aria-hidden="true" />
              {submitting ? 'Importing...' : 'Upload & Run Import'}
            </button>
          </div>
        </form>
      </section>

      <section className="overflow-hidden rounded-lg border border-slate-200 bg-white">
        <div className="border-b border-slate-200 px-6 py-4">
          <h3 className="text-sm font-semibold text-slate-900">Import Run History</h3>
          <p className="mt-0.5 text-xs text-slate-500">
            Every CSV import records row counts, normalization notices, and validation warnings.
          </p>
        </div>

        {importRuns.length === 0 ? (
          <div className="px-6 py-10 text-center text-xs text-slate-500">
            No import runs recorded yet.
          </div>
        ) : (
          <div className="divide-y divide-slate-200">
            {importRuns.map((run) => {
              const isExpanded = expandedRunId === run.id;
              return (
                <div key={run.id} className="px-6 py-3.5">
                  <div className="flex flex-wrap items-center justify-between gap-4">
                    <div className="flex items-center gap-3">
                      <button
                        type="button"
                        onClick={() => setExpandedRunId(isExpanded ? null : run.id)}
                        aria-expanded={isExpanded}
                        className="inline-flex items-center gap-1 text-xs font-medium text-slate-700 hover:text-slate-900"
                      >
                        {isExpanded ? (
                          <ChevronDown className="h-4 w-4 text-slate-400" aria-hidden="true" />
                        ) : (
                          <ChevronRight className="h-4 w-4 text-slate-400" aria-hidden="true" />
                        )}
                        <span className="font-mono-tabular font-semibold text-slate-900">
                          {run.filename}
                        </span>
                      </button>
                      <span className="text-xs text-slate-500">
                        {run.dataset_type} · {formatTimestamp(run.imported_at)}
                      </span>
                    </div>

                    <div className="flex items-center gap-5 font-mono-tabular text-xs">
                      <span className="text-slate-700">Total: {run.total_rows}</span>
                      <span className="text-emerald-700">Clean: {run.successful_rows}</span>
                      <span className="text-amber-700">Warnings: {run.warning_rows}</span>
                      <span className="text-rose-700">Errors: {run.error_rows}</span>
                    </div>
                  </div>

                  {isExpanded && (
                    <div className="mt-3 border-t border-slate-100 pt-3">
                      {run.issues.length === 0 ? (
                        <p className="text-xs text-slate-500">No row-level warnings or errors.</p>
                      ) : (
                        <div className="max-h-60 overflow-y-auto rounded border border-slate-200">
                          <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                            <thead className="bg-slate-50 text-slate-500">
                              <tr>
                                <th className="px-3 py-2">Row</th>
                                <th className="px-3 py-2">Severity</th>
                                <th className="px-3 py-2">Field</th>
                                <th className="px-3 py-2">Message</th>
                                <th className="px-3 py-2">Raw Value</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-100 bg-white">
                              {run.issues.map((issue, idx) => (
                                <tr key={idx}>
                                  <td className="px-3 py-1.5 font-mono-tabular text-slate-600">
                                    {issue.row_number}
                                  </td>
                                  <td
                                    className={`px-3 py-1.5 font-semibold ${
                                      issue.severity === 'ERROR' ? 'text-rose-700' : 'text-amber-700'
                                    }`}
                                  >
                                    {issue.severity}
                                  </td>
                                  <td className="px-3 py-1.5 font-mono-tabular text-slate-700">
                                    {issue.field}
                                  </td>
                                  <td className="px-3 py-1.5 text-slate-700">{issue.message}</td>
                                  <td className="px-3 py-1.5 font-mono-tabular text-slate-500">
                                    {issue.raw_value ?? '—'}
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
