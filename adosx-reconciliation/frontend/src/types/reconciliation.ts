export type DisagreementReason =
  | 'MISSING_IN_B'
  | 'ORPHAN_IN_B'
  | 'DUPLICATE_IN_B'
  | 'VALUE_MISMATCH'
  | 'INVALID_VALUE';

export type SortField = 'record_id' | 'system_a_value' | 'system_b_value';
export type SortOrder = 'asc' | 'desc';

export interface Organization {
  id: number;
  org_id: string;
}

export interface LocationItem {
  id: number;
  location_id: string;
  org_id: string;
  location_name: string;
}

export interface ImportIssue {
  row_number: number;
  severity: 'WARNING' | 'ERROR';
  field: string;
  message: string;
  raw_value?: string | null;
}

export interface ImportRun {
  id: number;
  filename: string;
  dataset_type: 'locations' | 'system_a' | 'system_b';
  imported_at: string;
  total_rows: number;
  successful_rows: number;
  warning_rows: number;
  error_rows: number;
  issues: ImportIssue[];
}

export interface SystemARecordDetail {
  record_id: string;
  normalized_record_id?: string | null;
  location_id?: string | null;
  event_date?: string | null;
  category_code?: string | null;
  actor_id?: string | null;
  base_value_raw?: string | null;
  adjustment_raw?: string | null;
  total_value_raw?: string | null;
  total_value_parsed?: string | null;
  total_value_status: string;
  state?: string | null;
  raw_csv_data: Record<string, unknown>;
}

export interface SystemBEntryDetail {
  entry_id: string;
  record_ref?: string | null;
  normalized_record_ref?: string | null;
  location_id?: string | null;
  recorded_on?: string | null;
  value_raw?: string | null;
  parsed_value?: string | null;
  value_status: string;
  label?: string | null;
  raw_csv_data: Record<string, unknown>;
}

export interface DisagreementItem {
  disagreement_id: string;
  record_id: string;
  normalized_ref?: string | null;
  reason: DisagreementReason;
  secondary_reasons: string[];
  system_a_value_raw?: string | null;
  system_a_value_numeric?: number | null;
  system_b_value_raw?: string | null;
  system_b_value_numeric?: number | null;
  location_id?: string | null;
  location_name?: string | null;
  org_id: string;
  explanation: string;
  system_a_record?: SystemARecordDetail | null;
  system_b_entries: SystemBEntryDetail[];
}

export interface DisagreementListResponse {
  org_id: string;
  total_count: number;
  items: DisagreementItem[];
}

export interface DisagreementSummary {
  org_id: string;
  total_system_a_records: number;
  total_system_b_entries: number;
  total_disagreements: number;
  missing_in_b: number;
  orphan_in_b: number;
  duplicate_in_b: number;
  value_mismatch: number;
  invalid_value: number;
  matched_records: number;
  has_data: boolean;
}

export interface HealthResponse {
  status: string;
  database: string;
  has_data: boolean;
}
