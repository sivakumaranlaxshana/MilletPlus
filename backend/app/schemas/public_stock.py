from decimal import Decimal
from datetime import date

from pydantic import BaseModel, Field


class PublicStockResponse(BaseModel):
    id: int

    variety_id: int
    variety_name: str

    available_quantity: Decimal = Field(
        ge=0,
    )

    selling_price_per_kg: Decimal = Field(
        gt=0,
    )

    in_stock: bool
    harvest_date: date | None = None
    product_form: str | None = None
    quality_notes: str | None = None
    moisture_percent: Decimal | None = None
    moisture_tested_on: date | None = None
    packing_details: str | None = None
    pack_size_kg: Decimal | None = None
    product_image_url: str | None = None
    packing_image_url: str | None = None