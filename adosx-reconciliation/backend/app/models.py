from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True, index=True)
    org_id = Column(String(64), unique=True, index=True, nullable=False)

    locations = relationship("Location", back_populates="organization", cascade="all, delete-orphan")


class Location(Base):
    __tablename__ = "locations"

    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(String(64), unique=True, index=True, nullable=False)
    org_id = Column(String(64), ForeignKey("organizations.org_id"), index=True, nullable=False)
    location_name = Column(String(255), nullable=False)

    organization = relationship("Organization", back_populates="locations")


class ImportRun(Base):
    __tablename__ = "import_runs"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    dataset_type = Column(String(32), nullable=False)
    imported_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    total_rows = Column(Integer, nullable=False, default=0)
    successful_rows = Column(Integer, nullable=False, default=0)
    warning_rows = Column(Integer, nullable=False, default=0)
    error_rows = Column(Integer, nullable=False, default=0)
    warnings_json = Column(Text, nullable=True)


class SystemARecord(Base):
    __tablename__ = "system_a_records"

    id = Column(Integer, primary_key=True, index=True)
    import_run_id = Column(Integer, ForeignKey("import_runs.id"), nullable=True)
    row_number = Column(Integer, nullable=False)
    record_id = Column(String(128), index=True, nullable=False)
    normalized_record_id = Column(String(128), index=True, nullable=True)
    location_id = Column(String(64), index=True, nullable=True)
    event_date = Column(String(64), nullable=True)
    category_code = Column(String(64), nullable=True)
    actor_id = Column(String(64), nullable=True)

    base_value_raw = Column(String(128), nullable=True)
    adjustment_raw = Column(String(128), nullable=True)
    total_value_raw = Column(String(128), nullable=True)

    base_value = Column(Numeric(18, 4), nullable=True)
    adjustment = Column(Numeric(18, 4), nullable=True)
    total_value = Column(Numeric(18, 4), nullable=True)

    base_value_status = Column(String(32), nullable=False, default="VALID")
    adjustment_status = Column(String(32), nullable=False, default="VALID")
    total_value_status = Column(String(32), nullable=False, default="VALID")

    state = Column(String(64), nullable=True)
    raw_csv_data = Column(Text, nullable=False)


class SystemBEntry(Base):
    __tablename__ = "system_b_entries"

    id = Column(Integer, primary_key=True, index=True)
    import_run_id = Column(Integer, ForeignKey("import_runs.id"), nullable=True)
    row_number = Column(Integer, nullable=False)
    entry_id = Column(String(128), index=True, nullable=False)
    record_ref = Column(String(128), nullable=True)
    normalized_record_ref = Column(String(128), index=True, nullable=True)
    location_id = Column(String(64), index=True, nullable=True)
    recorded_on = Column(String(64), nullable=True)

    value_raw = Column(String(128), nullable=True)
    parsed_value = Column(Numeric(18, 4), nullable=True)
    value_status = Column(String(32), nullable=False, default="VALID")

    label = Column(String(255), nullable=True)
    raw_csv_data = Column(Text, nullable=False)
