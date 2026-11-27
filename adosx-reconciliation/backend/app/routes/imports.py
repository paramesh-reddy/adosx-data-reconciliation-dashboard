import json
import os
import re
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.importer import (
    ImportResult,
    import_locations_csv,
    import_system_a_csv,
    import_system_b_csv,
)
from app.models import ImportRun
from app.schemas import ImportIssueOut, ImportResponseOut, ImportRunOut

router = APIRouter(prefix="/api", tags=["imports"])

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
# The deployed function bundle is read-only. /tmp is the only writable path.
UPLOADS_DIR = Path("/tmp/uploads") if os.getenv("VERCEL") else (BACKEND_DIR / "uploads").resolve()
DATA_DIR = (BACKEND_DIR.parent / "data").resolve()


def _safe_save_upload(content: bytes, raw_filename: str, prefix: str) -> str:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    base_name = Path(raw_filename or f"{prefix}.csv").name
    sanitized = re.sub(r"[^A-Za-z0-9._-]", "_", base_name)
    if not sanitized:
        sanitized = f"{prefix}.csv"
    target = (UPLOADS_DIR / f"{prefix}_{sanitized}").resolve()
    if not str(target).startswith(str(UPLOADS_DIR) + os.sep):
        raise HTTPException(status_code=400, detail="Invalid upload filename.")
    target.write_bytes(content)
    return base_name


def _run_to_schema(result: ImportResult) -> ImportRunOut:
    run = result.import_run
    return ImportRunOut(
        id=run.id,
        filename=run.filename,
        dataset_type=run.dataset_type,
        imported_at=run.imported_at,
        total_rows=run.total_rows,
        successful_rows=run.successful_rows,
        warning_rows=run.warning_rows,
        error_rows=run.error_rows,
        issues=[ImportIssueOut(**i.to_dict()) for i in result.issues],
    )


@router.post("/import", response_model=ImportResponseOut)
async def import_csv_datasets(
    locations_file: Optional[UploadFile] = File(default=None),
    system_a_file: Optional[UploadFile] = File(default=None),
    system_b_file: Optional[UploadFile] = File(default=None),
    locations: Optional[UploadFile] = File(default=None),
    system_a: Optional[UploadFile] = File(default=None),
    system_b: Optional[UploadFile] = File(default=None),
    use_data_dir: bool = Query(default=False, description="Import CSVs from the data/ directory if present"),
    db: Session = Depends(get_db),
):
    loc_upload = locations_file or locations
    sys_a_upload = system_a_file or system_a
    sys_b_upload = system_b_file or system_b

    runs: List[ImportRunOut] = []

    if loc_upload is not None or sys_a_upload is not None or sys_b_upload is not None:
        # Import locations first so org ownership is up-to-date before System A / System B validation
        if loc_upload is not None:
            content = await loc_upload.read()
            fname = _safe_save_upload(content, loc_upload.filename or "locations.csv", "locations")
            runs.append(_run_to_schema(import_locations_csv(db, content, fname)))

        if sys_a_upload is not None:
            content = await sys_a_upload.read()
            fname = _safe_save_upload(content, sys_a_upload.filename or "system_a.csv", "system_a")
            runs.append(_run_to_schema(import_system_a_csv(db, content, fname)))

        if sys_b_upload is not None:
            content = await sys_b_upload.read()
            fname = _safe_save_upload(content, sys_b_upload.filename or "system_b.csv", "system_b")
            runs.append(_run_to_schema(import_system_b_csv(db, content, fname)))

        return ImportResponseOut(
            message=f"Successfully imported {len(runs)} dataset(s).",
            runs=runs,
        )

    # Fallback to importing from data/ directory if present on disk
    loc_path = DATA_DIR / "locations.csv"
    a_path = DATA_DIR / "system_a.csv"
    b_path = DATA_DIR / "system_b.csv"

    missing = [p.name for p in (loc_path, a_path, b_path) if not p.is_file()]
    if missing:
        raise HTTPException(
            status_code=400,
            detail=(
                f"No files were uploaded and the following CSV files were not found in data/: "
                f"{', '.join(missing)}. Upload CSV files directly or place them in adosx-reconciliation/data/."
            ),
        )

    runs.append(_run_to_schema(import_locations_csv(db, loc_path.read_bytes(), "locations.csv")))
    runs.append(_run_to_schema(import_system_a_csv(db, a_path.read_bytes(), "system_a.csv")))
    runs.append(_run_to_schema(import_system_b_csv(db, b_path.read_bytes(), "system_b.csv")))

    return ImportResponseOut(
        message="Successfully imported locations.csv, system_a.csv, and system_b.csv from data/.",
        runs=runs,
    )


@router.get("/imports", response_model=List[ImportRunOut])
def list_import_runs(db: Session = Depends(get_db)):
    runs = db.query(ImportRun).order_by(ImportRun.imported_at.desc(), ImportRun.id.desc()).all()
    output: List[ImportRunOut] = []
    for run in runs:
        issues_raw = []
        if run.warnings_json:
            try:
                issues_raw = json.loads(run.warnings_json)
            except json.JSONDecodeError:
                issues_raw = []
        output.append(
            ImportRunOut(
                id=run.id,
                filename=run.filename,
                dataset_type=run.dataset_type,
                imported_at=run.imported_at,
                total_rows=run.total_rows,
                successful_rows=run.successful_rows,
                warning_rows=run.warning_rows,
                error_rows=run.error_rows,
                issues=[ImportIssueOut(**i) for i in issues_raw],
            )
        )
    return output
