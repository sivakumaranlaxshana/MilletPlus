from datetime import datetime, timezone
from fractions import Fraction

from sqlalchemy import select

from app.models.farm import Farm
from app.schemas.land_area import exact_area

ACRES_PER_STAR = 4
MAX_STARS = 5


def stars_for_area(acres):
    acres = Fraction(acres)
    if acres <= 0:
        return 0
    blocks = acres / ACRES_PER_STAR
    rounded_up = (blocks.numerator + blocks.denominator - 1) // blocks.denominator
    return min(MAX_STARS, rounded_up)


def save_area_rating(db, farmer):
    """Called under the farmer row lock, in the same transaction as the farm save."""
    db.flush()
    farms = db.scalars(select(Farm).where(Farm.farmer_id == farmer.id))
    area = sum((exact_area(farm) for farm in farms), Fraction(0))
    farmer.farmer_area_stars = stars_for_area(area)
    farmer.farmer_area_stars_updated_at = datetime.now(timezone.utc).replace(tzinfo=None)