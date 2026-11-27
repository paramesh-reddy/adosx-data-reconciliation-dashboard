# Architectural Decisions

## 1. FastAPI instead of Django
- **Decision**: Use FastAPI with SQLAlchemy and Pydantic for the backend API.
- **Alternative rejected**: Django with Django REST Framework.
- **Reasoning**: The reconciliation service is a focused, API-first backend without server-rendered templates or Django admin requirements. FastAPI provides explicit Pydantic request/response validation, clean dependency injection for database sessions, and lightweight modularity for separating `normalizer.py`, `importer.py`, and `comparison.py` from HTTP routing.

## 2. SQLite as default database with PostgreSQL-ready configuration
- **Decision**: Default `DATABASE_URL` to local SQLite (`reconciliation.db`) via SQLAlchemy while keeping all models and queries database-agnostic.
- **Alternative rejected**: Requiring a running PostgreSQL instance for local development.
- **Reasoning**: SQLite allows zero-config local execution and deterministic in-memory test runs via Pytest. Configuring `engine_kwargs` conditionally in `database.py` (applying `check_same_thread=False` only for SQLite URLs and using standard `Numeric(18, 4)` types) makes migrating to PostgreSQL a single environment-variable change.

## 3. Raw CSV value preservation alongside parsed values
- **Decision**: Store both raw string columns (`*_raw`, `raw_csv_data` JSON) and parsed numeric/status columns (`Decimal`-backed `Numeric(18, 4)` + `VALID`/`BLANK`/`INVALID` status flags) for every imported row.
- **Alternative rejected**: Coercing invalid or blank values to `0` or dropping dirty rows during import.
- **Reasoning**: Financial reconciliation requires auditability. Silently discarding dirty rows hides data quality defects, and treating blank strings as `0` creates false matches against legitimate zero-value records. Preserving raw values lets operators inspect the exact CSV text in the details view while running strict numeric checks.

## 4. Deterministic record reference normalization
- **Decision**: Canonicalize `REC` variations (`REC-1034`, `rec1034`, `REC - 1070`, `1112`) to `REC-<digits>` while keeping non-`REC` prefixes distinct (`INV-1034` stays `INV-1034`).
- **Alternative rejected**: Stripping all non-digit characters unconditionally across all references.
- **Reasoning**: Stripping all letters would cause unrelated identifiers like `INV-1034` and `REC-1034` to collide falsely. Restricting `REC-*` normalization to pure digits and `rec[\s\-_]*\d+` patterns resolves real formatting inconsistencies safely without false positives.

## 5. System A `total_value` versus System B `value` comparison
- **Decision**: Compare System A `total_value` against System B `value` using Python `Decimal` arithmetic.
- **Alternative rejected**: Comparing `base_value` alone or using binary floating-point (`float`) equality.
- **Reasoning**: In two-system event reconciliation, System B entries represent the net recorded amount corresponding to System A's post-adjustment `total_value`. Using `Decimal` avoids binary floating-point rounding drift on currency amounts.

## 6. Tenant-scoped comparison and cross-tenant isolation
- **Decision**: Resolve organization ownership exclusively via `locations.csv` and filter both System A and System B database queries by the selected organization's `location_id` set before passing data into `comparison.py`.
- **Alternative rejected**: Comparing all records globally first and filtering disagreements afterward by organization.
- **Reasoning**: Global matching would link a System B entry in `ORG-A` to a System A record in `ORG-B`, risking cross-tenant data leakage in mismatch explanations or detail payloads. Pre-filtering both sides ensures `ORG-A` entries referencing `ORG-B` IDs are safely reported as `ORPHAN_IN_B` within `ORG-A` without exposing any `ORG-B` record details.

## 7. Deterministic multi-issue precedence
- **Decision**: Apply a fixed precedence order when multiple problems affect one record: `MISSING_IN_B` > `ORPHAN_IN_B` > `DUPLICATE_IN_B` > `INVALID_VALUE` > `VALUE_MISMATCH`, while recording concurrent issues in `secondary_reasons` and the explanation string.
- **Alternative rejected**: Emitting multiple disagreement rows for the same record or letting dictionary iteration order decide the primary reason.
- **Reasoning**: Emitting a single primary disagreement per affected record keeps summary counts additive (`total_disagreements` equals the sum of the five reason buckets) while still surfacing secondary anomalies (such as a duplicate entry that also has a mismatched or invalid value) in the detail panel.
