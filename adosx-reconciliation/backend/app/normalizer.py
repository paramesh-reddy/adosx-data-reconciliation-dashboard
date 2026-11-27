import re
from decimal import Decimal, InvalidOperation
from typing import Optional, Tuple

# Matches `REC-1034`, `rec1034`, `REC - 1070`, `rec_1070`
_REC_PATTERN = re.compile(r"^rec[\s\-_]*(\d+)$", re.IGNORECASE)
_DIGITS_ONLY_PATTERN = re.compile(r"^\d+$")

# Matches signed decimal numbers with optional Indian (1,25,400.00) or Western (125,400.00) comma grouping
_NUMERIC_PATTERN = re.compile(
    r"^[+-]?(?:\d{1,3}(?:,\d{2})*,\d{3}|\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?$"
)


def normalize_record_ref(raw_ref: Optional[str]) -> Optional[str]:
    """
    Normalize inconsistent System A / System B record references into canonical form.

    Examples:
      REC-1034   -> REC-1034
      rec1034    -> REC-1034
      REC - 1070 -> REC-1070
      1112       -> REC-1112

    Unrelated prefixes (e.g., INV-1034, TXN-200) are trimmed and uppercased
    without being coerced into REC-*, preventing false matches.
    """
    if raw_ref is None:
        return None

    cleaned = str(raw_ref).strip()
    if not cleaned:
        return None

    if _DIGITS_ONLY_PATTERN.match(cleaned):
        return f"REC-{cleaned}"

    rec_match = _REC_PATTERN.match(cleaned)
    if rec_match:
        digits = rec_match.group(1)
        return f"REC-{digits}"

    # Preserve non-REC prefixes distinctly; normalize surrounding whitespace around hyphens
    normalized_other = re.sub(r"\s*-\s*", "-", cleaned)
    normalized_other = re.sub(r"\s+", " ", normalized_other).upper()
    return normalized_other


def parse_numeric_value(raw_val: Optional[str]) -> Tuple[Optional[Decimal], str]:
    """
    Parse a numeric string into Decimal while preserving blank and invalid distinctions.

    Returns:
      (Decimal | None, status) where status is one of:
        - "VALID"
        - "BLANK"
        - "INVALID"
    """
    if raw_val is None:
        return None, "BLANK"

    cleaned = str(raw_val).strip()
    if cleaned == "":
        return None, "BLANK"

    if not _NUMERIC_PATTERN.match(cleaned):
        return None, "INVALID"

    unformatted = cleaned.replace(",", "")
    try:
        dec = Decimal(unformatted)
    except (InvalidOperation, ValueError):
        return None, "INVALID"

    if not dec.is_finite():
        return None, "INVALID"

    return dec, "VALID"
