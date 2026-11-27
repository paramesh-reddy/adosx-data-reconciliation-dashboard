from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Location, Organization
from app.schemas import LocationOut, OrganizationOut

router = APIRouter(prefix="/api", tags=["organizations"])


@router.get("/organizations", response_model=List[OrganizationOut])
def list_organizations(db: Session = Depends(get_db)):
    return db.query(Organization).order_by(Organization.org_id.asc()).all()


@router.get("/locations", response_model=List[LocationOut])
def list_locations(
    org_id: Optional[str] = Query(default=None, description="Filter locations by organization ID"),
    db: Session = Depends(get_db),
):
    query = db.query(Location)
    if org_id is not None:
        cleaned_org_id = org_id.strip()
        if not cleaned_org_id:
            raise HTTPException(status_code=400, detail="org_id must not be blank.")
        org_exists = db.query(Organization).filter(Organization.org_id == cleaned_org_id).first()
        if org_exists is None and db.query(Organization).count() > 0:
            raise HTTPException(status_code=404, detail=f"Organization '{cleaned_org_id}' not found.")
        query = query.filter(Location.org_id == cleaned_org_id)

    return query.order_by(Location.location_id.asc()).all()
