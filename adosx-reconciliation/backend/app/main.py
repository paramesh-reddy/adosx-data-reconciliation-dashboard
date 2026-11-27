import os
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import Base, engine, get_database_dialect, get_db
from app.models import Location, Organization, SystemARecord, SystemBEntry
from app.routes import disagreements, imports, organizations
from app.schemas import HealthOut


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="ADOSX Data Reconciliation API",
    description="Multi-tenant reconciliation engine comparing System A records against System B entries.",
    version="1.0.0",
    lifespan=lifespan,
)

cors_origins_env = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173",
)
allowed_origins = [origin.strip() for origin in cors_origins_env.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(organizations.router)
app.include_router(imports.router)
app.include_router(disagreements.router)


@app.get("/api/health", response_model=HealthOut, tags=["health"])
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    has_data = (
        db.query(Organization).count() > 0
        or db.query(Location).count() > 0
        or db.query(SystemARecord).count() > 0
        or db.query(SystemBEntry).count() > 0
    )
    return HealthOut(status="ok", database=get_database_dialect(), has_data=has_data)
