from datetime import datetime, timedelta, timezone
from fastapi import HTTPException


def validate_details(values):
    today = datetime.now(timezone(timedelta(hours=5, minutes=30))).date()
    if values["harvest_date"] > today:
        raise HTTPException(422, "Record an actual harvest here; use expected harvest date on the crop for future harvests.")
    moisture, tested = values.get("moisture_percent"), values.get("moisture_tested_on")
    if (moisture is None) != (tested is None):
        raise HTTPException(422, "Provide moisture measurement and test date together, or leave both empty.")
    if tested and tested > today:
        raise HTTPException(422, "Moisture test date cannot be in the future.")
    size = values.get("pack_size_kg")
    if size is not None and size > values["total_quantity_kg"]:
        raise HTTPException(422, "Pack size cannot exceed the harvest quantity.")