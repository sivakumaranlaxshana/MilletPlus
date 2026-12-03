"""Project area conventions supplied by the owner: 18 land / 24 paddy parappu per acre."""
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from typing import Annotated, Literal

from pydantic import Field

AreaUnit = Literal["acre", "land_parappu", "paddy_parappu"]
AreaAmount = Annotated[Decimal, Field(
    gt=0, max_digits=16, decimal_places=8, allow_inf_nan=False,
)]
PARAPPU_PER_ACRE = {"acre": 1, "land_parappu": 18, "paddy_parappu": 24}
AREA_PRECISION = Decimal("0.00000001")


def acres_for(value, unit):
    acres = (Decimal(value) / PARAPPU_PER_ACRE[unit]).quantize(
        AREA_PRECISION, rounding=ROUND_HALF_UP,
    )
    if acres <= 0:
        raise ValueError("Area is too small. Use at least 0.00000001 acre.")
    return acres


def normalize_area_input(record, prefix="area", *, required=False, update=False):
    names = {f"{prefix}_acres", f"{prefix}_value", f"{prefix}_unit"}
    submitted = record.model_fields_set & names
    if update and not submitted:
        return record
    value = getattr(record, f"{prefix}_value")
    unit = getattr(record, f"{prefix}_unit")
    acres = getattr(record, f"{prefix}_acres")
    if submitted & {f"{prefix}_value", f"{prefix}_unit"}:
        if value is None or unit is None:
            raise ValueError("Provide both area value and area unit.")
        converted = acres_for(value, unit)
        if acres is not None and acres != converted:
            raise ValueError("Area in acres does not match the selected value and unit.")
        setattr(record, f"{prefix}_acres", converted)
    elif acres is not None:
        # Existing clients can still send acres only, including updates.
        setattr(record, f"{prefix}_value", acres)
        setattr(record, f"{prefix}_unit", "acre")
    elif required or update:
        raise ValueError("Enter a positive area with its unit.")
    return record


def exact_area(record=None, changes=None, prefix="area"):
    """Capacity checks use the original fraction, without accumulating rounded acres."""
    changes = changes or {}
    def get(suffix):
        name = f"{prefix}_{suffix}"
        return changes[name] if name in changes else getattr(record, name, None)
    value, unit = get("value"), get("unit")
    if value is not None and unit in PARAPPU_PER_ACRE:
        return Fraction(Decimal(value)) / PARAPPU_PER_ACRE[unit]
    acres = get("acres")
    return Fraction(Decimal(acres)) if acres is not None else None


def total_acres(records, prefix="area"):
    exact = sum((exact_area(record, prefix=prefix) or Fraction(0) for record in records), Fraction(0))
    return (Decimal(exact.numerator) / Decimal(exact.denominator)).quantize(AREA_PRECISION, rounding=ROUND_HALF_UP)