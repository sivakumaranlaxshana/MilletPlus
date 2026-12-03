from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy import select
from app.models.crop_cycle import CropCycle
from app.schemas.land_area import exact_area


def validate_capacity(db, farm, candidate=None, changes=None, area=None, area_changes=None):
    changes = changes or {}
    rows = list(db.scalars(select(CropCycle).where(CropCycle.farm_id == farm.id)))
    total = 0
    for row in rows:
        closed = changes.get("is_closed", row.is_closed) if row is candidate else row.is_closed
        value = changes.get("planted_area_acres", row.planted_area_acres) if row is candidate else row.planted_area_acres
        if not closed:
            if value is None:
                raise HTTPException(409, "Enter planted area for existing active crops before allocating more land.")
            total += exact_area(row, changes if row is candidate else None, "planted_area")
    if candidate is None and "planted_area_acres" in changes and not changes.get("is_closed", False):
        total += exact_area(changes=changes, prefix="planted_area")
    capacity = exact_area(farm, area_changes) if area is None else Decimal(area)
    if total > capacity:
        raise HTTPException(409, "Active crop area exceeds the farm area. Close completed crop cycles or correct the area.")


def validate_crop_dates(crop, changes):
    planting = changes.get("planting_date", crop.planting_date if crop else None)
    expected = changes.get("expected_harvest_date", crop.expected_harvest_date if crop else None)
    if expected and expected < planting:
        raise HTTPException(422, "Expected harvest date cannot be before planting date.")