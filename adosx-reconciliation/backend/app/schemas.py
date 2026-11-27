from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class OrganizationOut(BaseModel):
    id: int
    org_id: str

    model_config = {"from_attributes": True}


class LocationOut(BaseModel):
    id: int
    location_id: str
    org_id: str
    location_name: str

    model_config = {"from_attributes": True}


class ImportIssueOut(BaseModel):
    row_number: int
    severity: str
    field: str
    message: str
    raw_value: Optional[str] = None


class ImportRunOut(BaseModel):
    id: int
    filename: str
    dataset_type: str
    imported_at: datetime
    total_rows: int
    successful_rows: int
    warning_rows: int
    error_rows: int
    issues: List[ImportIssueOut] = []


class ImportResponseOut(BaseModel):
    message: str
    runs: List[ImportRunOut]


class SystemARecordDetailOut(BaseModel):
    record_id: str
    normalized_record_id: Optional[str] = None
    location_id: Optional[str] = None
    event_date: Optional[str] = None
    category_code: Optional[str] = None
    actor_id: Optional[str] = None
    base_value_raw: Optional[str] = None
    adjustment_raw: Optional[str] = None
    total_value_raw: Optional[str] = None
    total_value_parsed: Optional[str] = None
    total_value_status: str
    state: Optional[str] = None
    raw_csv_data: Dict[str, Any] = {}


class SystemBEntryDetailOut(BaseModel):
    entry_id: str
    record_ref: Optional[str] = None
    normalized_record_ref: Optional[str] = None
    location_id: Optional[str] = None
    recorded_on: Optional[str] = None
    value_raw: Optional[str] = None
    parsed_value: Optional[str] = None
    value_status: str
    label: Optional[str] = None
    raw_csv_data: Dict[str, Any] = {}


class DisagreementItemOut(BaseModel):
    disagreement_id: str
    record_id: str
    normalized_ref: Optional[str] = None
    reason: str
    secondary_reasons: List[str] = []
    system_a_value_raw: Optional[str] = None
    system_a_value_numeric: Optional[float] = None
    system_b_value_raw: Optional[str] = None
    system_b_value_numeric: Optional[float] = None
    location_id: Optional[str] = None
    location_name: Optional[str] = None
    org_id: str
    explanation: str
    system_a_record: Optional[SystemARecordDetailOut] = None
    system_b_entries: List[SystemBEntryDetailOut] = []


class DisagreementListOut(BaseModel):
    org_id: str
    total_count: int
    items: List[DisagreementItemOut]


class DisagreementSummaryOut(BaseModel):
    org_id: str
    total_system_a_records: int
    total_system_b_entries: int
    total_disagreements: int
    missing_in_b: int
    orphan_in_b: int
    duplicate_in_b: int
    value_mismatch: int
    invalid_value: int
    matched_records: int
    has_data: bool


class HealthOut(BaseModel):
    status: str
    database: str
    has_data: bool
