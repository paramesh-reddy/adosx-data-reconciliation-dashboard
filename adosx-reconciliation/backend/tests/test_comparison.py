from decimal import Decimal

from app.comparison import (
    REASON_DUPLICATE_IN_B,
    REASON_INVALID_VALUE,
    REASON_MISSING_IN_B,
    REASON_ORPHAN_IN_B,
    REASON_VALUE_MISMATCH,
    SystemARecordData,
    SystemBEntryData,
    reconcile_organization,
)
from app.normalizer import normalize_record_ref, parse_numeric_value


def _make_a(
    record_id: str,
    location_id: str,
    total_raw: str | None,
) -> SystemARecordData:
    dec, status = parse_numeric_value(total_raw)
    return SystemARecordData(
        record_id=record_id,
        normalized_record_id=normalize_record_ref(record_id),
        location_id=location_id,
        total_value_raw=total_raw,
        total_value=dec,
        total_value_status=status,
    )


def _make_b(
    entry_id: str,
    record_ref: str | None,
    location_id: str,
    value_raw: str | None,
) -> SystemBEntryData:
    dec, status = parse_numeric_value(value_raw)
    return SystemBEntryData(
        entry_id=entry_id,
        record_ref=record_ref,
        normalized_record_ref=normalize_record_ref(record_ref),
        location_id=location_id,
        value_raw=value_raw,
        parsed_value=dec,
        value_status=status,
    )


def test_missing_in_b_detected():
    org_locs = {"LOC-1": "Mumbai Hub"}
    sys_a = [_make_a("REC-1001", "LOC-1", "5000.00")]
    sys_b = []

    res = reconcile_organization("ORG-A", org_locs, sys_a, sys_b)

    assert res.total_system_a_records == 1
    assert res.total_system_b_entries == 0
    assert res.matched_records == 0
    assert len(res.disagreements) == 1
    assert res.disagreements[0].reason == REASON_MISSING_IN_B
    assert res.disagreements[0].record_id == "REC-1001"
    assert res.counts_by_reason[REASON_MISSING_IN_B] == 1


def test_orphan_in_b_detected():
    org_locs = {"LOC-1": "Mumbai Hub"}
    sys_a = []
    sys_b = [_make_b("ENT-901", "REC-9999", "LOC-1", "1200.00")]

    res = reconcile_organization("ORG-A", org_locs, sys_a, sys_b)

    assert res.total_system_a_records == 0
    assert res.total_system_b_entries == 1
    assert len(res.disagreements) == 1
    assert res.disagreements[0].reason == REASON_ORPHAN_IN_B
    assert res.disagreements[0].normalized_ref == "REC-9999"
    assert res.counts_by_reason[REASON_ORPHAN_IN_B] == 1


def test_duplicate_in_b_detected_including_identical_entries():
    org_locs = {"LOC-1": "Mumbai Hub"}
    sys_a = [_make_a("REC-1005", "LOC-1", "1500.00")]
    # Identical duplicate entries must still be flagged as DUPLICATE_IN_B
    sys_b = [
        _make_b("ENT-1", "REC-1005", "LOC-1", "1500.00"),
        _make_b("ENT-2", "rec1005", "LOC-1", "1500.00"),
    ]

    res = reconcile_organization("ORG-A", org_locs, sys_a, sys_b)

    assert res.matched_records == 0
    assert len(res.disagreements) == 1
    assert res.disagreements[0].reason == REASON_DUPLICATE_IN_B
    assert len(res.disagreements[0].system_b_entries) == 2
    assert res.counts_by_reason[REASON_DUPLICATE_IN_B] == 1


def test_value_mismatch_detected_with_decimal_precision():
    org_locs = {"LOC-1": "Mumbai Hub"}
    sys_a = [_make_a("REC-1010", "LOC-1", "1000.10")]
    sys_b = [_make_b("ENT-10", "REC-1010", "LOC-1", "1000.20")]

    res = reconcile_organization("ORG-A", org_locs, sys_a, sys_b)

    assert res.matched_records == 0
    assert len(res.disagreements) == 1
    assert res.disagreements[0].reason == REASON_VALUE_MISMATCH
    assert res.disagreements[0].system_a_value_decimal == Decimal("1000.10")
    assert res.disagreements[0].system_b_value_decimal == Decimal("1000.20")
    assert res.counts_by_reason[REASON_VALUE_MISMATCH] == 1


def test_matching_records_are_not_flagged():
    org_locs = {"LOC-1": "Mumbai Hub"}
    sys_a = [
        _make_a("REC-1034", "LOC-1", "1,25,400.00"),
        _make_a("REC-1070", "LOC-1", "250.5"),
    ]
    sys_b = [
        _make_b("ENT-1", "rec1034", "LOC-1", "125400"),
        _make_b("ENT-2", "REC - 1070", "LOC-1", "250.50"),
    ]

    res = reconcile_organization("ORG-A", org_locs, sys_a, sys_b)

    assert res.matched_records == 2
    assert res.disagreements == []


def test_reference_normalization_variations_and_unrelated_protection():
    assert normalize_record_ref("REC-1034") == "REC-1034"
    assert normalize_record_ref("rec1034") == "REC-1034"
    assert normalize_record_ref("REC - 1070") == "REC-1070"
    assert normalize_record_ref("1112") == "REC-1112"
    assert normalize_record_ref("  rec_2045 ") == "REC-2045"
    assert normalize_record_ref("   ") is None
    assert normalize_record_ref(None) is None

    # Unrelated prefixes must not collide with REC-*
    assert normalize_record_ref("INV-1034") == "INV-1034"
    assert normalize_record_ref("INV-1034") != normalize_record_ref("REC-1034")


def test_indian_and_western_comma_formatted_numbers():
    val_indian, status_indian = parse_numeric_value("1,25,400.00")
    assert status_indian == "VALID"
    assert val_indian == Decimal("125400.00")

    val_large_indian, status_large = parse_numeric_value("12,34,567.89")
    assert status_large == "VALID"
    assert val_large_indian == Decimal("1234567.89")

    val_western, status_western = parse_numeric_value("-1,250,000.50")
    assert status_western == "VALID"
    assert val_western == Decimal("-1250000.50")


def test_blank_and_invalid_numeric_values_preserved_and_not_zero():
    blank_val, blank_status = parse_numeric_value("")
    assert blank_val is None
    assert blank_status == "BLANK"

    spaces_val, spaces_status = parse_numeric_value("   ")
    assert spaces_val is None
    assert spaces_status == "BLANK"

    bad_val, bad_status = parse_numeric_value("N/A")
    assert bad_val is None
    assert bad_status == "INVALID"

    malformed_comma_val, malformed_comma_status = parse_numeric_value("1,2")
    assert malformed_comma_val is None
    assert malformed_comma_status == "INVALID"

    # A blank value in System B compared against 0 in System A must be flagged as INVALID_VALUE, not matched
    org_locs = {"LOC-1": "Mumbai Hub"}
    sys_a = [
        _make_a("REC-2001", "LOC-1", "0.00"),
        _make_a("REC-2002", "LOC-1", "TBD"),
    ]
    sys_b = [
        _make_b("ENT-1", "REC-2001", "LOC-1", ""),
        _make_b("ENT-2", "REC-2002", "LOC-1", "500.00"),
    ]

    res = reconcile_organization("ORG-A", org_locs, sys_a, sys_b)

    assert res.matched_records == 0
    assert len(res.disagreements) == 2
    assert all(d.reason == REASON_INVALID_VALUE for d in res.disagreements)
    assert res.disagreements[0].system_b_value_raw == ""
    assert res.disagreements[1].system_a_value_raw == "TBD"


def test_cross_tenant_records_are_never_exposed():
    org_a_locs = {"LOC-A1": "Alpha Plant"}
    org_b_locs = {"LOC-B1": "Beta Plant"}

    sys_a = [
        _make_a("REC-1001", "LOC-A1", "100.00"),
        # Cross-tenant target living in ORG-B
        _make_a("REC-2001", "LOC-B1", "9999.00"),
    ]
    sys_b = [
        _make_b("ENT-A1", "REC-1001", "LOC-A1", "100.00"),
        # ORG-A entry attempting to reference ORG-B's REC-2001
        _make_b("ENT-A2", "REC-2001", "LOC-A1", "9999.00"),
    ]

    res_a = reconcile_organization("ORG-A", org_a_locs, sys_a, sys_b)
    res_b = reconcile_organization("ORG-B", org_b_locs, sys_a, sys_b)

    # ORG-A must see ENT-A2 as ORPHAN_IN_B and never see REC-2001's System A record from ORG-B
    assert res_a.total_system_a_records == 1
    assert res_a.total_system_b_entries == 2
    assert res_a.matched_records == 1
    assert len(res_a.disagreements) == 1
    orphan = res_a.disagreements[0]
    assert orphan.reason == REASON_ORPHAN_IN_B
    assert orphan.system_a_record is None
    assert orphan.org_id == "ORG-A"
    assert "ORG-B" not in orphan.explanation
    assert "LOC-B1" not in orphan.explanation

    # ORG-B must see REC-2001 as MISSING_IN_B and never see ENT-A2 from ORG-A
    assert res_b.total_system_a_records == 1
    assert res_b.total_system_b_entries == 0
    assert len(res_b.disagreements) == 1
    missing = res_b.disagreements[0]
    assert missing.reason == REASON_MISSING_IN_B
    assert missing.system_b_entries == []
    assert missing.org_id == "ORG-B"
    assert "ENT-A2" not in missing.explanation
    assert "ORG-A" not in missing.explanation
