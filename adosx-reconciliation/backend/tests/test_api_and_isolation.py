from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


def _build_test_client():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


LOCATIONS_CSV = b"""location_id,org_id,location_name
LOC-A1,ORG-A,Alpha Warehouse
LOC-A2,ORG-A,Alpha Retail
LOC-B1,ORG-B,Beta Hub
"""

SYSTEM_A_CSV = b"""record_id,location_id,event_date,category_code,actor_id,base_value,adjustment,total_value,state
REC-1001,LOC-A1,2026-10-01,CAT-1,ACT-1,1000,200,"1,200.00",OPEN
REC-1002,LOC-A1,2026-10-02,CAT-1,ACT-2,125000,400,"1,25,400.00",OPEN
REC-1003,LOC-A2,2026-10-03,CAT-2,ACT-3,500,0,N/A,OPEN
REC-2001,LOC-B1,2026-10-04,CAT-3,ACT-4,900,100,1000.00,CLOSED
"""

SYSTEM_B_CSV = b"""entry_id,record_ref,location_id,recorded_on,value,label
ENT-1,rec1001,LOC-A1,2026-10-01,1200.00,Matched
ENT-2,REC - 1002,LOC-A1,2026-10-02,"1,25,000.00",Mismatch
ENT-3,1003,LOC-A2,2026-10-03,500.00,Invalid A
ENT-4,REC-2001,LOC-A1,2026-10-04,1000.00,Cross-tenant ref
ENT-5,REC-2001,LOC-B1,2026-10-04,1000.00,Matched Beta
"""


def test_end_to_end_import_reconciliation_and_tenant_isolation():
    client = _build_test_client()
    try:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        # Import all three CSVs
        resp = client.post(
            "/api/import",
            files={
                "locations_file": ("locations.csv", LOCATIONS_CSV, "text/csv"),
                "system_a_file": ("system_a.csv", SYSTEM_A_CSV, "text/csv"),
                "system_b_file": ("system_b.csv", SYSTEM_B_CSV, "text/csv"),
            },
        )
        assert resp.status_code == 200
        runs = resp.json()["runs"]
        assert len(runs) == 3

        # Re-importing must be repeatable without duplicating rows
        resp_repeat = client.post(
            "/api/import",
            files={
                "locations_file": ("locations.csv", LOCATIONS_CSV, "text/csv"),
                "system_a_file": ("system_a.csv", SYSTEM_A_CSV, "text/csv"),
                "system_b_file": ("system_b.csv", SYSTEM_B_CSV, "text/csv"),
            },
        )
        assert resp_repeat.status_code == 200

        orgs = client.get("/api/organizations").json()
        assert [o["org_id"] for o in orgs] == ["ORG-A", "ORG-B"]

        locs_a = client.get("/api/locations?org_id=ORG-A").json()
        assert len(locs_a) == 2
        assert all(l["org_id"] == "ORG-A" for l in locs_a)

        summary_a = client.get("/api/disagreements/summary?org_id=ORG-A").json()
        assert summary_a["total_system_a_records"] == 3
        assert summary_a["total_system_b_entries"] == 4
        assert summary_a["matched_records"] == 1
        assert summary_a["value_mismatch"] == 1
        assert summary_a["invalid_value"] == 1
        assert summary_a["orphan_in_b"] == 1
        assert summary_a["total_disagreements"] == 3

        # ORG-B has 1 matched record and 0 disagreements; ORG-A records never leak
        summary_b = client.get("/api/disagreements/summary?org_id=ORG-B").json()
        assert summary_b["total_system_a_records"] == 1
        assert summary_b["total_system_b_entries"] == 1
        assert summary_b["matched_records"] == 1
        assert summary_b["total_disagreements"] == 0

        list_a = client.get("/api/disagreements?org_id=ORG-A&sort_by=system_b_value&order=desc").json()
        assert list_a["total_count"] == 3
        # Highest valid System B numeric value in ORG-A is 1,25,000.00
        assert list_a["items"][0]["record_id"] == "REC-1002"
        assert list_a["items"][0]["reason"] == "VALUE_MISMATCH"

        # Filter by reason
        filtered = client.get("/api/disagreements?org_id=ORG-A&reason=INVALID_VALUE").json()
        assert filtered["total_count"] == 1
        assert filtered["items"][0]["record_id"] == "REC-1003"
        assert filtered["items"][0]["system_a_value_raw"] == "N/A"

        # Details endpoint works for ORG-A and returns 404 when queried by ORG-B
        detail_id = filtered["items"][0]["disagreement_id"]
        detail_ok = client.get(f"/api/disagreements/{detail_id}?org_id=ORG-A")
        assert detail_ok.status_code == 200
        assert detail_ok.json()["org_id"] == "ORG-A"

        detail_forbidden = client.get(f"/api/disagreements/{detail_id}?org_id=ORG-B")
        assert detail_forbidden.status_code == 404
    finally:
        app.dependency_overrides.clear()
