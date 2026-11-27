import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent.parent
# Vercel functions can only write under /tmp, and that disk is wiped between instances.
DEFAULT_SQLITE_PATH = Path("/tmp/reconciliation.db") if os.getenv("VERCEL") else BASE_DIR / "reconciliation.db"

# Load environment variables from backend/.env or workspace .env if present
load_dotenv(BASE_DIR / ".env")
load_dotenv(ROOT_DIR / ".env")


def _normalize_database_url(raw_url: str) -> str:
    cleaned = raw_url.strip()
    if cleaned.startswith("postgres://"):
        return cleaned.replace("postgres://", "postgresql+psycopg://", 1)
    if cleaned.startswith("postgresql://"):
        return cleaned.replace("postgresql://", "postgresql+psycopg://", 1)
    return cleaned


_raw_db_url = os.getenv("DATABASE_URL", "").strip()
DATABASE_URL = _normalize_database_url(_raw_db_url) if _raw_db_url else f"sqlite:///{DEFAULT_SQLITE_PATH}"

engine_kwargs = {"pool_pre_ping": True}
if DATABASE_URL.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_database_dialect() -> str:
    if DATABASE_URL.startswith("postgresql"):
        return "postgresql"
    return "sqlite"


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
