from decimal import Decimal
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from app.database import get_db
from app.dependencies import require_roles
from app.models.user import User
from app.models.farm import Farm
from app.models.crop_cycle import CropCycle
from app.models.harvest import Harvest
from app.models.stock import HarvestStock
from app.schemas.farm import FarmResponse
from app.schemas.crop_cycle import CropCycleResponse
from app.schemas.harvest import HarvestResponse
from app.schemas.land_area import total_acres
from app.services.farmer_area_rating import ACRES_PER_STAR, MAX_STARS

router = APIRouter(tags=["Farm Operations"])
DB = Annotated[Session, Depends(get_db)]
Farmer = Annotated[User, Depends(require_roles("farmer"))]
Admin = Annotated[User, Depends(require_roles("admin"))]


def overview(db, farmer_id):
    farmer = db.get(User, farmer_id)
    farms = list(db.scalars(select(Farm).where(Farm.farmer_id == farmer_id)))
    crops = list(db.scalars(select(CropCycle).join(Farm).where(Farm.farmer_id == farmer_id)
        .options(selectinload(CropCycle.variety))))
    harvests = list(db.scalars(select(Harvest).join(CropCycle).join(Farm).where(Farm.farmer_id == farmer_id)))
    stocks = list(db.scalars(select(HarvestStock).join(Harvest).join(CropCycle).join(Farm)
        .where(Farm.farmer_id == farmer_id)))
    farm_names = {farm.id: farm.name for farm in farms}
    crop_details = {crop.id: crop for crop in crops}
    harvest_rows = []
    for harvest in sorted(harvests, key=lambda row: (row.harvest_date, row.id), reverse=True):
        crop = crop_details[harvest.crop_cycle_id]
        harvest_rows.append({
            **HarvestResponse.model_validate(harvest).model_dump(),
            "farm_id": crop.farm_id,
            "farm_name": farm_names[crop.farm_id],
            "variety_id": crop.variety_id,
            "variety_name": crop.variety.name,
            "planting_date": crop.planting_date,
        })
    active = [c for c in crops if not c.is_closed]
    dates = [c.expected_harvest_date for c in active if c.expected_harvest_date]
    return {
        "area_rating": {"score": farmer.farmer_area_stars,
            "updated_at": farmer.farmer_area_stars_updated_at,
            "acres_per_star": ACRES_PER_STAR, "max_stars": MAX_STARS},
        "total_farms": len(farms), "total_crops": len(crops), "active_crops": len(active),
        "total_area_acres": total_acres(farms),
        "planted_area_acres": total_acres(active, "planted_area"),
        "crops_missing_area": sum(c.planted_area_acres is None for c in active),
        "expected_quantity_kg": sum((c.expected_quantity_kg or Decimal("0") for c in active), Decimal("0")),
        "next_harvest_date": min(dates) if dates else None,
        "actual_harvest_kg": sum((h.total_quantity_kg for h in harvests if h.status != "rejected"), Decimal("0")),
        "pending_harvests": sum(h.status == "pending" for h in harvests),
        "stock_on_hand_kg": sum((s.quantity_on_hand for s in stocks), Decimal("0")),
        "reserved_kg": sum((s.reserved_quantity for s in stocks), Decimal("0")),
        "available_kg": sum((s.available_quantity for s in stocks), Decimal("0")),
        "farms": [FarmResponse.model_validate(f) for f in farms],
        "crops": [{**CropCycleResponse.model_validate(c).model_dump(),
            "farm_name": farm_names[c.farm_id], "variety_name": c.variety.name} for c in crops],
        "harvests": harvest_rows,
    }

@router.get("/farmer/operations")
def farmer_operations(db: DB, user: Farmer):
    return overview(db, user.id)

@router.get("/admin/farmer-operations")
def farmer_operations_list(db: DB, user: Admin,
    offset: Annotated[int, Query(ge=0)] = 0, limit: Annotated[int, Query(ge=1, le=100)] = 20):
    farmers = db.scalars(select(User).where(User.role == "farmer").order_by(User.id).offset(offset).limit(limit))
    return [dict(farmer_id=f.id, farmer_name=f.name, is_active=f.is_active, **overview(db, f.id)) for f in farmers]

@router.get("/admin/farmer-operations/{farmer_id}")
def farmer_operations_detail(farmer_id: int, db: DB, user: Admin):
    farmer = db.scalar(select(User).where(User.id == farmer_id, User.role == "farmer"))
    if farmer is None:
        raise HTTPException(404, "Farmer not found.")
    return dict(farmer_id=farmer.id, farmer_name=farmer.name, is_active=farmer.is_active, **overview(db, farmer.id))