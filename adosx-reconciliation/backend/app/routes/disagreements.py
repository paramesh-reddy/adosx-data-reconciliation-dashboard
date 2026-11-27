import json
from decimal import Decimal
from typing import Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.comparison import (
    REASON_DUPLICATE_IN_B,
    REASON_INVALID_VALUE,
    REASON_MISSING_IN_B,
    REASON_ORPHAN_IN_B,
    REASON_VALUE_MISMATCH,
    VALID_REASONS,
    DisagreementResult,
    ReconciliationOutput,
    SystemARecordData,
    SystemBEntryData,
    reconcile_organization,
)
from app.database import get_db
from app.models import Location, Organization, SystemARecord, SystemBEntry
from app.schemas import (
    DisagreementItemOut,
    DisagreementListOut,
    DisagreementSummaryOut,
    SystemARecordDetailOut,
    SystemBEntryDetailOut,
)

router = APIRouter(prefix="/api", tags=["disagreements"])


def _safe_json_loads(raw: Optional[str]) -> Dict:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        return {}


def _to_float(dec: Optional[Decimal]) -> Optional[float]:
    return float(dec) if dec is not None else None


def _run_org_reconciliation(db: Session, org_id: str) -> ReconciliationOutput:
    cleaned_org = org_id.strip()
    if not cleaned_org:
        raise HTTPException(status_code=400, detail="org_id query parameter is required.")

    # Verify organization exists when organizations have been imported
    org_count = db.query(Organization).count()
    if org_count > 0:
        org_obj = db.query(Organization).filter(Organization.org_id == cleaned_org).first()
        if org_obj is None:
            raise HTTPException(status_code=404, detail=f"Organization '{cleaned_org}' not found.")

    # Resolve organization ownership strictly through locations
    org_locs = db.query(Location).filter(Location.org_id == cleaned_org).all()
    org_locations: Dict[str, str] = {loc.location_id: loc.location_name for loc in org_locs}

    if not org_locations:
        return ReconciliationOutput(
            org_id=cleaned_org,
            total_system_a_records=0,
            total_system_b_entries=0,
            matched_records=0,
            disagreements=[],
            counts_by_reason={
                REASON_MISSING_IN_B: 0,
                REASON_ORPHAN_IN_B: 0,
                REASON_DUPLICATE_IN_B: 0,
                REASON_VALUE_MISMATCH: 0,
                REASON_INVALID_VALUE: 0,
            },
        )

    allowed_ids = list(org_locations.keys())

    # Scope database queries strictly to this organization's locations BEFORE comparison
    db_a_rows = (
        db.query(SystemARecord)
        .filter(SystemARecord.location_id.in_(allowed_ids))
        .order_by(SystemARecord.id.asc())
        .all()
    )
    db_b_rows = (
        db.query(SystemBEntry)
        .filter(SystemBEntry.location_id.in_(allowed_ids))
        .order_by(SystemBEntry.id.asc())
        .all()
    )

    a_inputs = [
        SystemARecordData(
            record_id=r.record_id,
            normalized_record_id=r.normalized_record_id,
            location_id=r.location_id,
            event_date=r.event_date,
            category_code=r.category_code,
            actor_id=r.actor_id,
            base_value_raw=r.base_value_raw,
            adjustment_raw=r.adjustment_raw,
            total_value_raw=r.total_value_raw,
            total_value=Decimal(str(r.total_value)) if r.total_value is not None else None,
            total_value_status=r.total_value_status,
            state=r.state,
            raw_csv_data=_safe_json_loads(r.raw_csv_data),
        )
        for r in db_a_rows
    ]

    b_inputs = [
        SystemBEntryData(
            entry_id=e.entry_id,
            record_ref=e.record_ref,
            normalized_record_ref=e.normalized_record_ref,
            location_id=e.location_id,
            recorded_on=e.recorded_on,
            value_raw=e.value_raw,
            parsed_value=Decimal(str(e.parsed_value)) if e.parsed_value is not None else None,
            value_status=e.value_status,
            label=e.label,
            raw_csv_data=_safe_json_loads(e.raw_csv_data),
        )
        for e in db_b_rows
    ]

    return reconcile_organization(
        org_id=cleaned_org,
        org_locations=org_locations,
        system_a_records=a_inputs,
        system_b_entries=b_inputs,
    )


def _serialize_disagreement(d: DisagreementResult) -> DisagreementItemOut:
    sys_a_detail = None
    if d.system_a_record is not None:
        r = d.system_a_record
        sys_a_detail = SystemARecordDetailOut(
            record_id=r.record_id,
            normalized_record_id=r.normalized_record_id,
            location_id=r.location_id,
            event_date=r.event_date,
            category_code=r.category_code,
            actor_id=r.actor_id,
            base_value_raw=r.base_value_raw,
            adjustment_raw=r.adjustment_raw,
            total_value_raw=r.total_value_raw,
            total_value_parsed=str(r.total_value) if r.total_value is not None else None,
            total_value_status=r.total_value_status,
            state=r.state,
            raw_csv_data=r.raw_csv_data,
        )

    sys_b_details = [
        SystemBEntryDetailOut(
            entry_id=e.entry_id,
            record_ref=e.record_ref,
            normalized_record_ref=e.normalized_record_ref,
            location_id=e.location_id,
            recorded_on=e.recorded_on,
            value_raw=e.value_raw,
            parsed_value=str(e.parsed_value) if e.parsed_value is not None else None,
            value_status=e.value_status,
            label=e.label,
            raw_csv_data=e.raw_csv_data,
        )
        for e in d.system_b_entries
    ]

    return DisagreementItemOut(
        disagreement_id=d.disagreement_id,
        record_id=d.record_id,
        normalized_ref=d.normalized_ref,
        reason=d.reason,
        secondary_reasons=d.secondary_reasons,
        system_a_value_raw=d.system_a_value_raw,
        system_a_value_numeric=_to_float(d.system_a_value_decimal),
        system_b_value_raw=d.system_b_value_raw,
        system_b_value_numeric=_to_float(d.system_b_value_decimal),
        location_id=d.location_id,
        location_name=d.location_name,
        org_id=d.org_id,
        explanation=d.explanation,
        system_a_record=sys_a_detail,
        system_b_entries=sys_b_details,
    )


@router.get("/disagreements/summary", response_model=DisagreementSummaryOut)
def get_disagreements_summary(
    org_id: str = Query(..., description="Organization ID (e.g., ORG-A)"),
    db: Session = Depends(get_db),
):
    result = _run_org_reconciliation(db, org_id)
    has_data = (
        db.query(SystemARecord).count() > 0
        or db.query(SystemBEntry).count() > 0
    )
    return DisagreementSummaryOut(
        org_id=result.org_id,
        total_system_a_records=result.total_system_a_records,
        total_system_b_entries=result.total_system_b_entries,
        total_disagreements=len(result.disagreements),
        missing_in_b=result.counts_by_reason[REASON_MISSING_IN_B],
        orphan_in_b=result.counts_by_reason[REASON_ORPHAN_IN_B],
        duplicate_in_b=result.counts_by_reason[REASON_DUPLICATE_IN_B],
        value_mismatch=result.counts_by_reason[REASON_VALUE_MISMATCH],
        invalid_value=result.counts_by_reason[REASON_INVALID_VALUE],
        matched_records=result.matched_records,
        has_data=has_data,
    )


@router.get("/disagreements", response_model=DisagreementListOut)
def list_disagreements(
    org_id: str = Query(..., description="Organization ID (e.g., ORG-A)"),
    reason: Optional[str] = Query(default=None, description="Filter by disagreement reason"),
    sort_by: Optional[str] = Query(default="record_id", description="Sort field: record_id | system_a_value | system_b_value"),
    order: str = Query(default="asc", description="Sort direction: asc | desc"),
    search: Optional[str] = Query(default=None, description="Filter by record ID, reference, or location"),
    db: Session = Depends(get_db),
):
    if reason is not None and reason.strip() != "":
        reason = reason.strip().upper()
        if reason not in VALID_REASONS:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid reason '{reason}'. Valid reasons: {', '.join(sorted(VALID_REASONS))}.",
            )
    else:
        reason = None

    order_norm = order.strip().lower()
    if order_norm not in {"asc", "desc"}:
        raise HTTPException(status_code=400, detail="order must be 'asc' or 'desc'.")

    sort_norm = (sort_by or "record_id").strip().lower()
    if sort_norm not in {"record_id", "system_a_value", "system_b_value"}:
        raise HTTPException(
            status_code=400,
            detail="sort_by must be one of: record_id, system_a_value, system_b_value.",
        )

    result = _run_org_reconciliation(db, org_id)
    items = result.disagreements

    if reason is not None:
        items = [d for d in items if d.reason == reason]

    if search and search.strip():
        term = search.strip().lower()
        items = [
            d
            for d in items
            if term in (d.record_id or "").lower()
            or term in (d.normalized_ref or "").lower()
            or term in (d.location_name or "").lower()
            or term in (d.location_id or "").lower()
            or any(term in (e.entry_id or "").lower() for e in d.system_b_entries)
        ]

    reverse = order_norm == "desc"

    if sort_norm == "system_a_value":
        non_null = [d for d in items if d.system_a_value_decimal is not None]
        null_items = [d for d in items if d.system_a_value_decimal is None]
        non_null.sort(key=lambda d: (d.system_a_value_decimal, d.record_id), reverse=reverse)
        items = non_null + null_items
    elif sort_norm == "system_b_value":
        non_null = [d for d in items if d.system_b_value_decimal is not None]
        null_items = [d for d in items if d.system_b_value_decimal is None]
        non_null.sort(key=lambda d: (d.system_b_value_decimal, d.record_id), reverse=reverse)
        items = non_null + null_items
    else:
        items.sort(key=lambda d: (d.record_id or "", d.disagreement_id), reverse=reverse)

    return DisagreementListOut(
        org_id=result.org_id,
        total_count=len(items),
        items=[_serialize_disagreement(d) for d in items],
    )


@router.get("/disagreements/{disagreement_id}", response_model=DisagreementItemOut)
def get_disagreement_detail(
    disagreement_id: str,
    org_id: str = Query(..., description="Organization ID (e.g., ORG-A)"),
    db: Session = Depends(get_db),
):
    result = _run_org_reconciliation(db, org_id)
    for d in result.disagreements:
        if d.disagreement_id == disagreement_id:
            return _serialize_disagreement(d)

    raise HTTPException(
        status_code=404,
        detail=f"Disagreement '{disagreement_id}' not found for organization '{org_id}'.",
    )
