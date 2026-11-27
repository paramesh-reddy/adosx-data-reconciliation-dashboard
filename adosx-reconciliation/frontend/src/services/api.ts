import axios from 'axios';
import type {
  DisagreementItem,
  DisagreementListResponse,
  DisagreementReason,
  DisagreementSummary,
  HealthResponse,
  ImportRun,
  LocationItem,
  Organization,
  SortField,
  SortOrder,
} from '../types/reconciliation';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined) || '';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
});

export function extractApiErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const detail = (err.response?.data as { detail?: string } | undefined)?.detail;
    if (detail) return detail;
    if (err.message) return err.message;
  }
  if (err instanceof Error) return err.message;
  return 'An unexpected error occurred while communicating with the backend.';
}

export async function fetchHealth(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>('/api/health');
  return data;
}

export async function fetchOrganizations(): Promise<Organization[]> {
  const { data } = await apiClient.get<Organization[]>('/api/organizations');
  return data;
}

export async function fetchLocations(orgId: string): Promise<LocationItem[]> {
  const { data } = await apiClient.get<LocationItem[]>('/api/locations', {
    params: { org_id: orgId },
  });
  return data;
}

export async function fetchDisagreementSummary(orgId: string): Promise<DisagreementSummary> {
  const { data } = await apiClient.get<DisagreementSummary>('/api/disagreements/summary', {
    params: { org_id: orgId },
  });
  return data;
}

export interface DisagreementQueryParams {
  orgId: string;
  reason?: DisagreementReason | '';
  sortBy?: SortField;
  order?: SortOrder;
  search?: string;
}

export async function fetchDisagreements(
  params: DisagreementQueryParams
): Promise<DisagreementListResponse> {
  const query: Record<string, string> = {
    org_id: params.orgId,
    sort_by: params.sortBy || 'record_id',
    order: params.order || 'asc',
  };
  if (params.reason) {
    query.reason = params.reason;
  }
  if (params.search && params.search.trim()) {
    query.search = params.search.trim();
  }
  const { data } = await apiClient.get<DisagreementListResponse>('/api/disagreements', {
    params: query,
  });
  return data;
}

export async function fetchDisagreementDetail(
  disagreementId: string,
  orgId: string
): Promise<DisagreementItem> {
  const { data } = await apiClient.get<DisagreementItem>(
    `/api/disagreements/${encodeURIComponent(disagreementId)}`,
    { params: { org_id: orgId } }
  );
  return data;
}

export async function fetchImportRuns(): Promise<ImportRun[]> {
  const { data } = await apiClient.get<ImportRun[]>('/api/imports');
  return data;
}

export interface UploadFilesPayload {
  locationsFile?: File | null;
  systemAFile?: File | null;
  systemBFile?: File | null;
  useDataDir?: boolean;
}

export async function importCsvFiles(
  payload: UploadFilesPayload
): Promise<{ message: string; runs: ImportRun[] }> {
  if (payload.useDataDir) {
    const { data } = await apiClient.post<{ message: string; runs: ImportRun[] }>(
      '/api/import',
      null,
      { params: { use_data_dir: true } }
    );
    return data;
  }

  const formData = new FormData();
  if (payload.locationsFile) {
    formData.append('locations_file', payload.locationsFile);
  }
  if (payload.systemAFile) {
    formData.append('system_a_file', payload.systemAFile);
  }
  if (payload.systemBFile) {
    formData.append('system_b_file', payload.systemBFile);
  }

  const { data } = await apiClient.post<{ message: string; runs: ImportRun[] }>(
    '/api/import',
    formData,
    {
      headers: { 'Content-Type': 'multipart/form-data' },
    }
  );
  return data;
}
