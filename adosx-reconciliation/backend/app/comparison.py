from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional, Sequence, Set

from app.normalizer import normalize_record_ref


REASON_MISSING_IN_B = "MISSING_IN_B"
REASON_ORPHAN_IN_B = "ORPHAN_IN_B"
REASON_DUPLICATE_IN_B = "DUPLICATE_IN_B"
REASON_VALUE_MISMATCH = "VALUE_MISMATCH"
REASON_INVALID_VALUE = "INVALID_VALUE"

VALID_REASONS = {
    REASON_MISSING_IN_B,
    REASON_ORPHAN_IN_B,
    REASON_DUPLICATE_IN_B,
    REASON_VALUE_MISMATCH,
    REASON_INVALID_VALUE,
}


@dataclass
class SystemARecordData:
    record_id: str
    normalized_record_id: Optional[str]
    location_id: Optional[str]
    event_date: Optional[str] = None
    category_code: Optional[str] = None
    actor_id: Optional[str] = None
    base_value_raw: Optional[str] = None
    adjustment_raw: Optional[str] = None
    total_value_raw: Optional[str] = None
    total_value: Optional[Decimal] = None
    total_value_status: str = "VALID"  # VALID | BLANK | INVALID
    state: Optional[str] = None
    raw_csv_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SystemBEntryData:
    entry_id: str
    record_ref: Optional[str]
    normalized_record_ref: Optional[str]
    location_id: Optional[str]
    recorded_on: Optional[str] = None
    value_raw: Optional[str] = None
    parsed_value: Optional[Decimal] = None
    value_status: str = "VALID"  # VALID | BLANK | INVALID
    label: Optional[str] = None
    raw_csv_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DisagreementResult:
    disagreement_id: str
    record_id: str
    normalized_ref: Optional[str]
    reason: str
    secondary_reasons: List[str]
    system_a_value_raw: Optional[str]
    system_a_value_decimal: Optional[Decimal]
    system_b_value_raw: Optional[str]
    system_b_value_decimal: Optional[Decimal]
    location_id: Optional[str]
    location_name: Optional[str]
    org_id: str
    explanation: str
    system_a_record: Optional[SystemARecordData] = None
    system_b_entries: List[SystemBEntryData] = field(default_factory=list)


@dataclass
class ReconciliationOutput:
    org_id: str
    total_system_a_records: int
    total_system_b_entries: int
    matched_records: int
    disagreements: List[DisagreementResult]
    counts_by_reason: Dict[str, int]


def _format_decimal_str(val: Optional[Decimal]) -> Optional[str]:
    if val is None:
        return None
    # Normalize trailing scientific notation while preserving decimal scale
    return f"{val:,.2f}"


def reconcile_organization(
    org_id: str,
    org_locations: Dict[str, str],
    system_a_records: Sequence[SystemARecordData],
    system_b_entries: Sequence[SystemBEntryData],
) -> ReconciliationOutput:
    """
    Pure, deterministic, tenant-isolated reconciliation engine.

    Tenant Isolation Guarantee:
      - Only records/entries whose location_id belongs to `org_locations` are considered.
      - Any System A or System B item outside `org_locations` is excluded BEFORE matching.
      - Cross-tenant references (e.g., an ORG-A System B entry pointing to an ORG-B System A ID)
        never resolve against another tenant's records and are safely surfaced as ORPHAN_IN_B
        without exposing any foreign-tenant details.

    Deterministic Precedence when multiple issues affect a record:
      1. MISSING_IN_B (System A record has 0 matching System B entries in this org).
      2. ORPHAN_IN_B  (System B entry has no matching System A record in this org).
      3. DUPLICATE_IN_B (System A record has >=2 matching System B entries in this org;
         any concurrent INVALID_VALUE or VALUE_MISMATCH is captured in secondary_reasons).
      4. INVALID_VALUE (1-to-1 match where either System A total_value or System B value
         is BLANK or INVALID).
      5. VALUE_MISMATCH (1-to-1 match where both values are VALID Decimals and differ).
    """
    allowed_location_ids: Set[str] = set(org_locations.keys())

    # Strict pre-comparison tenant filter
    scoped_a: List[SystemARecordData] = [
        rec for rec in system_a_records if rec.location_id in allowed_location_ids
    ]
    scoped_b: List[SystemBEntryData] = [
        ent for ent in system_b_entries if ent.location_id in allowed_location_ids
    ]

    # Index System A records by normalized ID
    a_by_norm: Dict[str, List[SystemARecordData]] = defaultdict(list)
    for rec in scoped_a:
        norm = rec.normalized_record_id or normalize_record_ref(rec.record_id)
        if norm:
            a_by_norm[norm].append(rec)

    # Index System B entries by normalized reference
    b_by_norm: Dict[str, List[SystemBEntryData]] = defaultdict(list)
    b_unreferenced: List[SystemBEntryData] = []
    for ent in scoped_b:
        norm = ent.normalized_record_ref or normalize_record_ref(ent.record_ref)
        if norm:
            b_by_norm[norm].append(ent)
        else:
            b_unreferenced.append(ent)

    disagreements: List[DisagreementResult] = []
    matched_records = 0

    # 1. Inspect every System A record within this organization
    for idx_a, rec_a in enumerate(scoped_a):
        norm_a = rec_a.normalized_record_id or normalize_record_ref(rec_a.record_id)
        matching_b = b_by_norm.get(norm_a, []) if norm_a else []
        loc_name = org_locations.get(rec_a.location_id or "", rec_a.location_id)

        if len(matching_b) == 0:
            secondary: List[str] = []
            extra_note = ""
            if rec_a.total_value_status != "VALID":
                secondary.append(REASON_INVALID_VALUE)
                extra_note = (
                    f" System A total_value is also {rec_a.total_value_status.lower()}"
                    f" ({repr(rec_a.total_value_raw) if rec_a.total_value_raw else 'empty'})."
                )

            disagreements.append(
                DisagreementResult(
                    disagreement_id=f"{org_id}:{REASON_MISSING_IN_B}:{rec_a.record_id or idx_a}",
                    record_id=rec_a.record_id,
                    normalized_ref=norm_a,
                    reason=REASON_MISSING_IN_B,
                    secondary_reasons=secondary,
                    system_a_value_raw=rec_a.total_value_raw,
                    system_a_value_decimal=rec_a.total_value,
                    system_b_value_raw=None,
                    system_b_value_decimal=None,
                    location_id=rec_a.location_id,
                    location_name=loc_name,
                    org_id=org_id,
                    explanation=(
                        f"System A record {rec_a.record_id} has no matching System B entry "
                        f"within {org_id}.{extra_note}"
                    ),
                    system_a_record=rec_a,
                    system_b_entries=[],
                )
            )
            continue

        if len(matching_b) > 1:
            secondary = []
            b_raw_parts = [
                (e.value_raw if (e.value_raw is not None and e.value_raw.strip() != "") else "(blank)")
                for e in matching_b
            ]
            b_summary_raw = f"{len(matching_b)} entries: " + " | ".join(b_raw_parts)
            first_valid_b = next((e.parsed_value for e in matching_b if e.value_status == "VALID"), None)

            if rec_a.total_value_status != "VALID" or any(e.value_status != "VALID" for e in matching_b):
                secondary.append(REASON_INVALID_VALUE)
            elif any(e.parsed_value != rec_a.total_value for e in matching_b):
                secondary.append(REASON_VALUE_MISMATCH)

            entry_ids_str = ", ".join(e.entry_id for e in matching_b)
            all_identical = len(set(e.parsed_value for e in matching_b)) == 1 and all(
                e.value_status == "VALID" for e in matching_b
            )
            dup_note = (
                " All duplicate entries carry identical values and are still flagged."
                if all_identical
                else ""
            )

            disagreements.append(
                DisagreementResult(
                    disagreement_id=f"{org_id}:{REASON_DUPLICATE_IN_B}:{rec_a.record_id}",
                    record_id=rec_a.record_id,
                    normalized_ref=norm_a,
                    reason=REASON_DUPLICATE_IN_B,
                    secondary_reasons=secondary,
                    system_a_value_raw=rec_a.total_value_raw,
                    system_a_value_decimal=rec_a.total_value,
                    system_b_value_raw=b_summary_raw,
                    system_b_value_decimal=first_valid_b,
                    location_id=rec_a.location_id,
                    location_name=loc_name,
                    org_id=org_id,
                    explanation=(
                        f"Found {len(matching_b)} System B entries ({entry_ids_str}) referencing "
                        f"System A record {rec_a.record_id}.{dup_note}"
                    ),
                    system_a_record=rec_a,
                    system_b_entries=list(matching_b),
                )
            )
            continue

        # Exactly 1 matching System B entry
        ent_b = matching_b[0]

        if rec_a.total_value_status != "VALID" or ent_b.value_status != "VALID":
            problems = []
            if rec_a.total_value_status != "VALID":
                problems.append(
                    f"System A total_value is {rec_a.total_value_status.lower()} "
                    f"({repr(rec_a.total_value_raw) if rec_a.total_value_raw else 'empty'})"
                )
            if ent_b.value_status != "VALID":
                problems.append(
                    f"System B value is {ent_b.value_status.lower()} "
                    f"({repr(ent_b.value_raw) if ent_b.value_raw else 'empty'})"
                )

            disagreements.append(
                DisagreementResult(
                    disagreement_id=f"{org_id}:{REASON_INVALID_VALUE}:{rec_a.record_id}",
                    record_id=rec_a.record_id,
                    normalized_ref=norm_a,
                    reason=REASON_INVALID_VALUE,
                    secondary_reasons=[],
                    system_a_value_raw=rec_a.total_value_raw,
                    system_a_value_decimal=rec_a.total_value,
                    system_b_value_raw=ent_b.value_raw,
                    system_b_value_decimal=ent_b.parsed_value,
                    location_id=rec_a.location_id,
                    location_name=loc_name,
                    org_id=org_id,
                    explanation=(
                        f"Cannot numerically compare {rec_a.record_id} and {ent_b.entry_id}: "
                        + "; ".join(problems)
                        + "."
                    ),
                    system_a_record=rec_a,
                    system_b_entries=[ent_b],
                )
            )
            continue

        # Both values are valid Decimals — compare with Decimal arithmetic
        assert rec_a.total_value is not None and ent_b.parsed_value is not None
        if rec_a.total_value != ent_b.parsed_value:
            diff = ent_b.parsed_value - rec_a.total_value
            disagreements.append(
                DisagreementResult(
                    disagreement_id=f"{org_id}:{REASON_VALUE_MISMATCH}:{rec_a.record_id}",
                    record_id=rec_a.record_id,
                    normalized_ref=norm_a,
                    reason=REASON_VALUE_MISMATCH,
                    secondary_reasons=[],
                    system_a_value_raw=rec_a.total_value_raw,
                    system_a_value_decimal=rec_a.total_value,
                    system_b_value_raw=ent_b.value_raw,
                    system_b_value_decimal=ent_b.parsed_value,
                    location_id=rec_a.location_id,
                    location_name=loc_name,
                    org_id=org_id,
                    explanation=(
                        f"System A total_value ({_format_decimal_str(rec_a.total_value)}) does not match "
                        f"System B entry {ent_b.entry_id} value ({_format_decimal_str(ent_b.parsed_value)}); "
                        f"delta is {_format_decimal_str(diff)}."
                    ),
                    system_a_record=rec_a,
                    system_b_entries=[ent_b],
                )
            )
        else:
            matched_records += 1

    # 2. Identify Orphan System B entries (no matching System A record within this organization)
    for idx_b, ent_b in enumerate(scoped_b):
        norm_b = ent_b.normalized_record_ref or normalize_record_ref(ent_b.record_ref)
        if norm_b and norm_b in a_by_norm:
            continue

        loc_name = org_locations.get(ent_b.location_id or "", ent_b.location_id)
        secondary: List[str] = []
        extra_note = ""
        if ent_b.value_status != "VALID":
            secondary.append(REASON_INVALID_VALUE)
            extra_note = (
                f" Entry value is also {ent_b.value_status.lower()} "
                f"({repr(ent_b.value_raw) if ent_b.value_raw else 'empty'})."
            )

        ref_display = ent_b.record_ref.strip() if ent_b.record_ref and ent_b.record_ref.strip() else "(blank ref)"
        disagreements.append(
            DisagreementResult(
                disagreement_id=f"{org_id}:{REASON_ORPHAN_IN_B}:{ent_b.entry_id or idx_b}",
                record_id=ent_b.record_ref.strip() if ent_b.record_ref and ent_b.record_ref.strip() else ent_b.entry_id,
                normalized_ref=norm_b,
                reason=REASON_ORPHAN_IN_B,
                secondary_reasons=secondary,
                system_a_value_raw=None,
                system_a_value_decimal=None,
                system_b_value_raw=ent_b.value_raw,
                system_b_value_decimal=ent_b.parsed_value,
                location_id=ent_b.location_id,
                location_name=loc_name,
                org_id=org_id,
                explanation=(
                    f"System B entry {ent_b.entry_id} references '{ref_display}', which has no matching "
                    f"System A record within {org_id}.{extra_note}"
                ),
                system_a_record=None,
                system_b_entries=[ent_b],
            )
        )

    counts_by_reason = {
        REASON_MISSING_IN_B: 0,
        REASON_ORPHAN_IN_B: 0,
        REASON_DUPLICATE_IN_B: 0,
        REASON_VALUE_MISMATCH: 0,
        REASON_INVALID_VALUE: 0,
    }
    for d in disagreements:
        counts_by_reason[d.reason] = counts_by_reason.get(d.reason, 0) + 1

    # Default deterministic ordering by record_id then disagreement_id
    disagreements.sort(key=lambda d: (d.record_id or "", d.disagreement_id))

    return ReconciliationOutput(
        org_id=org_id,
        total_system_a_records=len(scoped_a),
        total_system_b_entries=len(scoped_b),
        matched_records=matched_records,
        disagreements=disagreements,
        counts_by_reason=counts_by_reason,
    )
