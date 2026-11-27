import csv
import io
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence
from sqlalchemy.orm import Session

from app.models import ImportRun, Location, Organization, SystemARecord, SystemBEntry
from app.normalizer import normalize_record_ref, parse_numeric_value


@dataclass
class ImportIssue:
    row_number: int
    severity: str  # "WARNING" | "ERROR"
    field: str
    message: str
    raw_value: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "row_number": self.row_number,
            "severity": self.severity,
            "field": self.field,
            "message": self.message,
            "raw_value": self.raw_value,
        }


@dataclass
class ImportResult:
    import_run: ImportRun
    issues: List[ImportIssue] = field(default_factory=list)


def _normalize_row_keys(row: Dict[Optional[str], Optional[str]]) -> Dict[str, str]:
    normalized: Dict[str, str] = {}
    for k, v in row.items():
        if k is None:
            continue
        key = k.strip().lstrip("\ufeff").lower().replace(" ", "_")
        normalized[key] = "" if v is None else str(v)
    return normalized


def _pick(row: Dict[str, str], candidates: Sequence[str]) -> Optional[str]:
    for name in candidates:
        if name in row:
            return row[name]
    return None


def _decode_csv_bytes(content: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    return content.decode("utf-8", errors="replace")


def import_locations_csv(db: Session, content: bytes, filename: str = "locations.csv") -> ImportResult:
    text = _decode_csv_bytes(content)
    reader = csv.DictReader(io.StringIO(text))

    issues: List[ImportIssue] = []
    rows_to_insert: List[Location] = []
    seen_org_ids: set[str] = set()
    seen_location_ids: set[str] = set()

    total_rows = 0
    successful_rows = 0
    warning_rows = 0
    error_rows = 0

    for idx, raw_row in enumerate(reader, start=2):
        total_rows += 1
        row = _normalize_row_keys(raw_row)

        location_id = (_pick(row, ["location_id", "loc_id", "id"]) or "").strip()
        org_id = (_pick(row, ["org_id", "organization_id", "tenant_id", "org"]) or "").strip()
        location_name = (_pick(row, ["location_name", "name", "location"]) or "").strip()

        if not location_id or not org_id:
            error_rows += 1
            issues.append(
                ImportIssue(
                    row_number=idx,
                    severity="ERROR",
                    field="location_id/org_id",
                    message="Missing required location_id or org_id.",
                    raw_value=json.dumps(raw_row),
                )
            )
            continue

        if location_id in seen_location_ids:
            warning_rows += 1
            issues.append(
                ImportIssue(
                    row_number=idx,
                    severity="WARNING",
                    field="location_id",
                    message=f"Duplicate location_id '{location_id}' skipped to preserve 1:1 location ownership.",
                    raw_value=location_id,
                )
            )
            continue

        seen_location_ids.add(location_id)
        seen_org_ids.add(org_id)
        if not location_name:
            location_name = location_id
            warning_rows += 1
            issues.append(
                ImportIssue(
                    row_number=idx,
                    severity="WARNING",
                    field="location_name",
                    message="Blank location_name defaulted to location_id.",
                    raw_value="",
                )
            )

        rows_to_insert.append(
            Location(
                location_id=location_id,
                org_id=org_id,
                location_name=location_name,
            )
        )
        successful_rows += 1

    # Repeatable replacement strategy for locations and organizations
    db.query(Location).delete()
    db.query(Organization).delete()
    db.flush()

    for org_id in sorted(seen_org_ids):
        db.add(Organization(org_id=org_id))
    db.flush()

    db.add_all(rows_to_insert)

    run = ImportRun(
        filename=filename,
        dataset_type="locations",
        total_rows=total_rows,
        successful_rows=successful_rows,
        warning_rows=warning_rows,
        error_rows=error_rows,
        warnings_json=json.dumps([i.to_dict() for i in issues]),
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return ImportResult(import_run=run, issues=issues)


def import_system_a_csv(db: Session, content: bytes, filename: str = "system_a.csv") -> ImportResult:
    text = _decode_csv_bytes(content)
    reader = csv.DictReader(io.StringIO(text))

    known_locations = {loc.location_id for loc in db.query(Location).all()}

    issues: List[ImportIssue] = []
    records_to_insert: List[SystemARecord] = []

    total_rows = 0
    successful_rows = 0
    warning_rows = 0
    error_rows = 0

    run = ImportRun(
        filename=filename,
        dataset_type="system_a",
        total_rows=0,
        successful_rows=0,
        warning_rows=0,
        error_rows=0,
    )
    db.add(run)
    db.flush()

    for idx, raw_row in enumerate(reader, start=2):
        total_rows += 1
        row = _normalize_row_keys(raw_row)
        raw_json = json.dumps({str(k): v for k, v in raw_row.items() if k is not None})

        record_id = (_pick(row, ["record_id", "id", "sys_a_id"]) or "").strip()
        location_id_raw = _pick(row, ["location_id", "location", "loc_id"])
        location_id = location_id_raw.strip() if location_id_raw and location_id_raw.strip() else None

        event_date = (_pick(row, ["event_date", "date", "recorded_date"]) or "").strip() or None
        category_code = (_pick(row, ["category_code", "category"]) or "").strip() or None
        actor_id = (_pick(row, ["actor_id", "actor", "user_id"]) or "").strip() or None

        base_raw = _pick(row, ["base_value", "base_value_raw", "base_amount", "base"])
        adj_raw = _pick(row, ["adjustment", "adjustment_raw", "adj_value", "adj"])
        total_raw = _pick(row, ["total_value", "total_value_raw", "total_amount", "total", "value"])

        base_val, base_status = parse_numeric_value(base_raw)
        adj_val, adj_status = parse_numeric_value(adj_raw)
        total_val, total_status = parse_numeric_value(total_raw)

        state = (_pick(row, ["state", "status"]) or "").strip() or None
        normalized_id = normalize_record_ref(record_id)

        row_has_error = False
        row_has_warning = False

        if not record_id:
            row_has_error = True
            issues.append(
                ImportIssue(
                    row_number=idx,
                    severity="ERROR",
                    field="record_id",
                    message="Blank record_id preserved for audit.",
                    raw_value="",
                )
            )

        if known_locations and (not location_id or location_id not in known_locations):
            row_has_warning = True
            issues.append(
                ImportIssue(
                    row_number=idx,
                    severity="WARNING",
                    field="location_id",
                    message=f"Location '{location_id or ''}' is missing or not mapped in locations.csv.",
                    raw_value=location_id,
                )
            )

        for fname, raw_v, status in (
            ("base_value", base_raw, base_status),
            ("adjustment", adj_raw, adj_status),
            ("total_value", total_raw, total_status),
        ):
            if status == "INVALID":
                if fname == "total_value":
                    row_has_error = True
                    issues.append(
                        ImportIssue(
                            row_number=idx,
                            severity="ERROR",
                            field=fname,
                            message=f"Invalid numeric value '{raw_v}' in required field {fname}.",
                            raw_value=raw_v,
                        )
                    )
                else:
                    row_has_warning = True
                    issues.append(
                        ImportIssue(
                            row_number=idx,
                            severity="WARNING",
                            field=fname,
                            message=f"Invalid numeric value '{raw_v}' in {fname}.",
                            raw_value=raw_v,
                        )
                    )
            elif status == "BLANK":
                row_has_warning = True
                issues.append(
                    ImportIssue(
                        row_number=idx,
                        severity="WARNING",
                        field=fname,
                        message=f"Blank value in {fname}; preserved as NULL (not treated as zero).",
                        raw_value=raw_v,
                    )
                )

        if row_has_error:
            error_rows += 1
        elif row_has_warning:
            warning_rows += 1
        else:
            successful_rows += 1

        records_to_insert.append(
            SystemARecord(
                import_run_id=run.id,
                row_number=idx,
                record_id=record_id,
                normalized_record_id=normalized_id,
                location_id=location_id,
                event_date=event_date,
                category_code=category_code,
                actor_id=actor_id,
                base_value_raw=base_raw,
                adjustment_raw=adj_raw,
                total_value_raw=total_raw,
                base_value=base_val,
                adjustment=adj_val,
                total_value=total_val,
                base_value_status=base_status,
                adjustment_status=adj_status,
                total_value_status=total_status,
                state=state,
                raw_csv_data=raw_json,
            )
        )

    # Clear existing System A rows so repeated imports never duplicate dataset rows
    db.query(SystemARecord).delete()
    db.flush()
    db.add_all(records_to_insert)

    run.total_rows = total_rows
    run.successful_rows = successful_rows
    run.warning_rows = warning_rows
    run.error_rows = error_rows
    run.warnings_json = json.dumps([i.to_dict() for i in issues])

    db.commit()
    db.refresh(run)
    return ImportResult(import_run=run, issues=issues)


def import_system_b_csv(db: Session, content: bytes, filename: str = "system_b.csv") -> ImportResult:
    text = _decode_csv_bytes(content)
    reader = csv.DictReader(io.StringIO(text))

    known_locations = {loc.location_id for loc in db.query(Location).all()}

    issues: List[ImportIssue] = []
    entries_to_insert: List[SystemBEntry] = []

    total_rows = 0
    successful_rows = 0
    warning_rows = 0
    error_rows = 0

    run = ImportRun(
        filename=filename,
        dataset_type="system_b",
        total_rows=0,
        successful_rows=0,
        warning_rows=0,
        error_rows=0,
    )
    db.add(run)
    db.flush()

    for idx, raw_row in enumerate(reader, start=2):
        total_rows += 1
        row = _normalize_row_keys(raw_row)
        raw_json = json.dumps({str(k): v for k, v in raw_row.items() if k is not None})

        entry_id = (_pick(row, ["entry_id", "id", "sys_b_id"]) or "").strip()
        record_ref = _pick(row, ["record_ref", "record_id", "ref", "reference"])
        normalized_ref = normalize_record_ref(record_ref)

        location_id_raw = _pick(row, ["location_id", "location", "loc_id"])
        location_id = location_id_raw.strip() if location_id_raw and location_id_raw.strip() else None

        recorded_on = (_pick(row, ["recorded_on", "event_date", "date", "entry_date"]) or "").strip() or None
        value_raw = _pick(row, ["value", "value_raw", "amount", "total_value"])
        parsed_val, val_status = parse_numeric_value(value_raw)
        label = (_pick(row, ["label", "description", "notes", "category"]) or "").strip() or None

        row_has_error = False
        row_has_warning = False

        if not entry_id:
            row_has_error = True
            issues.append(
                ImportIssue(
                    row_number=idx,
                    severity="ERROR",
                    field="entry_id",
                    message="Blank entry_id preserved for audit.",
                    raw_value="",
                )
            )

        if not normalized_ref:
            row_has_warning = True
            issues.append(
                ImportIssue(
                    row_number=idx,
                    severity="WARNING",
                    field="record_ref",
                    message="Blank record_ref; entry will be treated as an orphan in comparison.",
                    raw_value=record_ref,
                )
            )
        elif record_ref is not None and record_ref.strip() != normalized_ref:
            row_has_warning = True
            issues.append(
                ImportIssue(
                    row_number=idx,
                    severity="WARNING",
                    field="record_ref",
                    message=f"Normalized reference '{record_ref}' -> '{normalized_ref}'.",
                    raw_value=record_ref,
                )
            )

        if known_locations and (not location_id or location_id not in known_locations):
            row_has_warning = True
            issues.append(
                ImportIssue(
                    row_number=idx,
                    severity="WARNING",
                    field="location_id",
                    message=f"Location '{location_id or ''}' is missing or not mapped in locations.csv.",
                    raw_value=location_id,
                )
            )

        if val_status == "INVALID":
            row_has_error = True
            issues.append(
                ImportIssue(
                    row_number=idx,
                    severity="ERROR",
                    field="value",
                    message=f"Invalid numeric value '{value_raw}' in System B entry.",
                    raw_value=value_raw,
                )
            )
        elif val_status == "BLANK":
            row_has_warning = True
            issues.append(
                ImportIssue(
                    row_number=idx,
                    severity="WARNING",
                    field="value",
                    message="Blank numeric value in System B entry; preserved as NULL (not treated as zero).",
                    raw_value=value_raw,
                )
            )

        if row_has_error:
            error_rows += 1
        elif row_has_warning:
            warning_rows += 1
        else:
            successful_rows += 1

        entries_to_insert.append(
            SystemBEntry(
                import_run_id=run.id,
                row_number=idx,
                entry_id=entry_id,
                record_ref=record_ref,
                normalized_record_ref=normalized_ref,
                location_id=location_id,
                recorded_on=recorded_on,
                value_raw=value_raw,
                parsed_value=parsed_val,
                value_status=val_status,
                label=label,
                raw_csv_data=raw_json,
            )
        )

    # Clear existing System B rows on re-import, while retaining all duplicate entries within the CSV itself
    db.query(SystemBEntry).delete()
    db.flush()
    db.add_all(entries_to_insert)

    run.total_rows = total_rows
    run.successful_rows = successful_rows
    run.warning_rows = warning_rows
    run.error_rows = error_rows
    run.warnings_json = json.dumps([i.to_dict() for i in issues])

    db.commit()
    db.refresh(run)
    return ImportResult(import_run=run, issues=issues)
