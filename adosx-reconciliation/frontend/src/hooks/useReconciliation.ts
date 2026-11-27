import { useCallback, useEffect, useState } from 'react';
import {
  extractApiErrorMessage,
  fetchDisagreements,
  fetchDisagreementSummary,
  fetchImportRuns,
  fetchLocations,
  fetchOrganizations,
} from '../services/api';
import type {
  DisagreementItem,
  DisagreementReason,
  DisagreementSummary,
  ImportRun,
  LocationItem,
  Organization,
  SortField,
  SortOrder,
} from '../types/reconciliation';

export function useReconciliation() {
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [selectedOrgId, setSelectedOrgId] = useState<string>('ORG-A');
  const [locations, setLocations] = useState<LocationItem[]>([]);
  const [summary, setSummary] = useState<DisagreementSummary | null>(null);
  const [disagreements, setDisagreements] = useState<DisagreementItem[]>([]);
  const [importRuns, setImportRuns] = useState<ImportRun[]>([]);

  const [reasonFilter, setReasonFilter] = useState<DisagreementReason | ''>('');
  const [sortBy, setSortBy] = useState<SortField>('record_id');
  const [sortOrder, setSortOrder] = useState<SortOrder>('asc');
  const [searchTerm, setSearchTerm] = useState<string>('');

  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const loadOrganizationsAndImports = useCallback(async () => {
    const [orgs, runs] = await Promise.all([fetchOrganizations(), fetchImportRuns()]);
    setOrganizations(orgs);
    setImportRuns(runs);
    if (orgs.length > 0 && !orgs.some((o) => o.org_id === selectedOrgId)) {
      setSelectedOrgId(orgs[0].org_id);
      return orgs[0].org_id;
    }
    return selectedOrgId;
  }, [selectedOrgId]);

  const loadOrgData = useCallback(
    async (orgIdToLoad: string) => {
      if (!orgIdToLoad) return;
      setLoading(true);
      setError(null);
      try {
        const [locs, sum, listRes] = await Promise.all([
          fetchLocations(orgIdToLoad),
          fetchDisagreementSummary(orgIdToLoad),
          fetchDisagreements({
            orgId: orgIdToLoad,
            reason: reasonFilter,
            sortBy,
            order: sortOrder,
            search: searchTerm,
          }),
        ]);
        setLocations(locs);
        setSummary(sum);
        setDisagreements(listRes.items);
      } catch (err) {
        setError(extractApiErrorMessage(err));
      } finally {
        setLoading(false);
      }
    },
    [reasonFilter, sortBy, sortOrder, searchTerm]
  );

  const refreshAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const effectiveOrg = await loadOrganizationsAndImports();
      await loadOrgData(effectiveOrg);
    } catch (err) {
      setError(extractApiErrorMessage(err));
      setLoading(false);
    }
  }, [loadOrganizationsAndImports, loadOrgData]);

  useEffect(() => {
    void refreshAll();
  }, [refreshAll]);

  const handleOrgChange = useCallback((orgId: string) => {
    setSelectedOrgId(orgId);
  }, []);

  return {
    organizations,
    selectedOrgId,
    setSelectedOrgId: handleOrgChange,
    locations,
    summary,
    disagreements,
    importRuns,
    reasonFilter,
    setReasonFilter,
    sortBy,
    setSortBy,
    sortOrder,
    setSortOrder,
    searchTerm,
    setSearchTerm,
    loading,
    error,
    refreshAll,
  };
}
