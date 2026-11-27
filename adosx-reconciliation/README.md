# ADOSX Data Reconciliation Dashboard

A tenant-isolated data reconciliation application comparing **System A** original records against **System B** entries, with organization ownership resolved strictly through **Locations**.

## Technologies Used

- **Backend**: Python 3.11+, FastAPI, SQLAlchemy 2.x, Pydantic v2, Python `csv` & `decimal` modules, Pytest
- **Database**: SQLite (default, zero-config) with `DATABASE_URL` abstraction ready for PostgreSQL
- **Frontend**: React 19, Vite, Tailwind CSS v4, Axios, React Router, Lucide Icons

## Architecture

- `adosx-reconciliation/backend/app/database.py`: SQLAlchemy engine and session lifecycle (`SQLite` default, `PostgreSQL`-compatible).
- `adosx-reconciliation/backend/app/models.py`: Tables for `organizations`, `locations`, `system_a_records`, `system_b_entries`, and `import_runs`.
- `adosx-reconciliation/backend/app/normalizer.py`: Reference canonicalization (`REC-1034`, `rec1034`, `REC - 1070`, `1112` -> `REC-...`) and `Decimal` parsing supporting Indian (`1,25,400.00`) and Western comma formatting while preserving blank and invalid distinctions.
- `adosx-reconciliation/backend/app/importer.py`: Fault-tolerant CSV importer that preserves dirty rows and raw CSV JSON, logs row-level warnings/errors, and replaces dataset rows cleanly on re-import so repeated imports do not duplicate data.
- `adosx-reconciliation/backend/app/comparison.py`: Pure, FastAPI-free, DB-independent reconciliation engine detecting `MISSING_IN_B`, `ORPHAN_IN_B`, `DUPLICATE_IN_B`, `VALUE_MISMATCH`, and `INVALID_VALUE`.
- `adosx-reconciliation/backend/app/routes/`: Modular FastAPI routers (`organizations.py`, `imports.py`, `disagreements.py`).
- `adosx-reconciliation/frontend/src/`: React + Vite + Axios frontend dashboard (`DashboardLayout`, `Sidebar`, `Header`, `SummaryCards`, `OrganizationSelector`, `DisagreementTable`, `ReasonFilter`, `ValueSorter`, `RecordDetails`, `ImportData`, `LoadingState`, `ErrorState`).
- `server.ts`: Express + Vite dev/preview server on port `3000` that launches the FastAPI backend on port `8001` and proxies `/api/*` requests.

## Database Schema

1. `organizations`: `id`, `org_id`
2. `locations`: `id`, `location_id`, `org_id` (FK -> `organizations.org_id`), `location_name`
3. `system_a_records`: `id`, `import_run_id`, `row_number`, `record_id`, `normalized_record_id`, `location_id`, `event_date`, `category_code`, `actor_id`, `base_value_raw`, `adjustment_raw`, `total_value_raw`, `base_value`, `adjustment`, `total_value`, `base_value_status`, `adjustment_status`, `total_value_status`, `state`, `raw_csv_data`
4. `system_b_entries`: `id`, `import_run_id`, `row_number`, `entry_id`, `record_ref`, `normalized_record_ref`, `location_id`, `recorded_on`, `value_raw`, `parsed_value`, `value_status`, `label`, `raw_csv_data`
5. `import_runs`: `id`, `filename`, `dataset_type`, `imported_at`, `total_rows`, `successful_rows`, `warning_rows`, `error_rows`, `warnings_json`

## CSV Import Process

- Upload `locations.csv`, `system_a.csv`, and `system_b.csv` via the UI (`CSV Imports` page) or place them in `adosx-reconciliation/data/` and trigger `POST /api/import`.
- Every row is preserved with its original raw string fields and full CSV JSON payload.
- Blank numeric fields are flagged as warnings (`BLANK`, stored as `NULL`, never coerced to `0`).
- Unparseable numeric fields (e.g., `N/A`, malformed commas) are flagged (`INVALID`, stored as `NULL`).
- Re-importing a dataset replaces that dataset's rows atomically while retaining the `import_runs` audit log, preventing accidental data duplication across runs while preserving duplicate entries *within* `system_b.csv`.

## Comparison Logic & Tenant Isolation

- **Tenant Isolation**: Organization ownership is resolved strictly from `locations`. Database queries for both `system_a_records` and `system_b_entries` are filtered by `location_id IN org_locations` **before** calling `reconcile_organization()`. Cross-tenant references (e.g., an `ORG-A` System B entry referencing an `ORG-B` System A ID) never resolve across tenants and are reported as `ORPHAN_IN_B` in `ORG-A` without revealing any `ORG-B` details.
- **Matching**: System A `total_value` is compared against System B `value` using `Decimal` arithmetic on normalized references.
- **Disagreement Types**: `MISSING_IN_B`, `ORPHAN_IN_B`, `DUPLICATE_IN_B` (including identical duplicate entries), `INVALID_VALUE`, `VALUE_MISMATCH`.

## API Endpoints

- `GET /api/health`
- `GET /api/organizations`
- `GET /api/locations?org_id=ORG-A`
- `POST /api/import` (multipart CSV upload or `use_data_dir=true`)
- `GET /api/imports`
- `GET /api/disagreements/summary?org_id=ORG-A`
- `GET /api/disagreements?org_id=ORG-A&reason=VALUE_MISMATCH&sort_by=system_a_value&order=desc`
- `GET /api/disagreements/{disagreement_id}?org_id=ORG-A`

## Running Locally

### Backend (FastAPI)

```bash
cd adosx-reconciliation/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# Optional: set DATABASE_URL for PostgreSQL/Neon (defaults to local SQLite when unset)
# export DATABASE_URL="postgresql://USER:PASSWORD@HOST/DB?sslmode=require"
uvicorn app.main:app --reload --port 8000
```

### Frontend (Vite / Unified Server)

From the repository root:

```bash
npm install
npm run dev
```

### Running Tests (Pytest)

```bash
PYTHONPATH=adosx-reconciliation/backend adosx-reconciliation/backend/.venv/bin/pytest -v adosx-reconciliation/backend/tests
```

## Features Completed vs. Deliberately Not Implemented

- **Completed**: Full CSV ingestion with dirty-row preservation, reference & Indian comma normalization, `Decimal` comparison engine, strict tenant isolation via `locations`, all required FastAPI endpoints, React reconciliation dashboard with filtering, sorting, tenant switching, detail drawer, and CSV upload UI, plus Pytest suite.
- **Deliberately Not Implemented**: Authentication and user-level authorization (intentionally omitted per assignment scope; an organization selector is used to demonstrate tenant-scoped views), automated write-back/remediation mutations into System A or System B, and multi-currency FX conversion.

## How I Worked With the AI Agent (Review & Personalize Before Submitting)

*(Draft prompts for you to review and personalize based on your own experience inspecting the generated code and running the app against your actual CSV files.)*

### a. Name one thing the AI agent got wrong. How did you notice?
> *[Draft suggestion to personalize]*: Verify a concrete detail you caught during review—for example, whether an initial CSV header variation, edge-case numeric string in your actual `system_a.csv` / `system_b.csv`, or an API query parameter behaved differently than expected when you tested with your dataset.

### b. Which part of your submission are you least confident about, and why?
> *[Draft suggestion to personalize]*: Consider areas such as how the importer behaves on unexpected column names or malformed CSV encodings in unseen files, or how `DUPLICATE_IN_B` rows are sorted numerically when multiple System B entries have differing values.

### c. If you had a second day, what would you fix first?
> *[Draft suggestion to personalize]*: Consider adding server-side pagination for large reconciliation tables, downloadable CSV export of filtered disagreements, and role-based authentication binding users to specific `org_id` tenants.
