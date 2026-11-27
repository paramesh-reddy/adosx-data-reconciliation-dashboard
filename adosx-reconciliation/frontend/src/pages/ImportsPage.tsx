import { ImportData } from '../components/ImportData';
import type { ImportRun } from '../types/reconciliation';

interface ImportsPageProps {
  importRuns: ImportRun[];
  onImportSuccess: () => Promise<void>;
}

export function ImportsPage({ importRuns, onImportSuccess }: ImportsPageProps) {
  return <ImportData importRuns={importRuns} onImportSuccess={onImportSuccess} />;
}
